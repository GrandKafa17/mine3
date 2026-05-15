# Who Wants to Be a Millionaire? 💰

A portfolio-quality quiz game — Python + Tkinter + SQLite.

## Quick Start

```bash
cd millionaire
python main.py
```

**Requirements:** Python 3.10+, Tkinter (bundled on Windows/macOS; `sudo apt install python3-tk` on Linux). No pip installs needed.

## Project Structure

```
millionaire/
├── main.py                # Entry point
├── database.py            # SQLite schema, queries, seeding
├── questions_data.py      # 510 questions across 10 categories
├── question_manager.py    # Selection, shuffling, category filtering
├── lifeline_manager.py    # 50:50, Audience, Phone logic
├── game_controller.py     # Core state machine
├── save_manager.py        # Save / load persistence
├── ui_manager.py          # All screens + visual effects
├── styles.py              # Centralised theme tokens
└── millionaire.db         # Auto-created on first run
```

## Features

| Feature | Details |
|---|---|
| **510 questions** | 10 categories × 51 questions (17 per difficulty tier) |
| **10 categories** | Science, History, Geography, Entertainment, Sports, Literature, Technology, Art & Culture, Mathematics, Food & Drink |
| **Topic selector** | Choose which categories to include before each game |
| **Answer shuffling** | Option positions (A–D) randomised every new game |
| **15-question ladder** | $100 → $1,000,000 with checkpoints at Q5 and Q10 |
| **Progressive difficulty** | Easy (Q1–5) → Medium (Q6–10) → Hard (Q11–15) |
| **3 lifelines** | 50:50, Ask the Audience, Phone a Friend (accuracy scales with difficulty) |
| **Analogue clock** | Large clock face with sweeping hand + colour-coded arc |
| **Audience visuals** | Animated silhouette crowds on top and bottom strips |
| **Fanfare effect** | Gold particle burst on every correct answer |
| **Money bucket** | Animated $ signs drop into a bucket on correct answers |
| **Save / Load** | Full game state persisted to SQLite |
| **High scores** | Persistent leaderboard with medals |
| **Settings** | Toggle timer and sound |
| **Dark theme** | Navy/gold colour scheme throughout |

## Adding Questions

```sql
INSERT INTO questions
  (question, option_a, option_b, option_c, option_d,
   correct_answer, difficulty, category)
VALUES
  ('Your question?', 'A', 'B', 'C', 'D', 'B', 'medium', 'Science');
```

Or add entries to `QUESTIONS` list in `questions_data.py` and delete `millionaire.db` to re-seed.
