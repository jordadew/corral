#!/bin/bash
# Build herdr with the ALL CAPS sidebar headers (SPACES, AGENTS, + NEW, MENU, GROUPED) and the
# link double-open fix (link-double-press.patch), and the narrow-window strip fix
# (narrow-strip.patch), sign it (bin/herdr-sign: macOS keeps its permissions across builds), and install it.
# `herdr update` is off in this build (self-update.patch): update by running this with REF=<version tag>.
# Needs: git, cargo (rustup), Zig 0.16.0 exactly (newer Zig fails). ZIG=/path/to/zig-0.16.0/zig ./build.sh
# (or keep it at ~/.cache/corral/zig/*/zig)
# REF defaults to the commit the patch was made on; try a newer tag at your own risk.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REF=${REF:-ee5bfb5041bb3e4a49d591c72308aae3c81ecdde}
CACHE=$HOME/.cache/corral/herdr-src
SRC=${SRC:-$CACHE}
ZIG=${ZIG:-$(ls "$HOME"/.cache/corral/zig/*/zig 2>/dev/null | head -1)}
: "${ZIG:?set ZIG to a Zig 0.16.0 binary}"
[[ -d $SRC/.git ]] || git clone https://github.com/herdrdev/herdr "$SRC"
cd "$SRC"
# checkout -f + clean wipe local work: only ever in our own cache, or a clean checkout
if [[ $SRC != "$CACHE" && -n $(git status --porcelain) ]]; then echo "$SRC has uncommitted changes; refusing"; exit 1; fi
git fetch -q origin; git checkout -q -f "$REF"; git clean -fdq
git apply "$HERE/header-caps.patch"
git apply "$HERE/link-double-press.patch"
git apply "$HERE/narrow-strip.patch"
git apply "$HERE/self-update.patch"
ZIG="$ZIG" cargo build --release
BIN=$(command -v herdr || echo "$HOME/.local/bin/herdr")
BAK="$BIN.orig-$(date +%Y%m%d-%H%M%S)"
cp "$BIN" "$BAK"
# new file + mv, never cp over the old one: macOS kills a binary overwritten in place (exit 137)
cp target/release/herdr "$BIN.new"
"$HERE/../bin/herdr-sign" "$BIN.new"   # stops here if signing fails: the installed herdr stays
mv -f "$BIN.new" "$BIN"
echo "installed $BIN (previous binary: $BAK)."
echo "The sidebar is drawn by the client: detach (prefix+ctrl+q) and run herdr again on every device. No server restart needed."
