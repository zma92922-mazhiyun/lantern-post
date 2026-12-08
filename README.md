# 🏮 Lantern Post — red envelopes on Gno.land

Lock GNOT into a lantern, split it into envelopes — equal shares or a
lucky-draw split — share the pass-phrase, and friends claim one envelope
each. Whatever is left when the lantern burns out returns to the sender.
No fees, no admin, no custodian: coins leave the realm only to a claimer
or back to the sender.

Built for the **Gnome Tavern Hackathon** (Gno.land, Dec 2026) on the
**Onyx testnet** (`onyx-1`).

- Realm: `gno.land/r/g1wnt7866vwpzjnrjk00dnuglg8c9avqffrjh6ul/lanternpost`
- Board: https://latest.testnets.gno.land/r/g1wnt7866vwpzjnrjk00dnuglg8c9avqffrjh6ul/lanternpost
- Demo page: `web/index.html` (static, computes pass-phrase hashes locally)

## How it works

| Function | Who | What |
|---|---|---|
| `CreateDrop(message, answerHash, slots, mode, expirySeconds)` + `-send` | anyone | Lock ugnot into a lantern of `slots` envelopes (1–100). Mode `0` equal, `1` lucky-draw. `answerHash = HashAnswer(passPhrase)`, or `""` for a public drop. Expiry 60s–30d. |
| `Claim(id, answer)` | anyone but sender | Take the next envelope. One per address, first come first served. |
| `Refund(id)` | anyone, after expiry | Return every unclaimed envelope to the sender. |
| `Cancel(id)` | sender, before any claim | Refund the whole pot. |
| `Render(path)` | gnoweb | `""` board · `"<id>"` one lantern · `"leaders"` leaderboard. |
| `Stats()` / `Held()` / `DropInfo(id)` | queries | Totals and the conservation check. |

**Lucky-draw math:** shares are fixed at creation from a seed of
sender + drop id + block height (xorshift weights 1–100, 1-ugnot floor,
last envelope takes the remainder). The split always sums to the pot
exactly — the luck is which envelope you reach first, and every share is
public in state before anyone claims.

**Pass-phrases** are stored only as `sha256(normalize(answer))`
(trim / lower-case / collapse spaces, so "Mochi Moon" == "mochi  moon").
A short pass-phrase can be brute-forced off chain: treat it like a party
password, not a vault key.

**Conservation invariant:** `Held() == totalLocked − totalPaid −
totalRefunded` at all times, and the realm's bank balance backs it.

## Try it (Onyx testnet)

Get test GNOT from https://faucet.gno.land (Onyx), then:

```bash
PKG=gno.land/r/g1wnt7866vwpzjnrjk00dnuglg8c9avqffrjh6ul/lanternpost
RPC=http://127.0.0.1:26657   # or https://rpc.onyx.testnets.gno.land:443

# hash your pass-phrase (read-only query)
gnokey query vm/qeval -remote $RPC -data "$PKG.HashAnswer(\"mochi moon\")"

# light a 5-envelope lucky lantern with 1 GNOT, good for a day
gnokey maketx call -pkgpath $PKG -func CreateDrop \
  -args "happy new year" -args <hash-from-above> -args 5 -args 1 -args 86400 \
  -send 1000000ugnot -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -broadcast -chainid onyx-1 -remote $RPC mykey

# a friend claims one envelope
gnokey maketx call -pkgpath $PKG -func Claim -args 1 -args "mochi moon" \
  -gas-fee 1000000ugnot -gas-wanted 20000000 \
  -broadcast -chainid onyx-1 -remote $RPC friendkey
```

## Develop

```bash
# toolchain: gno/gnokey v1.8.1 (misc/install.sh in gnolang/gno)
cd realm
gno mod download -remote-overrides gno.land=https://rpc.onyx.testnets.gno.land:443
gno test -v .
```

Note: the prebuilt v1.8.1 binaries ship a CI `GNOROOT`; point `GNOROOT`
at a checkout/tarball containing `gnovm/stdlibs` if `gno test` cannot
find the stdlib. Behind a proxy that Go cannot use, `scripts/rpc-shim.py`
forwards a local port to the Onyx RPC.

## Deploy

```bash
gnokey add mykey   # fund it at faucet.gno.land (Onyx)
gnokey maketx addpkg -pkgpath gno.land/r/<your-g1>/lanternpost -pkgdir realm \
  -gas-fee 1000000ugnot -gas-wanted 100000000 \
  -broadcast -chainid onyx-1 -remote https://rpc.onyx.testnets.gno.land:443 mykey
```

## Layout

- `realm/lanternpost.gno` — the realm (state, money, Render board)
- `realm/lanternpost_test.gno` — unit tests (split math, claims, refunds)
- `web/index.html` — static demo page + local pass-phrase hasher
- `scripts/rpc-shim.py` — proxy workaround for Go RPC clients
- `DEMO_SCRIPT.md` — 90-second demo video script
- `SUBMISSION.md` — DoraHacks submission text

Testnet only. Pass-phrases and shares are public on chain by design.
