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

# Bar geometry (GitHub-language-bar style: grey rounded track + colored fill)
HEIGHT = 22         # panel icon height (px)
TRACK_W = 150       # bar length (px) — wide enough to be noticeable
BAR_H = 12          # bar thickness (px)
PAD = 2             # outer padding (px)
GAP = 8             # gap between bar and percentage text (px)
FONT = 13.0

# Claude brand coral/orange gradient (light -> deep)
ORANGE_LIGHT = (0.918, 0.639, 0.522)   # ~#EAA385
ORANGE_DEEP = (0.804, 0.392, 0.247)    # ~#CD643F
TRACK_RGBA = (0.5, 0.5, 0.5, 0.45)     # grey background track
TEXT_RGB = (0.92, 0.92, 0.92)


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


def _rounded_rect(ctx, x, y, w, h, r):
    """Append a rounded-rectangle (pill) path to the context."""
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def render_bar(used):
    """Render a GitHub-style bar (grey track + Claude-orange fill) + percentage.

    Fill width = covered (used) portion. Alternates between two filenames so
    the indicator actually refreshes the image.
    """
    used = max(0, min(100, int(round(used))))
    label = f"{used}%"

    text_w = int(len(label) * FONT * 0.62) + 4  # rough text width
    width = PAD + TRACK_W + GAP + text_w + PAD

    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, HEIGHT)
    ctx = cairo.Context(surface)

    bx, by = PAD, (HEIGHT - BAR_H) / 2
    radius = BAR_H / 2

    # grey rounded track
    _rounded_rect(ctx, bx, by, TRACK_W, BAR_H, radius)
    ctx.set_source_rgba(*TRACK_RGBA)
    ctx.fill()

    # Claude-orange gradient fill, clipped to the track pill so the left end
    # stays rounded and the fill cuts off straight at the used fraction.
    fill_w = max(0.0, min(1.0, used / 100.0)) * TRACK_W
    if fill_w > 0.5:
        _rounded_rect(ctx, bx, by, TRACK_W, BAR_H, radius)
        ctx.clip()
        grad = cairo.LinearGradient(bx, 0, bx + TRACK_W, 0)
        grad.add_color_stop_rgb(0, *ORANGE_LIGHT)
        grad.add_color_stop_rgb(1, *ORANGE_DEEP)
        ctx.set_source(grad)
        ctx.rectangle(bx, by, fill_w, BAR_H)
        ctx.fill()
        ctx.reset_clip()

    # percentage text
    ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(FONT)
    ctx.set_source_rgb(*TEXT_RGB)
    _, _, _, th, _, _ = ctx.text_extents(label)
    ctx.move_to(PAD + TRACK_W + GAP, HEIGHT / 2 + th / 2)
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
