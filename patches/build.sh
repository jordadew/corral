#!/bin/bash
# Build herdr with the ALL CAPS sidebar headers (SPACES, AGENTS, + NEW, MENU, GROUPED) and install it.
# Needs: git, cargo (rustup), Zig 0.16.0 exactly (newer Zig fails). ZIG=/path/to/zig-0.16.0/zig ./build.sh
# REF defaults to the commit the patch was made on; try a newer tag at your own risk.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REF=${REF:-ee5bfb5041bb3e4a49d591c72308aae3c81ecdde}
SRC=${SRC:-$HOME/.cache/corral/herdr-src}
: "${ZIG:?set ZIG to a Zig 0.16.0 binary}"
[[ -d $SRC/.git ]] || git clone https://github.com/herdrdev/herdr "$SRC"
cd "$SRC"; git fetch -q origin; git checkout -q -f "$REF"; git clean -fdq
git apply "$HERE/header-caps.patch"
ZIG="$ZIG" cargo build --release
BIN=$(command -v herdr || echo "$HOME/.local/bin/herdr")
cp "$BIN" "$BIN.orig-$(date +%Y%m%d)"
cp target/release/herdr "$BIN"
echo "installed $BIN (old one backed up next to it)."
echo "The sidebar is drawn by the client: detach (prefix+ctrl+q) and run herdr again on every device. No server restart needed."
