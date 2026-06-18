#!/usr/bin/env bash
# claude-fuel — statusline wrapper.
#
# Claude Code pipes a JSON status payload on stdin. This script:
#   1. extracts the 5-hour session usage from .rate_limits.five_hour and
#      writes it to the cache file the tray indicator reads;
#   2. then renders a statusline for the terminal — either by chaining to the
#      command the user already had (captured at install time) or, if none,
#      by printing a small default bar.
#
# It is safe to set as your only statusLine command: nothing you had before
# is lost.

set -uo pipefail

CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/claude-fuel"
USAGE_FILE="$CACHE_DIR/usage.json"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/claude-fuel"
PRIOR_FILE="$CONFIG_DIR/prior-statusline"

mkdir -p "$CACHE_DIR" 2>/dev/null

input="$(cat)"

# Optional debug dump: set CLAUDE_FUEL_DEBUG=1 to capture a raw payload.
if [ "${CLAUDE_FUEL_DEBUG:-}" = "1" ]; then
  printf '%s' "$input" >"$CACHE_DIR/sample.json" 2>/dev/null
fi

# --- 1. write usage cache ------------------------------------------------
# .rate_limits.five_hour = { used_percentage, resets_at(epoch sec) }
# Fallback probe covers schema changes in key names.
printf '%s' "$input" | jq -c '
  (.rate_limits // {}) as $rl
  | ( $rl.five_hour
      // ( ($rl | to_entries
            | map(.value + {key: .key})
            | map(select((.key // "")|ascii_downcase|test("5|hour|five")))
            | .[0]) )
      // {} ) as $w
  | { used: ($w.used_percentage // null),
      remaining: (if ($w.used_percentage|type)=="number"
                  then (100 - $w.used_percentage) else null end),
      resets_at: ($w.resets_at // null),
      ts: (now | floor) }
' >"$USAGE_FILE.tmp" 2>/dev/null && mv "$USAGE_FILE.tmp" "$USAGE_FILE" 2>/dev/null

# --- 2. render the terminal statusline -----------------------------------
prior=""
[ -f "$PRIOR_FILE" ] && prior="$(cat "$PRIOR_FILE")"

if [ -n "$prior" ]; then
  # Re-run the user's original statusline command with the same stdin.
  printf '%s' "$input" | bash -c "$prior"
else
  # Minimal built-in bar: "⛽ 94% · claude-opus-4-8"
  printf '%s' "$input" | jq -r '
    (.rate_limits.five_hour.used_percentage) as $u
    | (if ($u|type)=="number" then "⛽ \(100 - $u)% · " else "" end)
      + (.model.display_name // .model.id // "claude")'
fi
