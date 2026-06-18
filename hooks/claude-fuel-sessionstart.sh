#!/usr/bin/env bash
# claude-fuel — SessionStart hook.
# Fires when a Claude Code session launches. Ensures the tray indicator is
# running. Idempotent (won't start a second copy) and silent (no context
# injected into the session). Skips when there is no graphical display.

set -uo pipefail

# No GUI available (e.g. headless / SSH session) -> nothing to do.
if [ -z "${DISPLAY:-}" ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then
  exit 0
fi

TRAY="$(cd "$(dirname "${BASH_SOURCE[0]}")/../bin" && pwd)/claude-fuel-tray.py"

# Already running? leave it.
if pgrep -f "claude-fuel-tray.py" >/dev/null 2>&1; then
  exit 0
fi

# Launch detached so the hook returns immediately.
setsid nohup python3 "$TRAY" >/dev/null 2>&1 < /dev/null &
exit 0
