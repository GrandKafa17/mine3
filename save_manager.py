"""
save_manager.py — Save / load game state via SQLite.
"""

from __future__ import annotations
from database import persist_game, load_saved_games, delete_saved_game


class SaveManager:

    @staticmethod
    def save(player_name: str, current_question: int, current_prize: int,
             lifeline_state: dict, asked_ids: list[int],
             timer_enabled: bool = True,
             categories: list[str] | None = None) -> None:
        state = {
            "player_name": player_name,
            "current_question": current_question,
            "current_prize": current_prize,
            "used_fifty": lifeline_state.get("used_fifty", False),
            "used_audience": lifeline_state.get("used_audience", False),
            "used_phone": lifeline_state.get("used_phone", False),
            "asked_ids": ",".join(str(i) for i in asked_ids),
            "timer_enabled": timer_enabled,
            "selected_categories": "|".join(categories) if categories else "",
        }
        persist_game(state)

    @staticmethod
    def load_all() -> list[dict]:
        return load_saved_games()

    @staticmethod
    def delete(game_id: int) -> None:
        delete_saved_game(game_id)
