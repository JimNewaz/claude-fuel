# Claude Fuel

Shows your Claude Code **5-hour session** usage as a percentage in the GNOME
top bar. Visible only while Claude is running.

## Install

```bash
./install.sh        # apt dep (sudo) + autostart + starts the tray
```

Then confirm `~/.claude/settings.json` `statusLine.command` is:

```
bash "/home/jim/projects/agent-session/claude-usage-bar/statusline-hook.sh"
```

## Files

- `statusline-hook.sh` — statusline wrapper, writes `usage.json`
- `claude-usage-tray.py` — AppIndicator tray app
- `claude-usage-tray.desktop` — autostart entry
- `install.sh` — installer
