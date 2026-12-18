#!/bin/bash
# corral installer: links this repo's herdr setup into place. Safe to re-run.
#   ./install.sh                 scripts, space-groups plugin, community plugins, config (if you have none)
#   ./install.sh --config        also replace an existing config.toml (old one backed up)
#   ./install.sh --quiet-hours   also mute herdr sounds 22:00–08:00 (launchd)
#   ./install.sh --skill         also add the herdr-worker skill to ~/.claude/skills
#   ./install.sh --smart-rename  also install agent-smart-rename (sends pane text to an AI provider to name tabs)
# The ALL CAPS sidebar headers and the link double-open fix and the right-edge strip fix need a patched herdr build: see patches/README.md.
set -euo pipefail
REPO=$(cd "$(dirname "$0")" && pwd)
HERDR_CFG=${HERDR_CONFIG_DIR:-$HOME/.config/herdr}
BIN=$HOME/.local/bin
want_config=0 quiet=0 skill=0 rename=0
for a in "$@"; do
  case $a in
    --config) want_config=1 ;; --quiet-hours) quiet=1 ;; --skill) skill=1 ;; --smart-rename) rename=1 ;;
    *) echo "unknown option $a"; exit 1 ;;
  esac
done

for c in herdr jq python3; do command -v $c >/dev/null || { echo "missing: $c"; exit 1; }; done
stamp=$(date +%Y%m%d%H%M%S)

link() {  # link <source> <target>: symlink, backing up a real file that's in the way
  local src=$1 dst=$2
  if [[ -L $dst && $(readlink "$dst") == "$src" ]]; then return; fi
  if [[ -e $dst && ! -L $dst ]]; then mv "$dst" "$dst.bak-corral-$stamp"; echo "backed up $dst"; fi
  ln -sfn "$src" "$dst"; echo "linked $dst"
}

# 1. scripts
mkdir -p "$BIN"
for f in "$REPO"/bin/*; do [[ -f $f ]] || continue; link "$f" "$BIN/$(basename "$f")"; done
case ":$PATH:" in *":$BIN:"*) ;; *) echo "note: add $BIN to your PATH" ;; esac

# 2. space-groups plugin (space headers, agent marks + spinners, state colours, orange "?" ask state)
PDIR=$HERDR_CFG/plugins/local/space-groups
mkdir -p "$PDIR"
for f in groups.py herdr-plugin.toml; do link "$REPO/plugins/space-groups/$f" "$PDIR/$f"; done
if ! herdr plugin list 2>/dev/null | grep -c jordadew.space-groups >/dev/null; then herdr plugin link "$PDIR" >/dev/null || true; fi

# 3. community plugins the config binds keys to
have=$(herdr plugin list 2>/dev/null || true)   # read once: grep -q on a live pipe trips pipefail
while read -r id src ref opt; do
  [[ -z $id || $id == \#* ]] && continue
  [[ $opt == optional ]] && (( ! rename )) && continue
  grep -q -- "- $id " <<<"$have" && continue
  herdr plugin install -y --ref "$ref" "$src" >/dev/null && echo "installed $id" || echo "could not install $id ($src)"
done < "$REPO/plugins/community.txt"

# 4. config
render() { sed "s#__HOME__#$HOME#g" "$REPO/config/config.toml"; }
if [[ ! -f $HERDR_CFG/config.toml ]]; then
  render > "$HERDR_CFG/config.toml"; echo "wrote config.toml"
elif (( want_config )); then
  cp "$HERDR_CFG/config.toml" "$HERDR_CFG/config.toml.bak-corral-$stamp"
  render > "$HERDR_CFG/config.toml"; echo "replaced config.toml (backup .bak-corral-$stamp)"
else
  render > "$HERDR_CFG/config.corral.toml"
  echo "kept your config.toml; corral's version is in config.corral.toml (or re-run with --config)"
fi
[[ -f $HERDR_CFG/spaces.txt ]] || { cp "$REPO/config/spaces.example.txt" "$HERDR_CFG/spaces.txt"; echo "wrote spaces.txt (edit it)"; }

# 5. keep a space when its last shell exits
ZRC=$HOME/.zshrc
grep -q 'herdr-keep-space exit' "$ZRC" 2>/dev/null || { printf '\n' >> "$ZRC"; cat "$REPO/shell/zshrc.snippet" >> "$ZRC"; echo "added keep-space hook to ~/.zshrc"; }

# 6. optional extras
if (( quiet )); then
  P=$HOME/Library/LaunchAgents/local.corral.herdr-quiet-hours.plist
  sed "s#__HOME__#$HOME#g" "$REPO/launchd/herdr-quiet-hours.plist" > "$P"
  launchctl bootout "gui/$(id -u)" "$P" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$P"; echo "quiet hours on"
fi
if (( skill )); then
  mkdir -p "$HOME/.claude/skills"; link "$REPO/skills/herdr-worker" "$HOME/.claude/skills/herdr-worker"
fi

# 7. apply
herdr server reload-config >/dev/null 2>&1 || true
pkill -f 'groups.py --daemon' 2>/dev/null || true
(cd "$PDIR" && python3 groups.py --restore) || true
echo "done. Fonts and the patched build: see README.md"
