#!/usr/bin/env python3
"""claude-fuel — GNOME top-bar gauge for Claude Code 5-hour session usage.

Draws a gradient dotted bar (rendered to a small PNG used as the indicator
icon) showing how much of the 5-hour session you've covered, plus the
percentage. Stays visible the whole time *any* Claude session is running —
even idle ones, and even if you close one while another keeps going — and
hides only when no session is alive.
"""

import glob
import json
import math
import os
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as AppIndicator
except (ValueError, ImportError):
    gi.require_version("AppIndicator3", "0.1")
    from gi.repository import AppIndicator3 as AppIndicator

from gi.repository import GLib, Gtk

HOME = os.path.expanduser("~")
CACHE_DIR = os.path.join(
    os.environ.get("XDG_CACHE_HOME", os.path.join(HOME, ".cache")), "claude-fuel"
)
USAGE_FILE = os.path.join(CACHE_DIR, "usage.json")
SESSIONS_DIR = os.path.join(HOME, ".claude", "sessions")
POLL_SECONDS = 4

# Bar geometry
DOTS = 10
DOT_R = 4          # dot radius (px)
DOT_GAP = 3        # gap between dots (px)
PAD = 3            # outer padding (px)
HEIGHT = 22        # panel icon height (px)
FONT = 12.0


def any_session_alive():
    """True if at least one Claude Code session process is running."""
    for path in glob.glob(os.path.join(SESSIONS_DIR, "*.json")):
        try:
            with open(path) as f:
                pid = json.load(f).get("pid")
            if isinstance(pid, int) and os.path.exists(f"/proc/{pid}"):
                return True
        except (OSError, ValueError):
            continue
    return False


def _dot_color(frac):
    """Green -> amber -> red across the bar (frac = dot position 0..1)."""
    if frac < 0.5:
        t = frac / 0.5
        return (t, 0.7, 0.15)          # green -> amber
    t = (frac - 0.5) / 0.5
    return (0.85, 0.7 * (1 - t), 0.15)  # amber -> red


def render_bar(used):
    """Render the dotted gradient bar + percentage to a PNG, return its path.

    Filled dots = covered (used) portion; empty dots = remaining. Alternates
    between two filenames so the indicator actually refreshes the image.
    """
    used = max(0, min(100, int(round(used))))
    filled = int(round(used / 100 * DOTS))

    label = f"{used}%"
    bar_w = DOTS * (2 * DOT_R) + (DOTS - 1) * DOT_GAP
    text_w = int(len(label) * FONT * 0.62) + 4  # rough text width
    width = PAD + bar_w + 6 + text_w + PAD

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, HEIGHT)
    ctx = cairo.Context(surface)

    cy = HEIGHT / 2
    x = PAD + DOT_R
    for i in range(DOTS):
        if i < filled:
            ctx.set_source_rgb(*_dot_color(i / max(1, DOTS - 1)))
        else:
            ctx.set_source_rgba(0.6, 0.6, 0.6, 0.35)  # empty / remaining
        ctx.arc(x, cy, DOT_R, 0, 2 * math.pi)
        ctx.fill()
        x += 2 * DOT_R + DOT_GAP

    # percentage text
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(FONT)
    ctx.set_source_rgb(0.9, 0.9, 0.9)
    _, _, _, th, _, _ = ctx.text_extents(label)
    ctx.move_to(PAD + bar_w + 6, cy + th / 2)
    ctx.show_text(label)

    render_bar.toggle ^= 1
    out = os.path.join(CACHE_DIR, f"bar{render_bar.toggle}.png")
    surface.write_to_png(out)
    return out


render_bar.toggle = 0


class FuelTray:
    def __init__(self):
        os.makedirs(CACHE_DIR, exist_ok=True)
        self.ind = AppIndicator.Indicator.new(
            "claude-fuel",
            render_bar(0),
            AppIndicator.IndicatorCategory.SYSTEM_SERVICES,
        )
        self.ind.set_status(AppIndicator.IndicatorStatus.PASSIVE)

        self.menu = Gtk.Menu()
        self.item_info = Gtk.MenuItem(label="claude-fuel")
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
        # Visibility is driven by whether a session is alive, NOT by data age,
        # so the gauge stays put across idle/multiple sessions.
        if not any_session_alive():
            self.ind.set_status(AppIndicator.IndicatorStatus.PASSIVE)
            return

        data = self._read()
        used = data.get("used") if isinstance(data, dict) else None
        if not isinstance(used, (int, float)):
            used = 0

        self.ind.set_icon_full(render_bar(used), f"{int(round(used))}% used")
        self.ind.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self.item_info.set_label(
            f"5h session: {int(round(used))}% used · {100 - int(round(used))}% left"
        )

        reset = data.get("resets_at") if isinstance(data, dict) else None
        now = time.time()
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
