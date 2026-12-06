import re
import pytest
from escape_lab.scoring import calculate_score, eligible_for_record


@pytest.mark.parametrize('elapsed,hints,expected', [
    (0, 0, 3600),       # beginning
    (1, 0, 3599),       # one elapsed second
    (600, 0, 3000),     # no hints
    (600, 1, 3000),     # first hint free
    (600, 2, 2880),     # first paid hint
    (600, 3, 2760),     # last eligible hint count
    (600, 4, 2640),     # score exists even if record is ineligible
    (3599, 1, 1),      # immediately before deadline
    (3600, 0, 0),      # exact deadline
    (3601, 0, 0),      # after deadline, clamp
    (3500, 2, 0),      # penalty exceeds remaining time
    (3360, 3, 0),      # penalty equals remaining time
    (3359, 3, 1),      # one second above zero
])
def test_score_boundaries(elapsed, hints, expected):
    assert calculate_score(elapsed, hints) == expected


@pytest.mark.parametrize('hints,expected', [(0, True), (1, True), (3, True), (4, False)])
def test_record_eligibility_boundary(hints, expected):
    assert eligible_for_record(hints) is expected


@pytest.mark.parametrize('value', [-1, True, False, 0.5, '1', None])
def test_invalid_elapsed_is_rejected(value):
    message = "elapsed_seconds не може бути від'ємним" if type(value) is int else 'elapsed_seconds має бути цілим числом'
    with pytest.raises(ValueError, match='^' + re.escape(message) + '$'):
        calculate_score(value, 0)


@pytest.mark.parametrize('value', [-1, True, False, 0.5, '1', None])
def test_invalid_hints_is_rejected(value):
    message = "hints не може бути від'ємним" if type(value) is int else 'hints має бути цілим числом'
    with pytest.raises(ValueError, match='^' + re.escape(message) + '$'):
        calculate_score(600, value)


@pytest.mark.parametrize('value', [-1, True, 0.5, '1', None])
def test_eligibility_rejects_invalid_hints(value):
    message = "hints не може бути від'ємним" if type(value) is int else 'hints має бути цілим числом'
    with pytest.raises(ValueError, match='^' + re.escape(message) + '$'):
        eligible_for_record(value)
