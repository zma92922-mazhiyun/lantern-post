#!/usr/bin/env python3
"""Local shim: Go tools cannot use the VM egress proxy (TLS error) and the
Onyx RPC ingress 403s Host: 127.0.0.1. Listen plain HTTP on
127.0.0.1:26657, forward each request through the https_proxy CONNECT
tunnel with a correct Host header. Testnet RPC only."""
import base64, http.client, os, socket, ssl, threading
from urllib.parse import urlparse

PROXY = urlparse(os.environ.get("https_proxy") or os.environ["HTTPS_PROXY"])
TARGET = ("rpc.onyx.testnets.gno.land", 443)

def tunnel():
    s = socket.create_connection((PROXY.hostname, PROXY.port), timeout=30)
    auth = ""
    if PROXY.username:
        cred = base64.b64encode(f"{PROXY.username}:{PROXY.password}".encode()).decode()
        auth = f"Proxy-Authorization: Basic {cred}\r\n"
    s.sendall(f"CONNECT {TARGET[0]}:{TARGET[1]} HTTP/1.1\r\nHost: {TARGET[0]}:{TARGET[1]}\r\n{auth}\r\n".encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = s.recv(4096)
        if not chunk:
            raise IOError("proxy closed")
        buf += chunk
    if b" 200" not in buf.split(b"\r\n")[0]:
        raise IOError(f"CONNECT failed: {buf[:200]!r}")
    return ssl.create_default_context().wrap_socket(s, server_hostname=TARGET[0])

def read_until(f, marker):
    buf = b""
    while marker not in buf:
        chunk = f.read1(65536) if hasattr(f, "read1") else f.read(65536)
        if not chunk:
            break
        buf += chunk
    return buf

def handle(client):
    f = client.makefile("rb")
    try:
        while True:
            head = read_until(f, b"\r\n\r\n")
            if not head:
                return
            head, _, rest = head.partition(b"\r\n\r\n")
            lines = head.split(b"\r\n")
            method, path, _ = lines[0].decode().split(" ", 2)
            headers = {}
            for l in lines[1:]:
                if b":" in l:
                    k, v = l.split(b":", 1)
                    headers[k.decode().strip().lower()] = v.decode().strip()
            body = rest
            want = int(headers.get("content-length", "0"))
            while len(body) < want:
                chunk = f.read(want - len(body))
                if not chunk:
                    break
                body += chunk
            body = body[:want]
            for drop in ("host", "connection", "content-length", "proxy-connection"):
                headers.pop(drop, None)
            conn = http.client.HTTPSConnection(TARGET[0], TARGET[1], timeout=60)
            conn.sock = tunnel()
            conn.request(method, path, body=body or None, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            out = [f"HTTP/1.1 {resp.status} {resp.reason}".encode()]
            for k, v in resp.getheaders():
                if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                    out.append(f"{k}: {v}".encode())
            out.append(f"Content-Length: {len(data)}".encode())
            out.append(b"Connection: keep-alive")
            client.sendall(b"\r\n".join(out) + b"\r\n\r\n" + data)
            conn.close()
    except Exception as e:
        print("shim error", e, flush=True)
    finally:
        try: client.close()
        except OSError: pass

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 26657))
srv.listen(50)
print("shim listening 127.0.0.1:26657 ->", TARGET, flush=True)
while True:
    c, _ = srv.accept()
    threading.Thread(target=handle, args=(c,), daemon=True).start()
