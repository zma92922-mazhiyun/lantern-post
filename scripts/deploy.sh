#!/bin/sh
# Deploy Lantern Post to Onyx testnet. Prereq: deployer key funded via
# https://faucet.gno.land (Onyx, hCaptcha). Testnet only.
set -eu
cd "$(dirname "$0")/.."
PKG=gno.land/r/g1wnt7866vwpzjnrjk00dnuglg8c9avqffrjh6ul/lanternpost
RPC=${RPC:-http://127.0.0.1:26657}   # scripts/rpc-shim.py, or https://rpc.onyx.testnets.gno.land:443
printf 'lanternpost-testnet-only\n' | ./toolchain/bin/gnokey maketx addpkg \
  -pkgpath "$PKG" -pkgdir realm \
  -gas-fee 1000000ugnot -gas-wanted 100000000 \
  -broadcast -chainid onyx-1 -remote "$RPC" \
  -home "$PWD/keys" -insecure-password-stdin zhiyunma
echo "Board: https://onyx.testnets.gno.land/r/g1wnt7866vwpzjnrjk00dnuglg8c9avqffrjh6ul/lanternpost"
