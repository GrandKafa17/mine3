"""
ui_manager.py — Full Tkinter GUI for Who Wants to Be a Millionaire.

Signature-show visual treatment:
  • Spotlight backdrop with drifting gold particles
  • Optional background images (assets/images/*.png)
  • Logo image on the main menu (Canvas text fallback)
  • Lock-in pulse, correct flash, wrong shake
  • Confetti burst on victory
  • Background music + SFX through pygame.mixer
"""

from __future__ import annotations

import math
import random
import tkinter as tk
from tkinter import messagebox
from typing import Callable

from game_controller import GameController
from save_manager import SaveManager
from database import fetch_high_scores, fetch_all_categories
from audio_manager import audio
from effects import (
    SpotlightBackdrop, load_image, confetti_burst,
    pulse_widget, shake_widget, glow_ring,
)
from styles import (
    BG_DARK, BG_PANEL, BG_CARD, BG_HIGHLIGHT, BG_INPUT,
    ACCENT_GOLD, ACCENT_GOLD_2, ACCENT_BLUE, ACCENT_CYAN, ACCENT_ORANGE,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_DARK,
    CORRECT_GREEN, CORRECT_GLOW, WRONG_RED, WRONG_GLOW,
    LOCKIN_ORANGE, DISABLED_GREY,
    CHECKPOINT_BG, CURRENT_BG, CURRENT_FG,
    TIMER_WARN, TIMER_DANGER, TIMER_SAFE,
    AUDIENCE_COLOR, AUDIENCE_GLOW, AUDIENCE_CHEER,
    PARTICLE_COLORS, MONEY_GREEN, BUCKET_COLOR, BUCKET_ACCENT,
    FONT_TITLE, FONT_SUBTITLE, FONT_HEADING, FONT_BODY, FONT_BODY_BOLD,
    FONT_SMALL, FONT_SMALL_BOLD, FONT_OPTION, FONT_OPTION_B,
    FONT_PRIZE, FONT_PRIZE_B, FONT_TIMER, FONT_BUTTON,
    FONT_HUGE, FONT_MEGA, FONT_LOGO,
    PAD_X, PAD_Y, WINDOW_MIN_W, WINDOW_MIN_H,
    AUDIENCE_H, CLOCK_SIZE,
    DELAY_LOCK, DELAY_REVEAL, DELAY_NEXT, QUESTION_TIME,
    FANFARE_DURATION, MONEY_ANIM_DUR, CONFETTI_DURATION,
    LOCKIN_PULSES, LOCKIN_PERIOD,
    PRIZE_LADDER, CHECKPOINTS,
    IMG_MENU_BG, IMG_GAME_BG, IMG_GAMEOVER_BG, IMG_VICTORY_BG, IMG_LOGO,
)

OPTION_LABELS = ("A", "B", "C", "D")
OPTION_KEYS   = ("option_a", "option_b", "option_c", "option_d")


def _fmt(value: int) -> str:
    return f"${value:,}"


# ═════════════════════════════════════════════════════════════════════
#  Application root
# ═════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Who Wants to Be a Millionaire?")
        self.configure(bg=BG_DARK)
        self.minsize(WINDOW_MIN_W, WINDOW_MIN_H)
        self.geometry(f"{WINDOW_MIN_W}x{WINDOW_MIN_H}")
        self.resizable(True, True)
        self.update_idletasks()
        x = (self.winfo_screenwidth() - WINDOW_MIN_W) // 2
        y = (self.winfo_screenheight() - WINDOW_MIN_H) // 2
        self.geometry(f"+{x}+{y}")
        self.timer_enabled: bool = True
        self.sound_enabled: bool = True
        audio.set_enabled(self.sound_enabled)
        self._frame: tk.Frame | None = None
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_main_menu()

    def _on_close(self) -> None:
        audio.stop_music(fade_ms=200)
        self.destroy()

    def _clear(self) -> None:
        if self._frame:
            self._frame.destroy()

    def show_main_menu(self) -> None:
        self._clear()
        audio.play_music("menu_music", loop=True, volume=0.3)
        self._frame = MainMenuScreen(self); self._frame.pack(fill="both", expand=True)

    def show_topic_select(self, player_name: str) -> None:
        self._clear(); self._frame = TopicSelectScreen(self, player_name); self._frame.pack(fill="both", expand=True)

    def show_game(self, controller: GameController | None = None,
                  player_name: str = "Player",
                  categories: list[str] | None = None) -> None:
        self._clear()
        if controller is None:
            controller = GameController(player_name=player_name,
                                        timer_enabled=self.timer_enabled,
                                        categories=categories)
        audio.play_music("gameplay_bed", loop=True, volume=0.35)
        self._frame = GameScreen(self, controller)
        self._frame.pack(fill="both", expand=True)

    def show_game_over(self, ctrl: GameController) -> None:
        self._clear()
        if ctrl.victory:
            audio.play_music("victory_music", loop=False, volume=0.7)
        else:
            audio.play_music("gameover_music", loop=False, volume=0.6)
        self._frame = GameOverScreen(self, ctrl); self._frame.pack(fill="both", expand=True)

    def show_high_scores(self) -> None:
        self._clear(); self._frame = HighScoreScreen(self); self._frame.pack(fill="both", expand=True)

    def show_settings(self) -> None:
        self._clear(); self._frame = SettingsScreen(self); self._frame.pack(fill="both", expand=True)

    def show_load_game(self) -> None:
        self._clear(); self._frame = LoadGameScreen(self); self._frame.pack(fill="both", expand=True)


# ═════════════════════════════════════════════════════════════════════
#  Reusable button helper — gold glow on hover + click SFX
# ═════════════════════════════════════════════════════════════════════
def _make_btn(parent, text, command, bg, fg=TEXT_PRIMARY, font=FONT_BUTTON,
              width=28, hover_bg=ACCENT_BLUE, hover_fg=None, sfx="button_click",
              **kw):
    btn = tk.Label(parent, text=text, font=font, fg=fg, bg=bg,
                   cursor="hand2", anchor="center", width=width,
                   borderwidth=2, relief="flat", **kw)
    btn.pack(pady=5, ipady=10)

    def on_enter(_e):
        btn.configure(bg=hover_bg)
        if hover_fg:
            btn.configure(fg=hover_fg)
        audio.play_sfx("hover", volume=0.3)

    def on_leave(_e):
        btn.configure(bg=bg, fg=fg)

    def on_click(_e):
        audio.play_sfx(sfx)
        command()

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    btn.bind("<Button-1>", on_click)
    return btn


