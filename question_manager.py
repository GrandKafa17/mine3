"""
question_manager.py — Selects, shuffles, and serves questions.

Answer positions are randomised every time a question is served so
that the correct answer is never predictably in the same slot.
"""

from __future__ import annotations

import random
from database import fetch_questions_by_difficulty
from styles import difficulty_for_index


LABELS = ("A", "B", "C", "D")
OPTION_KEYS = ("option_a", "option_b", "option_c", "option_d")


class QuestionManager:
    """Builds a 15-question set, shuffles answer positions per question."""

    def __init__(self, categories: list[str] | None = None,
                 exclude_ids: list[int] | None = None) -> None:
        self._asked_ids: list[int] = list(exclude_ids or [])
        self._categories = categories
        self._questions: list[dict] = []
        self._build_question_set()

    def get_question(self, index: int) -> dict | None:
        if 0 <= index < len(self._questions):
            q = self._questions[index]
            if q.get("id") and q["id"] not in self._asked_ids:
                self._asked_ids.append(q["id"])
            return q
        return None

    @property
    def asked_ids(self) -> list[int]:
        return list(self._asked_ids)

    @property
    def total(self) -> int:
        return len(self._questions)

    def _build_question_set(self) -> None:
        easy   = fetch_questions_by_difficulty("easy",   self._categories, self._asked_ids, limit=5)
        medium = fetch_questions_by_difficulty("medium", self._categories, self._asked_ids, limit=5)
        hard   = fetch_questions_by_difficulty("hard",   self._categories, self._asked_ids, limit=5)
        raw = easy + medium + hard
        self._questions = [self._shuffle_answers(q) for q in raw]

    def rebuild_from_index(self, start_index: int) -> None:
        needed: dict[str, int] = {"easy": 0, "medium": 0, "hard": 0}
        for i in range(start_index, 15):
            needed[difficulty_for_index(i)] += 1
        easy   = fetch_questions_by_difficulty("easy",   self._categories, self._asked_ids, limit=needed["easy"])
        medium = fetch_questions_by_difficulty("medium", self._categories, self._asked_ids, limit=needed["medium"])
        hard   = fetch_questions_by_difficulty("hard",   self._categories, self._asked_ids, limit=needed["hard"])
        pad = [{}] * start_index
        shuffled = [self._shuffle_answers(q) for q in (easy + medium + hard)]
        self._questions = pad + shuffled

    @staticmethod
    def _shuffle_answers(q: dict) -> dict:
        """Randomise which slot (A-D) each option occupies."""
        options = [(k, q[k]) for k in OPTION_KEYS]
        correct_key = f"option_{q['correct_answer'].lower()}"
        correct_text = q[correct_key]

        texts = [q[k] for k in OPTION_KEYS]
        random.shuffle(texts)

        new_correct = "A"
        out = dict(q)
        for i, label in enumerate(LABELS):
            out[OPTION_KEYS[i]] = texts[i]
            if texts[i] == correct_text:
                new_correct = label
        out["correct_answer"] = new_correct
        return out
