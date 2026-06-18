#!/usr/bin/env bash
# Claude Code statusline wrapper.
# 1. Reads the JSON Claude pipes on stdin.
# 2. Extracts the 5-hour rate-limit usage and writes ~/.claude/usage.json
#    (consumed by the GNOME tray indicator).
# 3. Passes the SAME JSON through to the user's existing statusline command
#    so the in-terminal statusline keeps working unchanged.

input="$(cat)"

usage_file="$HOME/.claude/usage.json"
debug_file="$HOME/.claude/statusline-sample.json"

# Optional schema capture for debugging; harmless, overwritten each refresh.
# Comment out the next line if you don't want the sample on disk.
printf '%s' "$input" >"$debug_file" 2>/dev/null

# Parse the 5-hour window from .rate_limits.
#   .rate_limits.five_hour = { used_percentage, resets_at(epoch sec) }
# Fallback probe (older/newer schemas) kept in case key names change.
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
' >"$usage_file.tmp" 2>/dev/null && mv "$usage_file.tmp" "$usage_file" 2>/dev/null

# Pass through to the original statusline so nothing is lost.
printf '%s' "$input" | npx -y ccstatusline@latest
