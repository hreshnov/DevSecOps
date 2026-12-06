from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import pytest
from escape_lab.service import InMemoryLeaderboard, FixedClock, ScoreService


@pytest.mark.parametrize('elapsed,hints,previous,score,eligible,write', [
    (600, 0, None, 3000, True, True),
    (600, 1, 2999, 3000, True, True),
    (600, 2, 2880, 2880, True, False),
    (600, 3, 2900, 2760, True, False),
    (600, 4, None, 2640, False, False),
    (3599, 1, None, 1, True, True),
    (3600, 0, 0, 0, True, False),
    (3601, 0, None, 0, True, True),
    (3500, 2, None, 0, True, True),
])
def test_decision_table(service_factory, elapsed, hints, previous, score, eligible, write):
    service, board, start = service_factory(elapsed, previous)
    result = service.finish('team-a', start, hints)
    assert (result.score, result.eligible, result.record_updated) == (score, eligible, write)
    if eligible:
        board.get_best.assert_called_once_with('team-a')
    else:
        board.get_best.assert_not_called()
    if write:
        board.update_if_better.assert_called_once_with('team-a', score)
    else:
        board.update_if_better.assert_not_called()


def test_fractional_elapsed_rounds_up(service_factory):
    service, _, start = service_factory(0.1)
    assert service.finish('team-a', start, 0).score == 3599


def test_equal_start_and_finish_is_valid(service_factory):
    service, board, start = service_factory(elapsed=0)
    result = service.finish('team-a', start, 0)
    assert (result.score, result.eligible, result.record_updated) == (3600, True, True)
    board.update_if_better.assert_called_once_with('team-a', 3600)


def test_invalid_time_order_does_not_touch_leaderboard(service_factory):
    service, board, start = service_factory(-1)
    with pytest.raises(ValueError, match='^Час завершення раніший за початок гри$'):
        service.finish('team-a', start, 0)
    board.get_best.assert_not_called()
    board.update_if_better.assert_not_called()


@pytest.mark.parametrize('naive_start', [True, False])
def test_timezone_is_required(service_factory, naive_start):
    service, _, start = service_factory()
    if naive_start:
        start = start.replace(tzinfo=None)
    else:
        service.clock = FixedClock(datetime(2026, 12, 1, 12, 10))
    with pytest.raises(ValueError, match='^Час має містити часовий пояс$'):
        service.finish('team-a', start, 0)


def test_atomic_repository_rejects_a_stale_write(service_factory):
    service, board, start = service_factory(previous=1)
    board.update_if_better.return_value = False
    result = service.finish('team-a', start, 0)
    assert result.record_updated is False


def test_real_repository_preserves_only_strictly_better_values():
    board = InMemoryLeaderboard()
    assert board.get_best('a') is None
    assert board.update_if_better('a', 100) is True
    assert board.update_if_better('a', 100) is False
    assert board.update_if_better('a', 99) is False
    assert board.update_if_better('a', 101) is True
    assert board.get_best('a') == 101


def test_concurrent_repository_writes_keep_the_maximum():
    board = InMemoryLeaderboard()
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda score: board.update_if_better('a', score), range(100)))
    assert board.get_best('a') == 99
