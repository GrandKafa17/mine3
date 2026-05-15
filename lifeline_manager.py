"""
lifeline_manager.py — 50:50, Ask the Audience, Phone a Friend.
"""

from __future__ import annotations
import random
from styles import difficulty_for_index

LABELS = ("A", "B", "C", "D")


class LifelineManager:

    def __init__(self) -> None:
        self.used_fifty: bool = False
        self.used_audience: bool = False
        self.used_phone: bool = False

    @property
    def fifty_available(self) -> bool:
        return not self.used_fifty

    @property
    def audience_available(self) -> bool:
        return not self.used_audience

    @property
    def phone_available(self) -> bool:
        return not self.used_phone

    def use_fifty_fifty(self, correct: str, options: list[str]) -> list[str]:
        if self.used_fifty:
            return list(LABELS)
        self.used_fifty = True
        wrong = [l for l in options if l != correct]
        random.shuffle(wrong)
        keep = [correct, wrong[0]]
        random.shuffle(keep)
        return keep

    def use_ask_audience(self, correct: str, question_index: int,
                         visible_options: list[str] | None = None) -> dict[str, int]:
        if self.used_audience:
            return {}
        self.used_audience = True
        diff = difficulty_for_index(question_index)
        correct_weight = {"easy": 0.72, "medium": 0.55, "hard": 0.38}[diff]
        active = visible_options or list(LABELS)
        correct_pct = int(correct_weight * 100)
        remaining = 100 - correct_pct
        wrong_labels = [l for l in active if l != correct]
        splits = self._random_split(remaining, len(wrong_labels))
        result: dict[str, int] = {correct: correct_pct}
        for label, pct in zip(wrong_labels, splits):
            result[label] = pct
        for l in LABELS:
            if l not in result:
                result[l] = 0
        return result

    def use_phone_friend(self, correct: str, question_index: int,
                         visible_options: list[str] | None = None) -> tuple[str, str, int]:
        if self.used_phone:
            return ("", "", 0)
        self.used_phone = True
        diff = difficulty_for_index(question_index)
        accuracy = {"easy": 0.90, "medium": 0.70, "hard": 0.50}[diff]
        confidence = int(accuracy * 100) + random.randint(-10, 10)
        confidence = max(30, min(confidence, 99))
        active = visible_options or list(LABELS)
        if random.random() < accuracy:
            suggestion = correct
        else:
            wrong = [l for l in active if l != correct]
            suggestion = random.choice(wrong) if wrong else correct
        phrases = [
            f"I'm fairly sure it's {suggestion}.",
            f"I'd go with {suggestion} — about {confidence}% sure.",
            f"Hmm, tricky… but I think {suggestion}.",
            f"My gut says {suggestion}, {confidence}% confident.",
        ]
        return suggestion, random.choice(phrases), confidence

    def get_state(self) -> dict:
        return {"used_fifty": self.used_fifty,
                "used_audience": self.used_audience,
                "used_phone": self.used_phone}

    def restore_state(self, uf: bool, ua: bool, up: bool) -> None:
        self.used_fifty = uf
        self.used_audience = ua
        self.used_phone = up

    @staticmethod
    def _random_split(total: int, parts: int) -> list[int]:
        if parts <= 0:
            return []
        if parts == 1:
            return [total]
        dividers = sorted(random.sample(range(1, max(total, 2)), min(parts - 1, max(total - 1, 1))))
        result = [dividers[0]]
        for i in range(1, len(dividers)):
            result.append(dividers[i] - dividers[i - 1])
        result.append(total - dividers[-1])
        while len(result) < parts:
            result.append(0)
        return result[:parts]
