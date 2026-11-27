from __future__ import annotations

import random
import logging
import time
from collections import Counter
from dataclasses import dataclass
from enum import Enum

from mobi.camera.camera_face_tracker import HandGesture
from mobi.display.expressions import Expression


class RpsChoice(str, Enum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"


@dataclass(frozen=True)
class RpsFrame:
    active: bool
    expression: Expression | None = None
    overlay_text: str | None = None
    audio_cue: str | None = None


class RpsGame:
    def __init__(self):
        self.logger = logging.getLogger("mobi.rps")
        self._state = "idle"
        self._state_started_at = time.monotonic()
        self._samples: list[tuple[float, HandGesture]] = []
        self._mobi_choice: RpsChoice | None = None
        self._result_text = ""
        self._expression: Expression | None = None
        self._pending_audio_cue: str | None = None

    def update(self, gesture: HandGesture, *, audio_busy: bool = False) -> RpsFrame:
        now = time.monotonic()

        if self._state == "idle":
            return RpsFrame(active=False)

        if self._state == "countdown":
            self._samples.append((now, gesture))
            elapsed = now - self._state_started_at
            if elapsed >= 3.0:
                self._finish_round(now)
                return self._result_frame()
            return RpsFrame(
                active=True,
                expression=Expression.SURPRISED,
                overlay_text=str(max(1, 3 - int(elapsed))),
                audio_cue=self._pop_audio_cue(),
            )

        if self._state == "result":
            if now - self._state_started_at >= 1.6 and not audio_busy:
                if self._result_text in ("DRAW", "AGAIN"):
                    self._start_countdown(now)
                    return self.update(gesture)
                self._reset()
                return RpsFrame(active=False)
            return self._result_frame()

        return RpsFrame(active=False)

    def start(self) -> None:
        self._start_countdown(time.monotonic())

    @property
    def active(self) -> bool:
        return self._state != "idle"

    def _start_countdown(self, now: float) -> None:
        self._state = "countdown"
        self._state_started_at = now
        self._samples = []
        self._mobi_choice = None
        self._result_text = ""
        self._expression = Expression.SURPRISED
        self._pending_audio_cue = "countdown"

    def _finish_round(self, now: float) -> None:
        user_choice = self._stable_user_choice(now)
        if user_choice is None:
            self._state = "result"
            self._state_started_at = now
            self._mobi_choice = None
            self._result_text = "AGAIN"
            self._expression = Expression.SURPRISED
            self._pending_audio_cue = "again"
            return

        self._mobi_choice = random.choice(list(RpsChoice))
        outcome = self._outcome_for_mobi(self._mobi_choice, user_choice)
        self.logger.info("RPS result: user=%s mobi=%s outcome=%s", user_choice.value, self._mobi_choice.value, outcome)
        self._state = "result"
        self._state_started_at = now

        if outcome == "win":
            self._result_text = "WIN"
            self._expression = Expression.HAPPY
            self._pending_audio_cue = "win"
        elif outcome == "lose":
            self._result_text = "LOSE"
            self._expression = Expression.SAD
            self._pending_audio_cue = "lose"
        else:
            self._result_text = "DRAW"
            self._expression = Expression.SURPRISED
            self._pending_audio_cue = "draw"

    def _stable_user_choice(self, now: float | None = None) -> RpsChoice | None:
        now = time.monotonic() if now is None else now
        recent = [(seen_at, gesture) for seen_at, gesture in self._samples if 0 <= now - seen_at <= 1.5]
        valid = [
            (seen_at, gesture)
            for seen_at, gesture in recent
            if gesture in (HandGesture.ROCK, HandGesture.PAPER, HandGesture.SCISSORS)
        ]
        if len(valid) < 4:
            self.logger.info("RPS AGAIN: too few recent detections valid=%d total=%d", len(valid), len(recent))
            return None
        if len(valid) / len(recent) < 0.5 or now - valid[-1][0] > 0.6:
            self.logger.info("RPS AGAIN: hand lost near reveal valid=%d total=%d", len(valid), len(recent))
            return None

        counts = Counter(gesture for _, gesture in valid)
        gesture, count = counts.most_common(1)[0]
        if count / len(valid) < 0.65:
            self.logger.info("RPS AGAIN: inconsistent gesture counts=%s", dict(counts))
            return None

        return {
            HandGesture.ROCK: RpsChoice.ROCK,
            HandGesture.PAPER: RpsChoice.PAPER,
            HandGesture.SCISSORS: RpsChoice.SCISSORS,
        }.get(gesture)

    def _outcome_for_mobi(self, mobi: RpsChoice, user: RpsChoice) -> str:
        if mobi == user:
            return "draw"
        wins = {
            RpsChoice.ROCK: RpsChoice.SCISSORS,
            RpsChoice.PAPER: RpsChoice.ROCK,
            RpsChoice.SCISSORS: RpsChoice.PAPER,
        }
        return "win" if wins[mobi] == user else "lose"

    def _result_frame(self) -> RpsFrame:
        overlay = self._result_text
        if self._mobi_choice is not None:
            overlay = f"{self._label(self._mobi_choice)} {self._result_text}"
        return RpsFrame(
            active=True,
            expression=self._expression,
            overlay_text=overlay,
            audio_cue=self._pop_audio_cue(),
        )

    def _label(self, choice: RpsChoice) -> str:
        return {
            RpsChoice.ROCK: "ROCK",
            RpsChoice.PAPER: "PAPER",
            RpsChoice.SCISSORS: "SCISSORS",
        }[choice]

    def _reset(self) -> None:
        self._state = "idle"
        self._state_started_at = time.monotonic()
        self._samples = []
        self._mobi_choice = None
        self._result_text = ""
        self._expression = None
        self._pending_audio_cue = None

    def _pop_audio_cue(self) -> str | None:
        cue = self._pending_audio_cue
        self._pending_audio_cue = None
        return cue
