#!/usr/bin/env python3
"""Claude Code 5-hour session usage — GNOME top-bar tray indicator.

Reads ~/.claude/usage.json (written by statusline-hook.sh on every Claude
statusline refresh) and shows the remaining 5-hour-session percentage as a
label in the GNOME top bar. Hides itself when Claude isn't running (the file
goes stale), so it only appears while you have a live session.
"""

import json
import os
import time

import gi

gi.require_version("Gtk", "3.0")
# Prefer the maintained Ayatana fork; fall back to legacy AppIndicator3.
try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except (ValueError, ImportError):
    gi.require_version("AppIndicator3", "0.1")
    from gi.repository import AppIndicator3 as AppIndicator

from gi.repository import GLib, Gtk

USAGE_FILE = os.path.expanduser("~/.claude/usage.json")
POLL_SECONDS = 5
# Statusline refreshes ~every 10s while Claude runs; treat data older than
# this as "Claude not running" and hide the indicator.
STALE_AFTER = 35


class UsageTray:
    def __init__(self):
        self.ind = AppIndicator.Indicator.new(
            "claude-usage",
            "utilities-system-monitor",  # themed icon, always present
            AppIndicator.IndicatorCategory.SYSTEM_SERVICES,
        )
        # Start hidden; show only when fresh data arrives.
        self.ind.set_status(AppIndicator.IndicatorStatus.PASSIVE)

        self.menu = Gtk.Menu()
        self.item_info = Gtk.MenuItem(label="Claude usage: waiting…")
        self.item_info.set_sensitive(False)
        self.item_reset = Gtk.MenuItem(label="")
        self.item_reset.set_sensitive(False)
        sep = Gtk.SeparatorMenuItem()
        item_quit = Gtk.MenuItem(label="Quit")
        item_quit.connect("activate", lambda _w: Gtk.main_quit())
        for it in (self.item_info, self.item_reset, sep, item_quit):
            self.menu.append(it)
        self.menu.show_all()
        self.ind.set_menu(self.menu)

        self.refresh()
        GLib.timeout_add_seconds(POLL_SECONDS, self._tick)

    def _tick(self):
        self.refresh()
        return True  # keep the timer

    def _read(self):
        try:
            with open(USAGE_FILE) as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def refresh(self):
        data = self._read()
        now = time.time()
        fresh = (
            isinstance(data, dict)
            and isinstance(data.get("remaining"), (int, float))
            and isinstance(data.get("ts"), (int, float))
            and (now - data["ts"]) <= STALE_AFTER
        )

        if not fresh:
            self.ind.set_status(AppIndicator.IndicatorStatus.PASSIVE)
            return

        remaining = int(round(data["remaining"]))
        self.ind.set_label(f"CC {remaining}%", "CC 100%")
        self.ind.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.item_info.set_label(
            f"5h session: {remaining}% left  ({int(data['used'])}% used)"
        )

        reset = data.get("resets_at")
        if isinstance(reset, (int, float)):
            mins = max(0, int((reset - now) // 60))
            h, m = divmod(mins, 60)
            when = f"{h}h {m}m" if h else f"{m}m"
            self.item_reset.set_label(f"Resets in {when}")
            self.item_reset.show()
        else:
            self.item_reset.hide()


def main():
    UsageTray()
    Gtk.main()


if __name__ == "__main__":
    main()
