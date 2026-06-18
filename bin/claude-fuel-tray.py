#!/usr/bin/env python3
"""claude-fuel — GNOME top-bar indicator for Claude Code 5-hour session usage.

Reads the cache file written by claude-fuel-statusline.sh and shows the
remaining 5-hour-session percentage in the top bar. Hides itself when the
data goes stale (i.e. no Claude session is running), so it only appears while
you have a live session.
"""

import json
import os
import time

import gi

gi.require_version("Gtk", "3.0")
try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except (ValueError, ImportError):
    gi.require_version("AppIndicator3", "0.1")
    from gi.repository import AppIndicator3 as AppIndicator

from gi.repository import GLib, Gtk

CACHE_DIR = os.path.join(
    os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "claude-fuel"
)
USAGE_FILE = os.path.join(CACHE_DIR, "usage.json")
POLL_SECONDS = 5
# Statusline refreshes ~every 10s while Claude runs; data older than this
# means no live session -> hide.
STALE_AFTER = 35


def fuel_icon(remaining):
    """Themed icon name by remaining level (battery icons read well as a gauge)."""
    if remaining is None:
        return "battery-missing-symbolic"
    if remaining <= 10:
        return "battery-caution-symbolic"
    if remaining <= 30:
        return "battery-low-symbolic"
    if remaining <= 60:
        return "battery-good-symbolic"
    return "battery-full-symbolic"


class FuelTray:
    def __init__(self):
        self.ind = AppIndicator.Indicator.new(
            "claude-fuel",
            "battery-full-symbolic",
            AppIndicator.IndicatorCategory.SYSTEM_SERVICES,
        )
        self.ind.set_status(AppIndicator.IndicatorStatus.PASSIVE)

        self.menu = Gtk.Menu()
        self.item_info = Gtk.MenuItem(label="claude-fuel: waiting…")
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
        return True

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
        self.ind.set_icon_full(fuel_icon(remaining), "Claude fuel")
        self.ind.set_label(f"⛽ {remaining}%", "⛽ 100%")
        self.ind.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.item_info.set_label(
            f"5h session: {remaining}% left  ({int(data['used'])}% used)"
        )

        reset = data.get("resets_at")
        if isinstance(reset, (int, float)):
            mins = max(0, int((reset - now) // 60))
            h, m = divmod(mins, 60)
            self.item_reset.set_label(f"Resets in {h}h {m}m" if h else f"Resets in {m}m")
            self.item_reset.show()
        else:
            self.item_reset.hide()


def main():
    FuelTray()
    Gtk.main()


if __name__ == "__main__":
    main()
