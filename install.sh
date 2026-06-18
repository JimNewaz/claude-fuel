#!/usr/bin/env bash
# Installer for the Claude Code 5-hour usage top-bar indicator.
#   - installs the AppIndicator GObject bindings (needs sudo, apt)
#   - registers autostart so the tray launches on login
#   - wires the statusline wrapper into ~/.claude/settings.json (manual note)
#   - starts the tray now
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Installing AppIndicator bindings (sudo apt)…"
if ! python3 -c 'import gi; gi.require_version("AyatanaAppIndicator3","0.1")' 2>/dev/null \
   && ! python3 -c 'import gi; gi.require_version("AppIndicator3","0.1")' 2>/dev/null; then
  sudo apt-get update
  sudo apt-get install -y gir1.2-ayatanaappindicator3-0.1 \
    || sudo apt-get install -y gir1.2-appindicator3-0.1
else
  echo "    bindings already present."
fi

echo "==> Registering autostart…"
mkdir -p "$HOME/.config/autostart"
cp "$HERE/claude-usage-tray.desktop" "$HOME/.config/autostart/"

echo "==> Making scripts executable…"
chmod +x "$HERE/statusline-hook.sh" "$HERE/claude-usage-tray.py"

cat <<EOF

==> Manual step (one time):
    In ~/.claude/settings.json set statusLine.command to:
      bash "$HERE/statusline-hook.sh"
    (The wrapper still runs your existing ccstatusline, so nothing is lost.)

==> Starting the tray now…
EOF

pkill -f claude-usage-tray.py 2>/dev/null || true
nohup python3 "$HERE/claude-usage-tray.py" >/dev/null 2>&1 &
echo "Done. Indicator appears in the top bar while Claude is running."
