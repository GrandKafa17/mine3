"""
game_controller.py — Central game-state machine.
"""

from __future__ import annotations

from question_manager import QuestionManager
from lifeline_manager import LifelineManager
from save_manager import SaveManager
from database import save_high_score
from styles import PRIZE_LADDER, CHECKPOINTS


class GameController:

    def __init__(self, player_name: str = "Player",
                 timer_enabled: bool = True,
                 categories: list[str] | None = None) -> None:
        self.player_name = player_name
        self.timer_enabled = timer_enabled
        self.categories = categories
        self.current_index: int = 0
        self.prize: int = 0
        self.game_over: bool = False
        self.victory: bool = False
        self.questions = QuestionManager(categories=categories)
        self.lifelines = LifelineManager()
        self._visible_options: list[str] = ["A", "B", "C", "D"]

    def current_question(self) -> dict | None:
        return self.questions.get_question(self.current_index)

    @property
    def current_prize_display(self) -> str:
        return f"${self.prize:,}"

    @property
    def potential_prize(self) -> int:
        if self.current_index < len(PRIZE_LADDER):
            return PRIZE_LADDER[self.current_index]
        return PRIZE_LADDER[-1]

    @property
    def potential_prize_display(self) -> str:
        return f"${self.potential_prize:,}"

    @property
    def guaranteed_prize(self) -> int:
        for cp in sorted(CHECKPOINTS, reverse=True):
            if self.current_index > cp:
                return PRIZE_LADDER[cp]
        return 0

    @property
    def visible_options(self) -> list[str]:
        return list(self._visible_options)

    def submit_answer(self, answer: str) -> bool:
        q = self.current_question()
        if q is None:
            self.game_over = True
            return False
        correct = q["correct_answer"]
        if answer == correct:
            self.prize = PRIZE_LADDER[self.current_index]
            self.current_index += 1
            self._visible_options = ["A", "B", "C", "D"]
            if self.current_index >= 15:
                self.victory = True
                self.game_over = True
            return True
        else:
            self.prize = self.guaranteed_prize
            self.game_over = True
            return False

    def use_fifty_fifty(self) -> list[str] | None:
        q = self.current_question()
        if q is None or not self.lifelines.fifty_available:
            return None
        keep = self.lifelines.use_fifty_fifty(q["correct_answer"], self._visible_options)
        self._visible_options = keep
        return keep

    def use_ask_audience(self) -> dict[str, int] | None:
        q = self.current_question()
        if q is None or not self.lifelines.audience_available:
            return None
        return self.lifelines.use_ask_audience(
            q["correct_answer"], self.current_index, self._visible_options)

    def use_phone_friend(self) -> tuple[str, str, int] | None:
        q = self.current_question()
        if q is None or not self.lifelines.phone_available:
            return None
        return self.lifelines.use_phone_friend(
            q["correct_answer"], self.current_index, self._visible_options)

    def walk_away(self) -> int:
        self.game_over = True
        return self.prize

    def save_game(self) -> None:
        SaveManager.save(
            player_name=self.player_name,
            current_question=self.current_index,
            current_prize=self.prize,
            lifeline_state=self.lifelines.get_state(),
            asked_ids=self.questions.asked_ids,
            timer_enabled=self.timer_enabled,
            categories=self.categories,
        )

    def record_high_score(self) -> None:
        save_high_score(self.player_name, self.prize)

    @classmethod
    def from_saved(cls, save: dict) -> "GameController":
        cats_str = save.get("selected_categories", "")
        cats = [c for c in cats_str.split("|") if c] if cats_str else None
        gc = cls(player_name=save["player_name"],
                 timer_enabled=bool(save.get("timer_enabled", True)),
                 categories=cats)
        gc.current_index = save["current_question"]
        gc.prize = save["current_prize"]
        asked = [int(x) for x in save["asked_ids"].split(",") if x]
        gc.questions = QuestionManager(categories=cats, exclude_ids=[])
        gc.questions._asked_ids = asked
        gc.questions.rebuild_from_index(gc.current_index)
        gc.lifelines.restore_state(
            bool(save["used_fifty"]),
            bool(save["used_audience"]),
            bool(save["used_phone"]))
        return gc
