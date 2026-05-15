"""
audio_manager.py — Singleton wrapping pygame.mixer.

Plays background music and one-shot sound effects. Degrades gracefully:
  • If pygame isn't installed → all calls are no-ops, warns once at import.
  • If a sound file is missing → that specific call is a no-op, logged once.
  • Respects an external enabled flag (App.sound_enabled).

Public API (all safe to call at any time):
    audio.set_enabled(bool)
    audio.play_music(name, loop=True, fade_ms=400)
    audio.stop_music(fade_ms=400)
    audio.play_sfx(name)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# ── pygame import with graceful fallback ─────────────────────────────
try:
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame
    _PYGAME_OK = True
except ImportError:
    _PYGAME_OK = False
    print("[audio] pygame not installed — running silently. "
          "Run: pip install pygame", file=sys.stderr)

_ASSET_DIR = Path(__file__).parent / "assets" / "sounds"


class _AudioManager:
    def __init__(self) -> None:
        self._enabled: bool = True
        self._ready: bool = False
        self._sfx_cache: dict[str, "pygame.mixer.Sound"] = {}
        self._missing_warned: set[str] = set()
        self._current_music: str | None = None
        self._init_mixer()

    # ── lifecycle ────────────────────────────────────────────────────
    def _init_mixer(self) -> None:
        if not _PYGAME_OK:
            return
        try:
            pygame.mixer.pre_init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.init()
            pygame.mixer.set_num_channels(16)
            self._ready = True
        except Exception as exc:
            print(f"[audio] mixer init failed: {exc}", file=sys.stderr)
            self._ready = False

    def set_enabled(self, value: bool) -> None:
        self._enabled = bool(value)
        if not self._enabled:
            self.stop_music(fade_ms=200)

    @property
    def enabled(self) -> bool:
        return self._enabled and self._ready

    # ── music (streamed, one channel) ────────────────────────────────
    def play_music(self, name: str, loop: bool = True, fade_ms: int = 400,
                   volume: float = 0.5) -> None:
        if not self.enabled:
            return
        if self._current_music == name and pygame.mixer.music.get_busy():
            return
        path = self._resolve(name)
        if path is None:
            # Caller asked to switch tracks but the target is missing —
            # honour the transition by stopping whatever is currently playing.
            self.stop_music(fade_ms=fade_ms)
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(loops=-1 if loop else 0, fade_ms=fade_ms)
            self._current_music = name
        except Exception as exc:
            self._warn_once(name, f"music play failed: {exc}")

    def stop_music(self, fade_ms: int = 400) -> None:
        if not _PYGAME_OK or not self._ready:
            return
        try:
            if fade_ms > 0:
                pygame.mixer.music.fadeout(fade_ms)
            else:
                pygame.mixer.music.stop()
        except Exception:
            pass
        self._current_music = None

    # ── one-shot SFX ─────────────────────────────────────────────────
    def play_sfx(self, name: str, volume: float = 0.8) -> None:
        if not self.enabled:
            return
        snd = self._load_sfx(name)
        if snd is None:
            return
        try:
            snd.set_volume(volume)
            snd.play()
        except Exception as exc:
            self._warn_once(name, f"sfx play failed: {exc}")

    def _load_sfx(self, name: str):
        if name in self._sfx_cache:
            return self._sfx_cache[name]
        path = self._resolve(name)
        if path is None:
            return None
        try:
            snd = pygame.mixer.Sound(str(path))
            self._sfx_cache[name] = snd
            return snd
        except Exception as exc:
            self._warn_once(name, f"sfx load failed: {exc}")
            return None

    # ── helpers ──────────────────────────────────────────────────────
    def _resolve(self, name: str) -> Path | None:
        """Find the asset file. Accepts bare names; tries .ogg, .wav, .mp3."""
        candidates = [_ASSET_DIR / name]
        if "." not in name:
            for ext in (".ogg", ".wav", ".mp3"):
                candidates.append(_ASSET_DIR / f"{name}{ext}")
        for p in candidates:
            if p.exists():
                return p
        self._warn_once(name, f"not found in {_ASSET_DIR}")
        return None

    def _warn_once(self, key: str, msg: str) -> None:
        if key in self._missing_warned:
            return
        self._missing_warned.add(key)
        print(f"[audio] {key}: {msg}", file=sys.stderr)


# Module-level singleton
audio = _AudioManager()
