# Claude Usage Bar

Shows your Claude Code **5-hour session** usage as a percentage in the GNOME
top bar. Visible only while Claude is running.

## How it works

```
Claude Code ──statusline JSON──> statusline-hook.sh ──> ~/.claude/usage.json
                                        │                       │
                                        └─> ccstatusline        ▼
                                            (in-terminal)   claude-usage-tray.py
                                                            (GNOME top bar)
```

The 5-hour limit % is only exposed to `statusLine` scripts, in
`.rate_limits.five_hour.used_percentage`. The wrapper extracts it, writes
`usage.json`, and still runs your original statusline. The tray polls the
file and hides when the data goes stale (Claude not running).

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
