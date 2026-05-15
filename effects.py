"""
effects.py — Visual effects and animations for the Millionaire game.

Provides reusable widgets and helpers:
  • SpotlightBackdrop     — radial-gradient Canvas with optional image overlay
  • ParticleDrift         — slow upward gold sparkles for the main menu
  • Confetti              — celebratory burst for victory
  • pulse_widget          — flash a widget background N times
  • shake_widget          — left/right shake animation
  • glow_ring             — single-shot expanding ring on a Canvas
  • load_image            — safe PIL/Tk image loader with cache
"""

from __future__ import annotations

import math
import random
import tkinter as tk
from pathlib import Path

from styles import (
    BG_DARK, BG_PANEL, BG_CARD,
    SPOTLIGHT_INNER, SPOTLIGHT_MID, SPOTLIGHT_OUTER,
    PARTICLE_COLORS, CONFETTI_COLORS,
    ACCENT_GOLD, ACCENT_GOLD_2,
    SHAKE_DURATION, SHAKE_AMPLITUDE,
)

# ── Optional Pillow for image loading ────────────────────────────────
try:
    from PIL import Image, ImageTk
    _PIL_OK = True
except ImportError:
    _PIL_OK = False

_image_cache: dict[tuple[str, int, int], "ImageTk.PhotoImage"] = {}


