"""
styles.py — Centralised theme tokens (signature Millionaire palette).
"""

from pathlib import Path

# ── Asset paths ──────────────────────────────────────────────────────
ASSET_DIR    = Path(__file__).parent / "assets"
IMAGE_DIR    = ASSET_DIR / "images"
SOUND_DIR    = ASSET_DIR / "sounds"

IMG_MENU_BG     = IMAGE_DIR / "menu_bg.png"
IMG_GAME_BG     = IMAGE_DIR / "game_bg.png"
IMG_GAMEOVER_BG = IMAGE_DIR / "gameover_bg.png"
IMG_VICTORY_BG  = IMAGE_DIR / "victory_bg.png"
IMG_LOGO        = IMAGE_DIR / "logo.png"

# ── Colour palette ───────────────────────────────────────────────────
# Signature show look: deep royal-blue → near-black, gold accents,
# spotlight-style lighter blue for focus elements.
BG_DARK       = "#03061C"   # near-black with blue tint (stage edges)
BG_PANEL      = "#0A1240"   # royal blue (panels)
BG_CARD       = "#142868"   # mid royal blue (question/option fills)
BG_HIGHLIGHT  = "#1E3C90"   # spotlight blue (hover)
BG_INPUT      = "#0E1A4F"

# Gold family (signature accent)
ACCENT_GOLD   = "#FFD700"
ACCENT_GOLD_2 = "#FFB300"   # deeper gold for shading
ACCENT_BLUE   = "#2E62D9"
ACCENT_CYAN   = "#00D4FF"
ACCENT_ORANGE = "#FF8C00"

TEXT_PRIMARY   = "#F5F5FF"
TEXT_SECONDARY = "#9DB0E0"
TEXT_DARK      = "#03061C"

CORRECT_GREEN  = "#00C853"
CORRECT_GLOW   = "#5BFFA0"
WRONG_RED      = "#FF1744"
WRONG_GLOW     = "#FF6B7E"
LOCKIN_ORANGE  = "#FFA500"   # signature lock-in colour
DISABLED_GREY  = "#3A3A5C"

CHECKPOINT_BG  = "#2E1A5C"
CURRENT_BG     = "#FFA500"   # current row glows orange (signature)
CURRENT_FG     = "#03061C"

TIMER_WARN     = "#FF6D00"
TIMER_DANGER   = "#FF1744"
TIMER_SAFE     = "#00E676"

# Audience colours
AUDIENCE_COLOR  = "#1A2255"
AUDIENCE_GLOW   = "#3A4E8A"
AUDIENCE_CHEER  = "#FFD700"

# Fanfare / effects
PARTICLE_COLORS = ["#FFD700", "#FFB300", "#FF8C00", "#FFFFFF",
                   "#00D4FF", "#FFE680", "#FFAA33"]
CONFETTI_COLORS = ["#FFD700", "#FF1744", "#00C853", "#00D4FF",
                   "#FFFFFF", "#E040FB", "#FFAB00", "#76FF03"]
MONEY_GREEN     = "#00E676"
BUCKET_COLOR    = "#8B6914"
BUCKET_ACCENT   = "#DAA520"

# Spotlight (radial gradient simulation)
SPOTLIGHT_INNER = "#1E3C90"
SPOTLIGHT_MID   = "#0A1240"
SPOTLIGHT_OUTER = "#03061C"

# ── Fonts ────────────────────────────────────────────────────────────
FONT_TITLE     = ("Segoe UI", 28, "bold")
FONT_SUBTITLE  = ("Segoe UI", 18, "bold")
FONT_HEADING   = ("Segoe UI", 16, "bold")
FONT_BODY      = ("Segoe UI", 14)
FONT_BODY_BOLD = ("Segoe UI", 14, "bold")
FONT_SMALL     = ("Segoe UI", 12)
FONT_SMALL_BOLD= ("Segoe UI", 12, "bold")
FONT_OPTION    = ("Segoe UI", 15)
FONT_OPTION_B  = ("Segoe UI", 15, "bold")
FONT_PRIZE     = ("Consolas", 12)
FONT_PRIZE_B   = ("Consolas", 12, "bold")
FONT_TIMER     = ("Consolas", 22, "bold")
FONT_BUTTON    = ("Segoe UI", 14, "bold")
FONT_HUGE      = ("Segoe UI", 36, "bold")
FONT_MEGA      = ("Segoe UI", 48, "bold")
FONT_LOGO      = ("Segoe UI", 54, "bold")

# ── Layout ───────────────────────────────────────────────────────────
PAD_X          = 16
PAD_Y          = 8
WINDOW_MIN_W   = 1200
WINDOW_MIN_H   = 800
AUDIENCE_H     = 48
CLOCK_SIZE     = 150

# ── Timing (ms) ─────────────────────────────────────────────────────
DELAY_LOCK     = 400
DELAY_REVEAL   = 1800
DELAY_NEXT     = 1400
QUESTION_TIME  = 30
FANFARE_DURATION = 1400
MONEY_ANIM_DUR = 1100
CONFETTI_DURATION = 4000
LOCKIN_PULSES  = 3
LOCKIN_PERIOD  = 220        # ms per pulse half-cycle
SHAKE_DURATION = 500        # ms
SHAKE_AMPLITUDE = 8         # px

# ── Prize ladder ─────────────────────────────────────────────────────
PRIZE_LADDER: list[int] = [
    100, 200, 300, 500, 1_000,
    2_000, 4_000, 8_000, 16_000, 32_000,
    64_000, 125_000, 250_000, 500_000, 1_000_000,
]
CHECKPOINTS: set[int] = {4, 9}

def difficulty_for_index(index: int) -> str:
    if index < 5:
        return "easy"
    if index < 10:
        return "medium"
    return "hard"
