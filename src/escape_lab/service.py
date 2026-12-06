"""Injected clock and leaderboard; only a strictly better eligible score is stored."""
from dataclasses import dataclass
from datetime import datetime
import math
from threading import Lock
from typing import Protocol
from .scoring import calculate_score, eligible_for_record


class Clock(Protocol):
    def now(self) -> datetime: ...


class Leaderboard(Protocol):
    def get_best(self, team_id: str) -> int | None: ...
    def update_if_better(self, team_id: str, score: int) -> bool: ...


@dataclass(frozen=True)
class FixedClock:
    value: datetime

    def now(self):
        return self.value


class InMemoryLeaderboard:
    def __init__(self):
        self._scores = {}
        self._lock = Lock()

    def get_best(self, team_id):
        with self._lock:
            return self._scores.get(team_id)

    def update_if_better(self, team_id, score):
        with self._lock:
            old = self._scores.get(team_id)
            if old is not None and score <= old:
                return False
            self._scores[team_id] = score
            return True


@dataclass(frozen=True)
class ScoreResult:
    score: int
    eligible: bool
    record_updated: bool


class ScoreService:
    def __init__(self, clock: Clock, leaderboard: Leaderboard):
        self.clock = clock
        self.leaderboard = leaderboard

    def finish(self, team_id: str, started_at: datetime, hints: int) -> ScoreResult:
        ended_at = self.clock.now()
        if started_at.tzinfo is None or ended_at.tzinfo is None:
            raise ValueError("Час має містити часовий пояс")
        if ended_at < started_at:
            raise ValueError("Час завершення раніший за початок гри")
        elapsed = math.ceil((ended_at - started_at).total_seconds())
        score = calculate_score(elapsed, hints)
        eligible = eligible_for_record(hints)
        updated = False
        if eligible:
            previous = self.leaderboard.get_best(team_id)
            if previous is None or score > previous:
                updated = self.leaderboard.update_if_better(team_id, score)
        return ScoreResult(score, eligible, updated)
