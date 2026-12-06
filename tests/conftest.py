from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
import pytest
from escape_lab.service import FixedClock, ScoreService, Leaderboard

START = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def service_factory():
    def make(elapsed=600, previous=None):
        board = Mock(spec=Leaderboard)
        board.get_best.return_value = previous
        board.update_if_better.return_value = True
        clock = FixedClock(START + timedelta(seconds=elapsed))
        return ScoreService(clock, board), board, START
    return make