# ═════════════════════════════════════════════════════════════════════
#  Base screen with a spotlight backdrop
# ═════════════════════════════════════════════════════════════════════
class _BackdropScreen(tk.Frame):
    """Frame with a spotlight Canvas filling it. Subclasses build their
    content by calling self._content_window(child_frame, x_rel, y_rel)."""

    def __init__(self, app: App, image_path=None, drift: bool = False) -> None:
        super().__init__(app, bg=BG_DARK)
        self.app = app
        self.backdrop = SpotlightBackdrop(self, image_path=image_path,
                                           drift=drift)
        self.backdrop.pack(fill="both", expand=True)
        self._embedded_windows: list[int] = []

    def _embed(self, widget: tk.Widget, relx: float = 0.5, rely: float = 0.5,
               anchor: str = "center") -> int:
        """Place a widget on the backdrop canvas using relative coordinates."""
        self.backdrop.update_idletasks()
        w = self.backdrop.winfo_width() or WINDOW_MIN_W
        h = self.backdrop.winfo_height() or WINDOW_MIN_H
        win_id = self.backdrop.create_window(int(w * relx), int(h * rely),
                                              window=widget, anchor=anchor)
        self._embedded_windows.append(win_id)

        # Keep window glued to its relative position on resize
        def on_resize(_e=None, wid=win_id, rx=relx, ry=rely):
            cw = self.backdrop.winfo_width()
            ch = self.backdrop.winfo_height()
            try:
                self.backdrop.coords(wid, int(cw * rx), int(ch * ry))
            except tk.TclError:
                pass
        self.backdrop.bind("<Configure>", on_resize, add="+")
        return win_id


