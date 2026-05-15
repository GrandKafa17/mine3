"""
database.py — SQLite database layer for Who Wants to Be a Millionaire.

Handles schema creation, question seeding (510 questions from
questions_data.py), save-game persistence, and high-score storage.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "millionaire.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialise_database() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS questions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            question        TEXT    NOT NULL,
            option_a        TEXT    NOT NULL,
            option_b        TEXT    NOT NULL,
            option_c        TEXT    NOT NULL,
            option_d        TEXT    NOT NULL,
            correct_answer  TEXT    NOT NULL CHECK(correct_answer IN ('A','B','C','D')),
            difficulty      TEXT    NOT NULL CHECK(difficulty IN ('easy','medium','hard')),
            category        TEXT    NOT NULL DEFAULT 'General'
        );
        CREATE TABLE IF NOT EXISTS high_scores (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT    NOT NULL,
            winnings    INTEGER NOT NULL,
            date_played TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
        );
        CREATE TABLE IF NOT EXISTS saved_games (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name         TEXT    NOT NULL,
            current_question    INTEGER NOT NULL,
            current_prize       INTEGER NOT NULL,
            used_fifty          INTEGER NOT NULL DEFAULT 0,
            used_audience       INTEGER NOT NULL DEFAULT 0,
            used_phone          INTEGER NOT NULL DEFAULT 0,
            asked_ids           TEXT    NOT NULL DEFAULT '',
            timer_enabled       INTEGER NOT NULL DEFAULT 1,
            selected_categories TEXT    NOT NULL DEFAULT '',
            date_saved          TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
        );
    """)
    conn.commit()
    if cur.execute("SELECT COUNT(*) FROM questions").fetchone()[0] == 0:
        _seed_questions(cur)
        conn.commit()
    conn.close()


def fetch_questions_by_difficulty(difficulty: str,
                                  categories: list[str] | None = None,
                                  exclude_ids: list[int] | None = None,
                                  limit: int = 5) -> list[dict]:
    conn = get_connection()
    exclude_ids = exclude_ids or []
    ex_ph = ",".join("?" * len(exclude_ids)) if exclude_ids else ""
    cat_clause = ""
    cat_params: list = []
    if categories:
        cat_ph = ",".join("?" * len(categories))
        cat_clause = f"AND category IN ({cat_ph})"
        cat_params = list(categories)
    query = f"""
        SELECT * FROM questions
        WHERE difficulty = ?
        {f"AND id NOT IN ({ex_ph})" if exclude_ids else ""}
        {cat_clause}
        ORDER BY RANDOM()
        LIMIT ?
    """
    params: list = [difficulty] + exclude_ids + cat_params + [limit]
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def fetch_all_categories() -> list[str]:
    conn = get_connection()
    rows = conn.execute("SELECT DISTINCT category FROM questions ORDER BY category").fetchall()
    conn.close()
    return [r["category"] for r in rows]


def save_high_score(player_name: str, winnings: int) -> None:
    conn = get_connection()
    conn.execute("INSERT INTO high_scores (player_name, winnings) VALUES (?, ?)",
                 (player_name, winnings))
    conn.commit()
    conn.close()


def fetch_high_scores(limit: int = 10) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT player_name, winnings, date_played FROM high_scores ORDER BY winnings DESC LIMIT ?",
        (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def persist_game(state: dict) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM saved_games WHERE player_name = ?", (state["player_name"],))
    conn.execute("""
        INSERT INTO saved_games
            (player_name, current_question, current_prize,
             used_fifty, used_audience, used_phone, asked_ids,
             timer_enabled, selected_categories)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        state["player_name"], state["current_question"], state["current_prize"],
        int(state["used_fifty"]), int(state["used_audience"]), int(state["used_phone"]),
        state["asked_ids"], int(state.get("timer_enabled", True)),
        state.get("selected_categories", ""),
    ))
    conn.commit()
    conn.close()


def load_saved_games() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM saved_games ORDER BY date_saved DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_saved_game(game_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM saved_games WHERE id = ?", (game_id,))
    conn.commit()
    conn.close()


def _seed_questions(cur: sqlite3.Cursor) -> None:
    from questions_data import QUESTIONS
    cur.executemany(
        """INSERT INTO questions
           (question, option_a, option_b, option_c, option_d,
            correct_answer, difficulty, category)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        QUESTIONS,
    )