def load_image(path: Path, width: int | None = None,
               height: int | None = None) -> "ImageTk.PhotoImage | None":
    """Load and optionally resize an image. Returns None if Pillow missing
    or the file isn't there. Caches by (path, size)."""
    if not _PIL_OK or not path.exists():
        return None
    key = (str(path), width or 0, height or 0)
    if key in _image_cache:
        return _image_cache[key]
    try:
        img = Image.open(path).convert("RGBA")
        if width and height:
            img = img.resize((width, height), Image.LANCZOS)
        elif width:
            ratio = width / img.width
            img = img.resize((width, int(img.height * ratio)), Image.LANCZOS)
        elif height:
            ratio = height / img.height
            img = img.resize((int(img.width * ratio), height), Image.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        _image_cache[key] = photo
        return photo
    except Exception as exc:
        print(f"[effects] image load failed {path}: {exc}")
        return None


# ═════════════════════════════════════════════════════════════════════
#  Spotlight backdrop — radial gradient with optional image overlay
# ═════════════════════════════════════════════════════════════════════
class SpotlightBackdrop(tk.Canvas):
    """Full-screen Canvas painting a radial gradient with optional
    overlaid background image and optional drifting gold sparkles.
    All children should be embedded via create_window."""

    def __init__(self, parent, image_path: Path | None = None,
                 drift: bool = False, drift_count: int = 18, **kw):
        super().__init__(parent, bg=BG_DARK, highlightthickness=0, **kw)
        self._image_path = image_path
        self._photo = None
        self._drift_enabled = drift
        self._drift_count = drift_count
        self._drift_particles: list[dict] = []
        self._drift_job: str | None = None
        self._last_w = 0
        self._last_h = 0
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, _event=None):
        w = max(self.winfo_width(), 1)
        h = max(self.winfo_height(), 1)
        if w < 20 or h < 20:
            return
        # Only redraw backdrop on actual size change
        if (w, h) != (self._last_w, self._last_h):
            self.delete("bg")
            self._draw_gradient(w, h)
            self._draw_image(w, h)
            self._last_w, self._last_h = w, h
            try:
                self.tag_lower("bg")
            except tk.TclError:
                pass
        if self._drift_enabled and self._drift_job is None:
            self._start_drift()

    def _draw_gradient(self, w: int, h: int):
        cx = w / 2
        cy = h / 2
        max_r = max(w, h) * 1.0
        steps = 28
        for i in range(steps, 0, -1):
            t = i / steps
            r = max_r * t
            col = _blend_three(SPOTLIGHT_INNER, SPOTLIGHT_MID,
                               SPOTLIGHT_OUTER, t)
            self.create_oval(cx - r, cy - r, cx + r, cy + r,
                             fill=col, outline="", tags="bg")
        # Faint stars
        for _ in range(60):
            x = random.randint(0, w)
            y = random.randint(0, h)
            s = random.choice([1, 1, 1, 2])
            shade = random.choice(["#1F2E5A", "#2C3E80", "#FFFFFF"])
            self.create_oval(x, y, x + s, y + s, fill=shade,
                             outline="", tags="bg")

    def _draw_image(self, w: int, h: int):
        if self._image_path is None:
            return
        self._photo = load_image(self._image_path, width=w, height=h)
        if self._photo is not None:
            self.create_image(w / 2, h / 2, image=self._photo, tags="bg")

    # ── drift particles painted directly on this canvas ──────────────
    def _start_drift(self):
        w = self.winfo_width()
        h = self.winfo_height()
        for _ in range(self._drift_count):
            self._drift_particles.append(self._make_drift(w, h, fresh=False))
        self._tick_drift()

    def _make_drift(self, w: int, h: int, fresh: bool = True):
        x = random.randint(0, w)
        y = h + 10 if fresh else random.randint(0, h)
        size = random.randint(2, 5)
        col = random.choice([ACCENT_GOLD, ACCENT_GOLD_2,
                             "#FFE680", "#FFFFFF"])
        pid = self.create_oval(x - size, y - size, x + size, y + size,
                                fill=col, outline="", tags="drift")
        return {
            "id": pid, "x": x, "y": y, "size": size,
            "vy": -random.uniform(0.3, 0.9),
            "wobble": random.uniform(0, 6.28),
            "wobble_speed": random.uniform(0.04, 0.1),
        }

    def _tick_drift(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 20:
            self._drift_job = self.after(80, self._tick_drift)
            return
        for p in self._drift_particles:
            p["y"] += p["vy"]
            p["wobble"] += p["wobble_speed"]
            x = p["x"] + math.sin(p["wobble"]) * 1.5
            s = p["size"]
            try:
                self.coords(p["id"], x - s, p["y"] - s, x + s, p["y"] + s)
            except tk.TclError:
                continue
            if p["y"] < -10:
                try:
                    self.delete(p["id"])
                except tk.TclError:
                    pass
        self._drift_particles = [p for p in self._drift_particles if p["y"] >= -10]
        while len(self._drift_particles) < self._drift_count:
            self._drift_particles.append(self._make_drift(w, h, fresh=True))
        self._drift_job = self.after(50, self._tick_drift)

    def destroy(self):
        if self._drift_job:
            try:
                self.after_cancel(self._drift_job)
            except Exception:
                pass
        super().destroy()


def _blend(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def _blend_three(c1: str, c2: str, c3: str, t: float) -> str:
    """Blend across three stops. t=0 → c1, t=0.5 → c2, t=1 → c3."""
    if t < 0.5:
        return _blend(c1, c2, t * 2)
    return _blend(c2, c3, (t - 0.5) * 2)


# ═════════════════════════════════════════════════════════════════════
#  Particle drift — slow rising gold sparkles for the main menu
# ═════════════════════════════════════════════════════════════════════
class ParticleDrift(tk.Canvas):
    """Sparkles drift slowly upward and fade out. Lightweight CPU cost."""

    def __init__(self, parent, count: int = 18, **kw):
        super().__init__(parent, bg=BG_DARK, highlightthickness=0, **kw)
        self._count = count
        self._particles: list[dict] = []
        self._job: str | None = None
        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, _event=None):
        if self._job is None:
            self._spawn_initial()
            self._tick()

    def _spawn_initial(self):
        w = max(self.winfo_width(), 200)
        h = max(self.winfo_height(), 200)
        for _ in range(self._count):
            self._particles.append(self._make_particle(w, h, fresh=False))

    def _make_particle(self, w: int, h: int, fresh: bool = True):
        x = random.randint(0, w)
        y = h + 10 if fresh else random.randint(0, h)
        size = random.randint(2, 5)
        col = random.choice([ACCENT_GOLD, ACCENT_GOLD_2,
                             "#FFE680", "#FFFFFF"])
        pid = self.create_oval(x - size, y - size, x + size, y + size,
                               fill=col, outline="")
        return {
            "id": pid, "x": x, "y": y, "size": size, "col": col,
            "vy": -random.uniform(0.3, 0.9),
            "wobble": random.uniform(0, 6.28),
            "wobble_speed": random.uniform(0.04, 0.1),
            "life": 1.0,
        }

    def _tick(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 20 or h < 20:
            self._job = self.after(80, self._tick)
            return
        for p in self._particles:
            p["y"] += p["vy"]
            p["wobble"] += p["wobble_speed"]
            x = p["x"] + math.sin(p["wobble"]) * 1.5
            s = p["size"]
            self.coords(p["id"], x - s, p["y"] - s, x + s, p["y"] + s)
            if p["y"] < -10:
                self.delete(p["id"])
        self._particles = [p for p in self._particles if p["y"] >= -10]
        # spawn new
        while len(self._particles) < self._count:
            self._particles.append(self._make_particle(w, h, fresh=True))
        self._job = self.after(50, self._tick)

    def destroy(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
        super().destroy()


# ═════════════════════════════════════════════════════════════════════
#  Confetti — celebratory burst (used on victory)
# ═════════════════════════════════════════════════════════════════════
def confetti_burst(canvas: tk.Canvas, duration_ms: int = 4000,
                   pieces: int = 90) -> None:
    """Fire ribbon-style confetti from the top of the canvas."""
    w = max(canvas.winfo_width(), 600)
    h = max(canvas.winfo_height(), 400)
    items = []
    for _ in range(pieces):
        x = random.randint(0, w)
        y = random.randint(-h, 0)
        size = random.randint(4, 9)
        col = random.choice(CONFETTI_COLORS)
        pid = canvas.create_rectangle(x, y, x + size, y + size * 2,
                                       fill=col, outline="")
        items.append({
            "id": pid, "x": float(x), "y": float(y),
            "vx": random.uniform(-1.2, 1.2),
            "vy": random.uniform(2.0, 4.5),
            "size": size, "spin": random.uniform(-0.2, 0.2),
            "angle": 0.0,
        })

    def step(elapsed: int):
        if elapsed >= duration_ms:
            for it in items:
                canvas.delete(it["id"])
            return
        for it in items:
            it["x"] += it["vx"]
            it["y"] += it["vy"]
            it["vy"] += 0.05
            it["angle"] += it["spin"]
            s = it["size"]
            # simple stretch effect using rectangle
            stretch = abs(math.cos(it["angle"])) * s + 2
            canvas.coords(it["id"], it["x"], it["y"],
                          it["x"] + stretch, it["y"] + s * 2)
            if it["y"] > canvas.winfo_height() + 20:
                it["y"] = -10
                it["x"] = random.randint(0, w)
        canvas.after(30, lambda: step(elapsed + 30))

    step(0)


# ═════════════════════════════════════════════════════════════════════
#  Pulse / shake / glow helpers
# ═════════════════════════════════════════════════════════════════════
def pulse_widget(widget: tk.Widget, colors: tuple[str, str],
                 pulses: int = 3, period_ms: int = 220,
                 on_done=None) -> None:
    """Alternate widget bg between colors[0] and colors[1] N times."""
    def step(i: int):
        if i >= pulses * 2:
            try:
                widget.configure(bg=colors[0])
            except tk.TclError:
                return
            if on_done:
                on_done()
            return
        try:
            widget.configure(bg=colors[i % 2])
        except tk.TclError:
            return
        widget.after(period_ms, lambda: step(i + 1))
    step(0)


def shake_widget(widget: tk.Widget, duration_ms: int = SHAKE_DURATION,
                 amplitude: int = SHAKE_AMPLITUDE) -> None:
    """Shake a gridded widget left/right using padx tweaks."""
    try:
        info = widget.grid_info()
    except tk.TclError:
        return
    if not info:
        return
    orig_padx = info.get("padx", 0)
    base = orig_padx if isinstance(orig_padx, int) else 6
    steps = duration_ms // 40
    offsets = [amplitude, -amplitude] * (steps // 2)
    if not offsets:
        return

    def step(i: int):
        if i >= len(offsets):
            try:
                widget.grid_configure(padx=base)
            except tk.TclError:
                return
            return
        try:
            widget.grid_configure(padx=(base + offsets[i], base - offsets[i]))
        except tk.TclError:
            return
        widget.after(40, lambda: step(i + 1))
    step(0)


def glow_ring(canvas: tk.Canvas, x: int, y: int, color: str,
              max_radius: int = 80, duration_ms: int = 500) -> None:
    """Single expanding ring centred at (x, y)."""
    rid = canvas.create_oval(x - 4, y - 4, x + 4, y + 4,
                              outline=color, width=3)
    steps = duration_ms // 30

    def step(i: int):
        if i >= steps:
            try:
                canvas.delete(rid)
            except tk.TclError:
                pass
            return
        t = i / steps
        r = int(4 + (max_radius - 4) * t)
        try:
            canvas.coords(rid, x - r, y - r, x + r, y + r)
            # fade by widening then thinning width
            w = max(1, int(3 * (1 - t)))
            canvas.itemconfigure(rid, width=w)
        except tk.TclError:
            return
        canvas.after(30, lambda: step(i + 1))

    step(0)