# ═════════════════════════════════════════════════════════════════════
#  Main Menu
# ═════════════════════════════════════════════════════════════════════
class MainMenuScreen(_BackdropScreen):
    def __init__(self, app: App) -> None:
        super().__init__(app, image_path=IMG_MENU_BG, drift=True)

        # ── Content card: name entry + buttons ─────────────────────
        card = tk.Frame(self.backdrop, bg=BG_PANEL,
                         highlightbackground=ACCENT_GOLD,
                         highlightthickness=2)
        inner = tk.Frame(card, bg=BG_PANEL)
        inner.pack(padx=40, pady=30)

        nf = tk.Frame(inner, bg=BG_PANEL)
        nf.pack(pady=(0, 18))
        tk.Label(nf, text="YOUR NAME", font=FONT_SMALL_BOLD,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack()
        self.name_var = tk.StringVar(value="Player")
        e = tk.Entry(nf, textvariable=self.name_var, font=FONT_HEADING,
                     bg=BG_INPUT, fg=ACCENT_GOLD,
                     insertbackground=ACCENT_GOLD, relief="flat",
                     width=22, justify="center")
        e.pack(ipady=8, pady=(6, 0))
        e.select_range(0, "end"); e.focus_set()

        _make_btn(inner, "\u25b6  START NEW GAME", self._start, ACCENT_BLUE,
                  hover_bg=ACCENT_GOLD, hover_fg=TEXT_DARK)
        _make_btn(inner, "\U0001f4be  Load Saved Game",
                  lambda: app.show_load_game(), BG_HIGHLIGHT)
        _make_btn(inner, "\U0001f3c6  High Scores",
                  lambda: app.show_high_scores(), BG_HIGHLIGHT)
        _make_btn(inner, "\u2699  Settings",
                  lambda: app.show_settings(), BG_HIGHLIGHT)
        _make_btn(inner, "\u2715  Exit",
                  app._on_close, "#5A1A1A")

        self._embed(card, relx=0.5, rely=0.5)

    def _start(self) -> None:
        name = self.name_var.get().strip() or "Player"
        self.app.show_topic_select(name)


# ═════════════════════════════════════════════════════════════════════
#  Topic Selection
# ═════════════════════════════════════════════════════════════════════
class TopicSelectScreen(_BackdropScreen):
    def __init__(self, app: App, player_name: str) -> None:
        super().__init__(app, image_path=IMG_MENU_BG, drift=False)
        self.player_name = player_name
        self.categories = fetch_all_categories()
        self.vars: dict[str, tk.BooleanVar] = {}

        card = tk.Frame(self.backdrop, bg=BG_PANEL,
                         highlightbackground=ACCENT_GOLD,
                         highlightthickness=2)
        c = tk.Frame(card, bg=BG_PANEL)
        c.pack(padx=40, pady=30)

        tk.Label(c, text="SELECT TOPICS", font=FONT_TITLE,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack(pady=(0, 8))
        tk.Label(c, text="Choose categories to include (all selected by default)",
                 font=FONT_SMALL, fg=TEXT_SECONDARY,
                 bg=BG_PANEL).pack(pady=(0, 16))

        grid = tk.Frame(c, bg=BG_PANEL)
        grid.pack()
        for i, cat in enumerate(self.categories):
            var = tk.BooleanVar(value=True)
            self.vars[cat] = var
            row, col = divmod(i, 2)
            cb = tk.Checkbutton(grid, text=f"  {cat}", variable=var,
                                font=FONT_BODY, fg=TEXT_PRIMARY, bg=BG_CARD,
                                selectcolor=BG_HIGHLIGHT, activebackground=BG_CARD,
                                activeforeground=ACCENT_GOLD, anchor="w", width=22,
                                padx=12, pady=6, borderwidth=0)
            cb.grid(row=row, column=col, padx=8, pady=4, sticky="ew")

        btn_frame = tk.Frame(c, bg=BG_PANEL); btn_frame.pack(pady=(20, 0))
        _make_btn(btn_frame, "\u2714  Select All", self._select_all, BG_HIGHLIGHT, width=14)
        _make_btn(btn_frame, "\u2718  Deselect All", self._deselect_all, BG_HIGHLIGHT, width=14)
        _make_btn(c, "\u25b6  Start Game", self._start, ACCENT_BLUE,
                  hover_bg=ACCENT_GOLD, hover_fg=TEXT_DARK)
        _make_btn(c, "\u2190  Back", lambda: self.app.show_main_menu(), BG_HIGHLIGHT)

        self._embed(card, relx=0.5, rely=0.5)

    def _select_all(self):
        for v in self.vars.values(): v.set(True)

    def _deselect_all(self):
        for v in self.vars.values(): v.set(False)

    def _start(self) -> None:
        selected = [c for c, v in self.vars.items() if v.get()]
        if not selected:
            messagebox.showwarning("No Topics", "Please select at least one topic.")
            return
        cats = selected if len(selected) < len(self.categories) else None
        self.app.show_game(player_name=self.player_name, categories=cats)


# ═════════════════════════════════════════════════════════════════════
#  Audience Strip
# ═════════════════════════════════════════════════════════════════════
class AudienceStrip(tk.Canvas):
    """Row of silhouette figures that cheer on demand."""

    def __init__(self, parent, height=AUDIENCE_H, flip=False, **kw):
        super().__init__(parent, bg=BG_DARK, height=height,
                         highlightthickness=0, **kw)
        self._flip = flip
        self._figures: list[list[int]] = []
        self._cheering = False
        self._cheer_step = 0
        self.bind("<Configure>", self._draw)

    def _draw(self, event=None):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 20:
            return
        spacing = 32
        count = max(1, w // spacing)
        self._figures = []
        for i in range(count):
            cx = spacing // 2 + i * spacing
            items = self._draw_person(cx, h)
            self._figures.append(items)

    def _draw_person(self, cx, h):
        items = []
        if self._flip:
            head_cy = h - 12
            body_top = 4
            body_bot = h - 18
        else:
            head_cy = 12
            body_top = 18
            body_bot = h - 4
        r = 5 + random.randint(0, 2)
        shade = self._rand_shade()
        items.append(self.create_oval(cx - r, head_cy - r, cx + r, head_cy + r,
                                      fill=shade, outline=""))
        bw = 6 + random.randint(0, 4)
        items.append(self.create_polygon(
            cx - bw, body_bot, cx + bw, body_bot,
            cx + bw - 2, body_top, cx - bw + 2, body_top,
            fill=shade, outline=""))
        return items

    def _rand_shade(self):
        v = random.randint(30, 70)
        b = v + random.randint(10, 40)
        return f"#{v:02x}{v:02x}{min(b, 255):02x}"

    def cheer(self, duration_ms=1200):
        self._cheering = True
        self._cheer_step = 0
        self._animate_cheer(duration_ms)

    def _animate_cheer(self, total_ms):
        if not self._cheering or self._cheer_step * 60 > total_ms:
            self._cheering = False
            return
        for fig_items in self._figures:
            dy = random.choice([-3, -2, -1, 0, 1, 2, 3])
            for item_id in fig_items:
                try:
                    self.move(item_id, 0, dy)
                except tk.TclError:
                    pass
        self._cheer_step += 1
        self.after(60, lambda: self._animate_cheer(total_ms))

    def settle(self):
        self._cheering = False
        self._draw()


# ═════════════════════════════════════════════════════════════════════
#  Analogue Clock
# ═════════════════════════════════════════════════════════════════════
class AnalogClock(tk.Canvas):
    def __init__(self, parent, size=CLOCK_SIZE, **kw):
        super().__init__(parent, width=size, height=size, bg=BG_DARK,
                         highlightthickness=0, **kw)
        self._size = size
        self._cx = size // 2
        self._cy = size // 2
        self._r = size // 2 - 8
        self._time_left = QUESTION_TIME
        self._total = QUESTION_TIME
        self._draw_face()

    def _draw_face(self):
        self.delete("face")
        cx, cy, r = self._cx, self._cy, self._r
        self.create_oval(cx - r, cy - r, cx + r, cy + r,
                         outline=ACCENT_GOLD, width=3, fill=BG_PANEL, tags="face")
        for i in range(60):
            angle = math.radians(i * 6 - 90)
            inner = r - (10 if i % 5 == 0 else 5)
            outer = r - 2
            x1, y1 = cx + inner * math.cos(angle), cy + inner * math.sin(angle)
            x2, y2 = cx + outer * math.cos(angle), cy + outer * math.sin(angle)
            w = 2 if i % 5 == 0 else 1
            col = ACCENT_GOLD if i % 5 == 0 else TEXT_SECONDARY
            self.create_line(x1, y1, x2, y2, fill=col, width=w, tags="face")
        for i in range(0, QUESTION_TIME + 1, 5):
            if i == 0:
                continue
            frac = i / self._total
            angle = math.radians(frac * 360 - 90)
            nr = r - 22
            nx, ny = cx + nr * math.cos(angle), cy + nr * math.sin(angle)
            self.create_text(nx, ny, text=str(i), fill=TEXT_SECONDARY,
                             font=("Consolas", 9), tags="face")
        self.create_oval(cx - 4, cy - 4, cx + 4, cy + 4,
                         fill=ACCENT_GOLD, outline="", tags="face")

    def set_time(self, time_left: int, total: int | None = None):
        if total is not None:
            self._total = total
        self._time_left = time_left
        self._draw_hand()

    def _draw_hand(self):
        self.delete("hand")
        cx, cy, r = self._cx, self._cy, self._r
        elapsed = self._total - self._time_left
        frac = elapsed / max(self._total, 1)

        if self._time_left <= 5:
            col = TIMER_DANGER
        elif self._time_left <= 10:
            col = TIMER_WARN
        else:
            col = TIMER_SAFE

        angle = math.radians(frac * 360 - 90)
        hand_len = r - 18
        hx = cx + hand_len * math.cos(angle)
        hy = cy + hand_len * math.sin(angle)
        self.create_line(cx, cy, hx, hy, fill=col, width=3,
                         capstyle="round", tags="hand")

    def clear(self):
        self.delete("hand")


# ═════════════════════════════════════════════════════════════════════
#  Effects Canvas (fanfare + money bucket)
# ═════════════════════════════════════════════════════════════════════
class EffectsCanvas(tk.Canvas):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG_DARK, highlightthickness=0, **kw)
        self._particles: list[dict] = []
        self._money_items: list[dict] = []
        self._animating = False
        self._bucket_id = None

    def fanfare(self, cx: int | None = None, cy: int | None = None,
                duration_ms: int = FANFARE_DURATION):
        w = self.winfo_width()
        h = self.winfo_height()
        cx = cx or w // 2
        cy = cy or h // 2
        self._particles = []
        for _ in range(55):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 9)
            size = random.randint(3, 9)
            col = random.choice(PARTICLE_COLORS)
            pid = self.create_oval(cx - size, cy - size, cx + size, cy + size,
                                    fill=col, outline="")
            self._particles.append({
                "id": pid, "x": cx, "y": cy,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 2,
                "size": size, "life": 1.0,
            })
        self._animating = True
        self._animate_fanfare(duration_ms, 0)

    def _animate_fanfare(self, total_ms, elapsed):
        if elapsed >= total_ms or not self._animating:
            for p in self._particles:
                try:
                    self.delete(p["id"])
                except tk.TclError:
                    pass
            self._particles = []
            self._animating = False
            return
        for p in self._particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.15
            p["life"] -= 0.03
            if p["life"] > 0:
                s = int(p["size"] * p["life"])
                try:
                    self.coords(p["id"], p["x"] - s, p["y"] - s,
                                p["x"] + s, p["y"] + s)
                except tk.TclError:
                    pass
            else:
                try:
                    self.delete(p["id"])
                except tk.TclError:
                    pass
        self.after(30, lambda: self._animate_fanfare(total_ms, elapsed + 30))

    def money_drop(self, prize_text: str, duration_ms: int = MONEY_ANIM_DUR):
        w = self.winfo_width()
        h = self.winfo_height()
        bucket_w, bucket_h = 80, 50
        bx = w // 2 - bucket_w // 2
        by = h - bucket_h - 10

        self._bucket_id = self.create_polygon(
            bx, by, bx + bucket_w, by,
            bx + bucket_w - 10, by + bucket_h,
            bx + 10, by + bucket_h,
            fill=BUCKET_COLOR, outline=BUCKET_ACCENT, width=2)

        self._money_items = []
        for i in range(10):
            sx = w // 2 + random.randint(-120, 120)
            sy = random.randint(-30, 30)
            tid = self.create_text(sx, sy, text="$", font=("Consolas", 18, "bold"),
                                    fill=MONEY_GREEN)
            self._money_items.append({
                "id": tid, "x": float(sx), "y": float(sy),
                "target_x": float(w // 2), "target_y": float(by),
                "delay": i * 60,
            })
        self._animate_money(duration_ms, 0)

    def _animate_money(self, total_ms, elapsed):
        if elapsed >= total_ms:
            for m in self._money_items:
                try:
                    self.delete(m["id"])
                except tk.TclError:
                    pass
            if self._bucket_id:
                try:
                    self.delete(self._bucket_id)
                except tk.TclError:
                    pass
            self._money_items = []
            return
        for m in self._money_items:
            if elapsed < m["delay"]:
                continue
            frac = min(1.0, (elapsed - m["delay"]) / (total_ms * 0.6))
            ease = frac * frac
            nx = m["x"] + (m["target_x"] - m["x"]) * ease
            ny = m["y"] + (m["target_y"] - m["y"]) * ease
            try:
                self.coords(m["id"], nx, ny)
            except tk.TclError:
                pass
        self.after(25, lambda: self._animate_money(total_ms, elapsed + 25))


# ═════════════════════════════════════════════════════════════════════
#  Game Screen
# ═════════════════════════════════════════════════════════════════════
class GameScreen(tk.Frame):

    def __init__(self, app: App, controller: GameController) -> None:
        super().__init__(app, bg=BG_DARK)
        self.app = app
        self.gc = controller
        self._locked = False
        self._selected: str | None = None
        self._timer_id: str | None = None
        self._time_left: int = QUESTION_TIME
        self._last_tick_played: int = -1
        self._option_btns: dict[str, tk.Label] = {}
        self._prize_labels: list[tk.Label] = []
        self._build_ui()
        self._show_question()

    def _build_ui(self) -> None:
        # All children use .place() so the backdrop label shows through any
        # gaps between panels. Layout constants:
        side_w = 200          # left/right panel width
        margin_lr = 80        # gap from window edge to side panels
        gap_x = 24            # gap between side panels and centre
        margin_t = AUDIENCE_H + 14  # space above panels (aud strip + top bar)
        margin_b = AUDIENCE_H + 12  # space below panels (aud strip + gap)

        # ── Game backdrop image (fills the whole frame, sits at the back) ─
        # Backdrop canvas: draws game_bg AND hosts fanfare/money-drop
        # effects directly (no separate opaque fx canvas needed).
        self._bg_canvas = EffectsCanvas(self)
        self._bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._bg_photo = load_image(IMG_GAME_BG,
                                     width=WINDOW_MIN_W, height=WINDOW_MIN_H)
        self._bg_item = None
        if self._bg_photo is not None:
            self._bg_item = self._bg_canvas.create_image(
                WINDOW_MIN_W // 2, WINDOW_MIN_H // 2,
                image=self._bg_photo, tags="bg")
        # Rescale bg image to the current window size on resize
        self.bind("<Configure>", self._on_resize_bg)

        # ── Top audience strip ───────────────────────────────────────
        self._aud_top = AudienceStrip(self, height=AUDIENCE_H, flip=False)
        self._aud_top.place(x=0, y=0, relwidth=1, height=AUDIENCE_H)

        # ── Top info bar — centred, with bg showing on both sides ────
        top = tk.Frame(self, bg=BG_PANEL,
                       highlightbackground=ACCENT_GOLD, highlightthickness=1)
        self._q_counter = tk.Label(top, text="", font=FONT_BODY_BOLD,
                                    fg=ACCENT_CYAN, bg=BG_PANEL)
        self._q_counter.pack(side="left", padx=PAD_X, pady=6)
        self._player_lbl = tk.Label(top, text=f"  {self.gc.player_name}",
                                     font=FONT_BODY, fg=TEXT_SECONDARY, bg=BG_PANEL)
        self._player_lbl.pack(side="left", padx=10)
        self._prize_display = tk.Label(top, text="", font=FONT_BODY_BOLD,
                                        fg=ACCENT_GOLD, bg=BG_PANEL)
        self._prize_display.pack(side="right", padx=PAD_X, pady=6)
        top.place(relx=0.5, y=AUDIENCE_H + 6, anchor="n",
                  relwidth=1, width=-2 * margin_lr)

        # ── LEFT panel — prize ladder ────────────────────────────────
        left = tk.Frame(self, bg=BG_PANEL,
                        highlightbackground=ACCENT_GOLD, highlightthickness=1)
        tk.Label(left, text="PRIZE LADDER", font=FONT_SMALL_BOLD,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack(pady=(10, 4))
        self._prize_labels = []
        for i in range(14, -1, -1):
            lbl = tk.Label(left, text=f" {i+1:>2}. {_fmt(PRIZE_LADDER[i]):>12} ",
                           font=FONT_PRIZE, fg=TEXT_SECONDARY, bg=BG_PANEL, anchor="w")
            lbl.pack(fill="x", padx=4, pady=1)
            self._prize_labels.append(lbl)
        left.place(x=margin_lr, y=margin_t + 44, width=side_w,
                   relheight=1, height=-(margin_t + 44 + margin_b))

        # ── RIGHT panel — clock + lifelines + actions ────────────────
        right = tk.Frame(self, bg=BG_PANEL,
                         highlightbackground=ACCENT_GOLD, highlightthickness=1)
        self._clock = AnalogClock(right, size=CLOCK_SIZE)
        self._clock.pack(pady=(8, 6))
        self._digital_timer = tk.Label(right, text="", font=FONT_TIMER,
                                        fg=ACCENT_GOLD, bg=BG_PANEL)
        self._digital_timer.pack(pady=(0, 10))
        tk.Label(right, text="LIFELINES", font=FONT_SMALL_BOLD,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack(pady=(6, 4))
        self._ll_fifty = self._ll_btn(right, "50 : 50", self._use_fifty)
        self._ll_audience = self._ll_btn(right, "\U0001f465 Audience", self._use_audience)
        self._ll_phone = self._ll_btn(right, "\U0001f4de Phone", self._use_phone)
        tk.Frame(right, bg=BG_PANEL, height=16).pack()
        self._walk_btn = self._action_btn(right, "\U0001f6b6 Walk Away", self._walk_away, "#5A3A00")
        self._save_btn = self._action_btn(right, "\U0001f4be Save", self._save_game, BG_HIGHLIGHT)
        right.place(relx=1, x=-(margin_lr + side_w), y=margin_t + 44,
                    width=side_w,
                    relheight=1, height=-(margin_t + 44 + margin_b))

        # The AnalogClock and digital timer were originally on BG_DARK;
        # adjust their internal bg to match the new BG_PANEL of `right`.
        self._clock.configure(bg=BG_PANEL)

        # ── CENTRE panel — question + options ────────────────────────
        # Two horizontal cards on transparent-ish backing: the question
        # card and the options grid. Both are placed directly on `self`
        # so the bg image shows in the gap between them.
        centre_left = margin_lr + side_w + gap_x
        centre_right_offset = margin_lr + side_w + gap_x  # symmetric

        # Question card
        self._q_label = tk.Label(self, text="", font=FONT_HEADING,
                                  fg=TEXT_PRIMARY, bg=BG_CARD,
                                  wraplength=520, justify="center", anchor="center",
                                  highlightbackground=ACCENT_GOLD,
                                  highlightthickness=2)
        q_h = 96            # question card height
        opt_gap_y = 10      # vertical gap between question card and options
        opt_row_gap = 10    # gap between option rows
        opt_col_gap = 12    # gap between option columns
        opt_h = 56          # individual option button height

        self._q_label.place(x=centre_left, y=margin_t + 44,
                            relwidth=1,
                            width=-(centre_left + centre_right_offset),
                            height=q_h)

        # Options placed directly on `self` (no wrapping frame), so the bg
        # image shows in the gaps between buttons and around them.
        opts_y0 = margin_t + 44 + q_h + opt_gap_y
        half_col_offset = -((centre_left + centre_right_offset) + opt_col_gap) / 2
        for idx, label in enumerate(OPTION_LABELS):
            r, c = divmod(idx, 2)
            btn = tk.Label(self, text="", font=FONT_OPTION, fg=TEXT_PRIMARY,
                           bg=BG_CARD, cursor="hand2", anchor="w", padx=18,
                           wraplength=260, justify="left",
                           highlightbackground=ACCENT_GOLD,
                           highlightthickness=2)
            y = opts_y0 + r * (opt_h + opt_row_gap)
            if c == 0:
                btn.place(x=centre_left, y=y,
                          relwidth=0.5, width=half_col_offset,
                          height=opt_h)
            else:
                btn.place(relx=1, x=-centre_right_offset, y=y, anchor="ne",
                          relwidth=0.5, width=half_col_offset,
                          height=opt_h)
            btn.bind("<Enter>", lambda e, b=btn: self._hover(b, True))
            btn.bind("<Leave>", lambda e, b=btn: self._hover(b, False))
            btn.bind("<Button-1>", lambda e, l=label: self._click(l))
            self._option_btns[label] = btn

        # Info banner (audience poll / phone friend result) — placed on demand
        self._info = tk.Label(self, text="", font=FONT_BODY, fg=ACCENT_CYAN,
                               bg=BG_PANEL, anchor="center",
                               wraplength=520, justify="center",
                               highlightbackground=ACCENT_GOLD,
                               highlightthickness=1)
        # not placed yet — _show_question() and lifelines call place/place_forget

        # ── Bottom audience strip ────────────────────────────────────
        self._aud_bot = AudienceStrip(self, height=AUDIENCE_H, flip=True)
        self._aud_bot.place(x=0, rely=1, y=-AUDIENCE_H, relwidth=1, height=AUDIENCE_H)

        # Stash layout constants for _show_info/_show_fx helpers
        self._centre_x = centre_left
        self._centre_right_off = centre_right_offset
        # y just below the second row of options
        self._below_opts_y = opts_y0 + 2 * opt_h + opt_row_gap + 12

    def _place_centre_below(self, widget, height: int = 80) -> None:
        widget.place(x=self._centre_x, y=self._below_opts_y,
                     relwidth=1,
                     width=-(self._centre_x + self._centre_right_off),
                     height=height)

    def _on_resize_bg(self, event):
        if event.widget is not self:
            return
        w, h = event.width, event.height
        if w < 20 or h < 20:
            return
        new_photo = load_image(IMG_GAME_BG, width=w, height=h)
        if new_photo is not None:
            self._bg_photo = new_photo
            if self._bg_item is None:
                self._bg_item = self._bg_canvas.create_image(
                    w // 2, h // 2, image=new_photo, tags="bg")
            else:
                self._bg_canvas.itemconfigure(self._bg_item, image=new_photo)
                self._bg_canvas.coords(self._bg_item, w // 2, h // 2)
            self._bg_canvas.tag_lower("bg")

    # ── widget helpers ───────────────────────────────────────────────
    def _ll_btn(self, parent, text, command):
        btn = tk.Label(parent, text=text, font=FONT_BUTTON, fg=ACCENT_GOLD,
                       bg=BG_CARD, cursor="hand2", padx=10, anchor="center",
                       highlightbackground=ACCENT_GOLD_2, highlightthickness=1)
        btn.pack(fill="x", padx=12, pady=3, ipady=6)
        btn.bind("<Button-1>", lambda e: command())
        btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=BG_HIGHLIGHT)
                 if b.cget("cursor") == "hand2" else None)
        btn.bind("<Leave>", lambda e, b=btn: b.configure(bg=BG_CARD)
                 if b.cget("cursor") == "hand2" else None)
        return btn

    def _action_btn(self, parent, text, command, bg):
        btn = tk.Label(parent, text=text, font=FONT_SMALL_BOLD, fg=TEXT_PRIMARY,
                       bg=bg, cursor="hand2", padx=10, anchor="center")
        btn.pack(fill="x", padx=12, pady=3, ipady=6)
        btn.bind("<Button-1>", lambda e: command())
        btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=ACCENT_BLUE))
        btn.bind("<Leave>", lambda e, b=btn, c=bg: b.configure(bg=c))
        return btn

    # ── question display ─────────────────────────────────────────────
    def _show_question(self):
        q = self.gc.current_question()
        if q is None:
            return
        idx = self.gc.current_index
        self._q_counter.configure(text=f"Question {idx+1} of 15")
        self._prize_display.configure(text=f"Won: {self.gc.current_prize_display}   |   "
                                           f"Playing for: {self.gc.potential_prize_display}")

        # Slide-in: fade text by stepping fg colour from BG_DARK → TEXT_PRIMARY
        self._q_label.configure(text=q["question"])
        self._fade_in_label(self._q_label, target_fg=TEXT_PRIMARY)

        for label, key in zip(OPTION_LABELS, OPTION_KEYS):
            btn = self._option_btns[label]
            if label in self.gc.visible_options:
                btn.configure(text=f"  {label}:  {q[key]}", bg=BG_CARD,
                              fg=TEXT_PRIMARY, cursor="hand2", font=FONT_OPTION)
            else:
                btn.configure(text="", bg=BG_DARK, fg=BG_DARK, cursor="")

        self._selected = None
        self._locked = False
        self._last_tick_played = -1
        self._update_ladder()
        self._update_ll()
        self._info.place_forget()
        self._start_timer()

    def _fade_in_label(self, lbl: tk.Label, target_fg: str, steps: int = 8):
        # cheap fade via colour interpolation BG_DARK → target_fg
        def blend(t):
            def hexpair(s, i): return int(s[i:i+2], 16)
            r1, g1, b1 = hexpair(BG_DARK, 1), hexpair(BG_DARK, 3), hexpair(BG_DARK, 5)
            r2, g2, b2 = hexpair(target_fg, 1), hexpair(target_fg, 3), hexpair(target_fg, 5)
            r = int(r1 + (r2 - r1) * t)
            g = int(g1 + (g2 - g1) * t)
            b = int(b1 + (b2 - b1) * t)
            return f"#{r:02x}{g:02x}{b:02x}"

        def step(i):
            if i > steps:
                try:
                    lbl.configure(fg=target_fg)
                except tk.TclError:
                    return
                return
            try:
                lbl.configure(fg=blend(i / steps))
            except tk.TclError:
                return
            lbl.after(40, lambda: step(i + 1))
        step(0)

    def _update_ladder(self):
        idx = self.gc.current_index
        for i in range(15):
            lbl = self._prize_labels[14 - i]
            cp = i in CHECKPOINTS
            if i == idx:
                lbl.configure(bg=CURRENT_BG, fg=CURRENT_FG, font=FONT_PRIZE_B)
            elif cp:
                lbl.configure(bg=CHECKPOINT_BG, fg=ACCENT_GOLD, font=FONT_PRIZE)
            elif i < idx:
                lbl.configure(bg=BG_PANEL, fg=DISABLED_GREY, font=FONT_PRIZE)
            else:
                lbl.configure(bg=BG_PANEL, fg=TEXT_SECONDARY, font=FONT_PRIZE)

    def _update_ll(self):
        ll = self.gc.lifelines
        self._set_ll(self._ll_fifty, ll.fifty_available)
        self._set_ll(self._ll_audience, ll.audience_available)
        self._set_ll(self._ll_phone, ll.phone_available)

    @staticmethod
    def _set_ll(btn, avail):
        if avail:
            btn.configure(fg=ACCENT_GOLD, bg=BG_CARD, cursor="hand2")
        else:
            btn.configure(fg=DISABLED_GREY, bg=BG_DARK, cursor="")

    # ── timer ────────────────────────────────────────────────────────
    def _start_timer(self):
        self._stop_timer()
        if not self.gc.timer_enabled:
            self._digital_timer.configure(text="")
            self._clock.clear()
            audio.stop_music(fade_ms=100)
            return
        self._time_left = QUESTION_TIME
        self._clock.set_time(QUESTION_TIME, QUESTION_TIME)
        # Continuous tick loop on the music channel for the whole question
        audio.play_music("tick", loop=True, volume=0.35)
        self._tick()

    def _tick(self):
        if self._locked:
            return
        t = self._time_left
        col = ACCENT_GOLD
        if t <= 5:
            col = TIMER_DANGER
        elif t <= 10:
            col = TIMER_WARN
        self._digital_timer.configure(text=f"{t:02d}s", fg=col)
        self._clock.set_time(t)
        if t <= 0:
            self._time_up()
            return
        self._time_left -= 1
        self._timer_id = self.after(1000, self._tick)

    def _stop_timer(self):
        if self._timer_id:
            self.after_cancel(self._timer_id)
            self._timer_id = None

    def _time_up(self):
        self._locked = True
        self._stop_timer()
        audio.stop_music(fade_ms=150)
        audio.play_sfx("time_up")
        self._digital_timer.configure(text="00s", fg=TIMER_DANGER)
        q = self.gc.current_question()
        if q:
            self._option_btns[q["correct_answer"]].configure(bg=CORRECT_GREEN, fg=TEXT_DARK)
        self.gc.submit_answer("")
        self.after(DELAY_NEXT + 600, self._end_game)

    # ── option interaction ───────────────────────────────────────────
    def _hover(self, btn, entering):
        if self._locked or btn.cget("cursor") != "hand2":
            return
        btn.configure(bg=BG_HIGHLIGHT if entering else BG_CARD)

    def _click(self, label):
        if self._locked or label not in self.gc.visible_options:
            return
        self._locked = True
        self._stop_timer()
        audio.stop_music(fade_ms=150)
        self._selected = label
        audio.play_sfx("question_lockin")
        btn = self._option_btns[label]

        # Lock-in pulse: orange flash N times, then settle on locked colour
        pulse_widget(btn, (LOCKIN_ORANGE, BG_CARD),
                     pulses=LOCKIN_PULSES, period_ms=LOCKIN_PERIOD,
                     on_done=lambda: btn.configure(bg=LOCKIN_ORANGE,
                                                    fg=TEXT_DARK,
                                                    font=FONT_OPTION_B))
        lock_total = LOCKIN_PULSES * 2 * LOCKIN_PERIOD
        # Pre-reveal dramatic sting
        self.after(lock_total + 40, lambda: audio.play_sfx("final_answer"))
        self.after(lock_total + DELAY_REVEAL, lambda: self._reveal(label))

    def _reveal(self, chosen):
        q = self.gc.current_question()
        if q is None:
            return
        correct = q["correct_answer"]
        correct_btn = self._option_btns[correct]
        correct_btn.configure(bg=CORRECT_GREEN, fg=TEXT_DARK, font=FONT_OPTION_B)
        is_correct = self.gc.submit_answer(chosen)

        if is_correct:
            audio.play_sfx("correct")
            # Soft pulse on the correct option
            pulse_widget(correct_btn, (CORRECT_GLOW, CORRECT_GREEN),
                         pulses=2, period_ms=180)
            # Fanfare bursts from the centre of the option grid; particles
            # are painted on the backdrop canvas so the bg image stays visible.
            cx = correct_btn.winfo_x() + correct_btn.winfo_width() // 2
            cy = correct_btn.winfo_y() + correct_btn.winfo_height() // 2
            self._bg_canvas.fanfare(cx=cx, cy=cy)
            self._bg_canvas.money_drop(self.gc.current_prize_display)
            self._aud_top.cheer()
            self._aud_bot.cheer()

            # Checkpoint chime
            if (self.gc.current_index - 1) in CHECKPOINTS:
                audio.play_sfx("checkpoint")

            if self.gc.game_over:
                self.after(DELAY_NEXT + 400, self._end_game)
            else:
                self.after(DELAY_NEXT + 400, self._next_q)
        else:
            audio.play_sfx("wrong")
            wrong_btn = self._option_btns[chosen] if chosen else None
            if wrong_btn is not None:
                wrong_btn.configure(bg=WRONG_RED, fg=TEXT_PRIMARY, font=FONT_OPTION_B)
                shake_widget(wrong_btn)
            self.after(DELAY_NEXT + 600, self._end_game)

    def _next_q(self):
        self._aud_top.settle()
        self._aud_bot.settle()
        self._show_question()

    # ── lifeline handlers ────────────────────────────────────────────
    def _use_fifty(self):
        if self._locked or not self.gc.lifelines.fifty_available:
            return
        audio.play_sfx("lifeline")
        keep = self.gc.use_fifty_fifty()
        if keep is None:
            return
        for label in OPTION_LABELS:
            if label not in keep:
                self._option_btns[label].configure(text="", bg=BG_DARK, fg=BG_DARK, cursor="")
        self._update_ll()

    def _use_audience(self):
        if self._locked or not self.gc.lifelines.audience_available:
            return
        audio.play_sfx("lifeline")
        result = self.gc.use_ask_audience()
        if result is None:
            return
        lines = "  |  ".join(f"{l}: {result.get(l, 0)}%" for l in OPTION_LABELS)
        self._info.configure(text=f"\U0001f465 Audience Poll\n{lines}")
        self._place_centre_below(self._info, height=80)
        self._aud_top.cheer(600)
        self._aud_bot.cheer(600)
        self._update_ll()

    def _use_phone(self):
        if self._locked or not self.gc.lifelines.phone_available:
            return
        audio.play_sfx("lifeline")
        res = self.gc.use_phone_friend()
        if res is None:
            return
        _, message, _ = res
        self._info.configure(text=f"\U0001f4de Your Friend Says:\n\"{message}\"")
        self._place_centre_below(self._info, height=80)
        self._update_ll()

    def _walk_away(self):
        if self._locked:
            return
        if messagebox.askyesno("Walk Away",
                               f"You'll leave with {self.gc.current_prize_display}.\nAre you sure?"):
            audio.play_sfx("walk_away")
            self._stop_timer()
            audio.stop_music(fade_ms=150)
            self.gc.walk_away()
            self._end_game()

    def _save_game(self):
        if self._locked:
            return
        self.gc.save_game()
        messagebox.showinfo("Saved", "Game saved successfully!")

    def _end_game(self):
        self._stop_timer()
        self.gc.record_high_score()
        self.app.show_game_over(self.gc)


# ═════════════════════════════════════════════════════════════════════
#  Game Over / Victory
# ═════════════════════════════════════════════════════════════════════
class GameOverScreen(_BackdropScreen):
    def __init__(self, app: App, ctrl: GameController) -> None:
        bg_img = IMG_VICTORY_BG if ctrl.victory else IMG_GAMEOVER_BG
        super().__init__(app, image_path=bg_img, drift=ctrl.victory)
        self.gc = ctrl

        if ctrl.victory:
            head = "\U0001f389  YOU'RE A MILLIONAIRE!  \U0001f389"
            col = ACCENT_GOLD
        else:
            head = "GAME OVER"
            col = WRONG_RED

        card = tk.Frame(self.backdrop, bg=BG_PANEL,
                         highlightbackground=col, highlightthickness=3)
        c = tk.Frame(card, bg=BG_PANEL)
        c.pack(padx=50, pady=30)

        tk.Label(c, text=head, font=FONT_HUGE, fg=col, bg=BG_PANEL).pack(pady=(0, 16))
        tk.Label(c, text=f"{ctrl.player_name} walks away with",
                 font=FONT_SUBTITLE, fg=TEXT_SECONDARY, bg=BG_PANEL).pack()
        self._prize_lbl = tk.Label(c, text=_fmt(ctrl.prize), font=FONT_MEGA,
                                    fg=ACCENT_GOLD, bg=BG_PANEL)
        self._prize_lbl.pack(pady=(4, 8))
        tk.Label(c, text=f"Reached question {ctrl.current_index} of 15",
                 font=FONT_BODY, fg=TEXT_SECONDARY, bg=BG_PANEL).pack(pady=(0, 24))

        _make_btn(c, "\u25b6  Play Again", self._again, ACCENT_BLUE,
                  hover_bg=ACCENT_GOLD, hover_fg=TEXT_DARK)
        _make_btn(c, "\U0001f3c6  High Scores",
                  lambda: app.show_high_scores(), BG_HIGHLIGHT)
        _make_btn(c, "\U0001f3e0  Main Menu",
                  lambda: app.show_main_menu(), BG_HIGHLIGHT)

        self._embed(card, relx=0.5, rely=0.5)

        # Audience cheering + confetti for victory
        if ctrl.victory:
            self.after(200, self._celebrate)
        else:
            self._pulse_prize(WRONG_GLOW, WRONG_RED, 1)

    def _celebrate(self):
        confetti_burst(self.backdrop, duration_ms=CONFETTI_DURATION, pieces=90)
        self._pulse_prize(ACCENT_GOLD_2, ACCENT_GOLD, 0)

    def _pulse_prize(self, c1: str, c2: str, count: int):
        def step(i):
            try:
                self._prize_lbl.configure(fg=c1 if i % 2 == 0 else c2)
            except tk.TclError:
                return
            if count and i >= count * 2:
                return
            self._prize_lbl.after(420, lambda: step(i + 1))
        step(0)

    def _again(self):
        self.app.show_topic_select(self.gc.player_name)


# ═════════════════════════════════════════════════════════════════════
#  High Scores
# ═════════════════════════════════════════════════════════════════════
class HighScoreScreen(_BackdropScreen):
    def __init__(self, app: App) -> None:
        super().__init__(app, image_path=IMG_MENU_BG, drift=False)

        card = tk.Frame(self.backdrop, bg=BG_PANEL,
                         highlightbackground=ACCENT_GOLD,
                         highlightthickness=2)
        inner = tk.Frame(card, bg=BG_PANEL)
        inner.pack(padx=40, pady=24)

        tk.Label(inner, text="\U0001f3c6  HIGH SCORES", font=FONT_TITLE,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack(pady=(0, 16))
        scores = fetch_high_scores(10)
        tbl = tk.Frame(inner, bg=BG_PANEL); tbl.pack()
        for col, (txt, w) in enumerate([("Rank", 6), ("Player", 20), ("Winnings", 14), ("Date", 20)]):
            tk.Label(tbl, text=txt, font=FONT_BODY_BOLD, fg=ACCENT_CYAN,
                     bg=BG_PANEL, width=w, anchor="center").grid(row=0, column=col, padx=4, pady=6)
        if not scores:
            tk.Label(tbl, text="No scores yet \u2014 be the first!", font=FONT_BODY,
                     fg=TEXT_SECONDARY, bg=BG_PANEL).grid(row=1, column=0, columnspan=4, pady=20)
        else:
            for i, s in enumerate(scores):
                bg = BG_CARD if i % 2 == 0 else BG_PANEL
                medal = ["\U0001f947", "\U0001f948", "\U0001f949"][i] if i < 3 else f" {i+1}"
                for col, val in enumerate([medal, s["player_name"],
                                           _fmt(s["winnings"]), s["date_played"][:16]]):
                    tk.Label(tbl, text=val, font=FONT_BODY, fg=TEXT_PRIMARY,
                             bg=bg, anchor="center").grid(row=i+1, column=col, padx=4, pady=3, sticky="nsew")
        _make_btn(inner, "\u2190 Back to Menu", lambda: app.show_main_menu(),
                  BG_HIGHLIGHT)

        self._embed(card, relx=0.5, rely=0.5)


# ═════════════════════════════════════════════════════════════════════
#  Settings
# ═════════════════════════════════════════════════════════════════════
class SettingsScreen(_BackdropScreen):
    def __init__(self, app: App) -> None:
        super().__init__(app, image_path=IMG_MENU_BG, drift=False)

        card = tk.Frame(self.backdrop, bg=BG_PANEL,
                         highlightbackground=ACCENT_GOLD,
                         highlightthickness=2)
        c = tk.Frame(card, bg=BG_PANEL)
        c.pack(padx=50, pady=30)
        tk.Label(c, text="\u2699  SETTINGS", font=FONT_TITLE,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack(pady=(0, 30))
        self.timer_var = tk.BooleanVar(value=app.timer_enabled)
        self._toggle(c, "Question Timer (30 s)", self.timer_var)
        self.sound_var = tk.BooleanVar(value=app.sound_enabled)
        self._toggle(c, "Sound Effects & Music", self.sound_var)
        _make_btn(c, "\u2714  Save & Return", self._save, ACCENT_BLUE,
                  hover_bg=ACCENT_GOLD, hover_fg=TEXT_DARK)

        self._embed(card, relx=0.5, rely=0.5)

    def _toggle(self, parent, text, var):
        row = tk.Frame(parent, bg=BG_CARD)
        row.pack(fill="x", pady=6, ipady=10, padx=20)
        tk.Label(row, text=text, font=FONT_BODY, fg=TEXT_PRIMARY,
                 bg=BG_CARD).pack(side="left", padx=20)
        tk.Checkbutton(row, variable=var, bg=BG_CARD, fg=ACCENT_GOLD,
                       selectcolor=BG_HIGHLIGHT, activebackground=BG_CARD,
                       font=FONT_HEADING).pack(side="right", padx=20)

    def _save(self):
        self.app.timer_enabled = self.timer_var.get()
        self.app.sound_enabled = self.sound_var.get()
        audio.set_enabled(self.app.sound_enabled)
        if self.app.sound_enabled:
            audio.play_music("menu_music", loop=True, volume=0.3)
        self.app.show_main_menu()


# ═════════════════════════════════════════════════════════════════════
#  Load Game
# ═════════════════════════════════════════════════════════════════════
class LoadGameScreen(_BackdropScreen):
    def __init__(self, app: App) -> None:
        super().__init__(app, image_path=IMG_MENU_BG, drift=False)

        card = tk.Frame(self.backdrop, bg=BG_PANEL,
                         highlightbackground=ACCENT_GOLD,
                         highlightthickness=2)
        c = tk.Frame(card, bg=BG_PANEL)
        c.pack(padx=40, pady=24)

        tk.Label(c, text="\U0001f4be  SAVED GAMES", font=FONT_TITLE,
                 fg=ACCENT_GOLD, bg=BG_PANEL).pack(pady=(0, 16))
        saves = SaveManager.load_all()
        if not saves:
            tk.Label(c, text="No saved games found.", font=FONT_BODY,
                     fg=TEXT_SECONDARY, bg=BG_PANEL).pack(pady=40)
        else:
            container = tk.Frame(c, bg=BG_PANEL); container.pack()
            for s in saves:
                self._card(container, s)
        _make_btn(c, "\u2190 Back to Menu", lambda: app.show_main_menu(),
                  BG_HIGHLIGHT)

        self._embed(card, relx=0.5, rely=0.5)

    def _card(self, parent, save):
        card = tk.Frame(parent, bg=BG_CARD); card.pack(fill="x", pady=6, ipady=10)
        info = (f"  {save['player_name']}   |   Q{save['current_question']+1}   |   "
                f"{_fmt(save['current_prize'])}   |   {save['date_saved'][:16]}")
        tk.Label(card, text=info, font=FONT_BODY, fg=TEXT_PRIMARY,
                 bg=BG_CARD, anchor="w").pack(side="left", padx=10)
        lb = tk.Label(card, text=" \u25b6 Load ", font=FONT_SMALL_BOLD,
                      fg=TEXT_PRIMARY, bg=ACCENT_BLUE, cursor="hand2")
        lb.pack(side="right", padx=6, ipady=4)
        lb.bind("<Button-1>", lambda e, s=save: self._load(s))
        db = tk.Label(card, text=" \u2715 ", font=FONT_SMALL_BOLD,
                      fg=TEXT_PRIMARY, bg=WRONG_RED, cursor="hand2")
        db.pack(side="right", ipady=4)
        db.bind("<Button-1>", lambda e, s=save: self._del(s))

    def _load(self, save):
        gc = GameController.from_saved(save)
        SaveManager.delete(save["id"])
        self.app.show_game(controller=gc)

    def _del(self, save):
        if messagebox.askyesno("Delete Save", "Delete this saved game?"):
            SaveManager.delete(save["id"])
            self.app.show_load_game()
