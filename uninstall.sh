#!/usr/bin/env bash
# claude-fuel uninstaller. Removes the hook + statusline wiring, restores any
# statusline you had before, stops the tray, and removes autostart.
set -euo pipefail

SETTINGS="$HOME/.claude/settings.json"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/claude-fuel"
say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }

pkill -f claude-fuel-tray.py 2>/dev/null || true
rm -f "$HOME/.config/autostart/claude-fuel.desktop"

if [ -f "$SETTINGS" ] && command -v jq >/dev/null 2>&1; then
  prior=""
  [ -f "$CONFIG_DIR/prior-statusline" ] && prior="$(cat "$CONFIG_DIR/prior-statusline")"
  tmp="$(mktemp)"
  jq --arg prior "$prior" '
    (if $prior == "" then .statusLine = null
     else .statusLine = {type:"command", command:$prior} end)
    | .hooks.SessionStart =
        [ (.hooks.SessionStart // [])[]
          | select(((.hooks // []) | map(.command) | join(" ")
                    | test("claude-fuel")) | not) ]
    | if (.hooks.SessionStart | length) == 0 then del(.hooks.SessionStart) else . end
  ' "$SETTINGS" > "$tmp" && mv "$tmp" "$SETTINGS"
  say "Restored settings.json (prior statusline: ${prior:-none})"
fi

rm -rf "$CONFIG_DIR" "${XDG_CACHE_HOME:-$HOME/.cache}/claude-fuel"
say "claude-fuel removed."
