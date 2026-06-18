#!/usr/bin/env bash
# claude-fuel installer.
#   - installs AppIndicator bindings + jq (apt; needs sudo)
#   - wires the statusline wrapper into ~/.claude/settings.json
#     (preserving any statusline you already had)
#   - adds a SessionStart hook so the tray auto-starts with Claude
#   - registers login autostart
#   - starts the tray now
# Re-running is safe (idempotent).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WRAP="bash \"$HERE/bin/claude-fuel-statusline.sh\""
HOOK="bash \"$HERE/hooks/claude-fuel-sessionstart.sh\""
SETTINGS="$HOME/.claude/settings.json"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/claude-fuel"

say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }

# --- dependencies --------------------------------------------------------
say "Installing dependencies (sudo apt)…"
need_pkgs=()
command -v jq >/dev/null 2>&1 || need_pkgs+=(jq)
python3 -c 'import cairo' 2>/dev/null || need_pkgs+=(python3-cairo)
if ! python3 -c 'import gi; gi.require_version("AyatanaAppIndicator3","0.1")' 2>/dev/null \
   && ! python3 -c 'import gi; gi.require_version("AppIndicator3","0.1")' 2>/dev/null; then
  need_pkgs+=(gir1.2-ayatanaappindicator3-0.1)
fi
if [ "${#need_pkgs[@]}" -gt 0 ]; then
  sudo apt-get update
  sudo apt-get install -y "${need_pkgs[@]}" \
    || sudo apt-get install -y gir1.2-appindicator3-0.1
else
  say "Dependencies already present."
fi

chmod +x "$HERE/bin/claude-fuel-statusline.sh" \
         "$HERE/bin/claude-fuel-tray.py" \
         "$HERE/hooks/claude-fuel-sessionstart.sh"

# --- settings.json -------------------------------------------------------
mkdir -p "$HOME/.claude" "$CONFIG_DIR"
[ -f "$SETTINGS" ] || echo '{}' > "$SETTINGS"
cp "$SETTINGS" "$SETTINGS.claude-fuel.bak"
say "Backed up settings.json -> $SETTINGS.claude-fuel.bak"

# Capture the statusline you already had so the wrapper can chain to it.
cur="$(jq -r '.statusLine.command // empty' "$SETTINGS")"
if [ -n "$cur" ] && ! printf '%s' "$cur" | grep -q 'claude-fuel'; then
  printf '%s' "$cur" > "$CONFIG_DIR/prior-statusline"
  say "Preserved existing statusline: $cur"
fi

# Merge: set our wrapper as the statusline, append the SessionStart hook
# (removing any previous claude-fuel hook first so re-runs don't duplicate).
tmp="$(mktemp)"
jq --arg sl "$WRAP" --arg hook "$HOOK" '
  .statusLine = ((.statusLine // {}) + {type:"command", command:$sl, refreshInterval:10000})
  | .hooks.SessionStart =
      ( [ (.hooks.SessionStart // [])[]
          | select(((.hooks // []) | map(.command) | join(" ")
                    | test("claude-fuel")) | not) ]
        + [ {hooks: [ {type:"command", command:$hook, timeout:5} ]} ] )
' "$SETTINGS" > "$tmp" && mv "$tmp" "$SETTINGS"
say "Wired statusline + SessionStart hook into settings.json"

# --- autostart -----------------------------------------------------------
say "Registering login autostart…"
mkdir -p "$HOME/.config/autostart"
sed "s#__EXEC__#python3 $HERE/bin/claude-fuel-tray.py#" \
  "$HERE/share/claude-fuel.desktop" > "$HOME/.config/autostart/claude-fuel.desktop"

# --- start now -----------------------------------------------------------
say "Starting the tray…"
pkill -f claude-fuel-tray.py 2>/dev/null || true
setsid nohup python3 "$HERE/bin/claude-fuel-tray.py" >/dev/null 2>&1 < /dev/null &

cat <<'EOF'

claude-fuel installed.
  • Tray shows "⛽ N%" in the top bar while Claude runs.
  • It auto-starts on Claude launch (SessionStart hook) and at login.
  • Restart any open Claude session so the new statusline takes effect.
EOF
