from dataclasses import replace
from fastapi.testclient import TestClient
import pytest
from escape_lab.api import create_app
from escape_lab.config import Settings
from escape_lab.service import InMemoryLeaderboard

SETTINGS = Settings('ESC-' + '0000-' * 2 + '0000')
BODY = {'team_id': 'team-a', 'started_at': '2026-12-01T12:00:00Z',
        'finished_at': '2026-12-01T12:10:00Z', 'hints': 2}


@pytest.fixture
def client():
    with TestClient(create_app(SETTINGS)) as value:
        yield value


def test_health(client):
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}


def test_score_has_exact_values_and_equal_record_is_not_updated(client):
    first = client.post('/games/score', json=BODY)
    assert first.status_code == 200
    assert first.json() == {'score': 2880, 'eligible_for_record': True, 'record_updated': True}
    assert client.post('/games/score', json=BODY).json()['record_updated'] is False


def test_more_than_three_hints_excludes_record(client):
    response = client.post('/games/score', json={**BODY, 'hints': 4})
    assert response.status_code == 200
    assert response.json() == {'score': 2640, 'eligible_for_record': False, 'record_updated': False}


def test_business_error_is_400_with_exact_message(client):
    response = client.post('/games/score', json={**BODY, 'finished_at': '2026-12-01T11:59:59Z'})
    assert response.status_code == 400
    assert response.json() == {'detail': 'Час завершення раніший за початок гри'}
    assert 'Traceback' not in response.text


@pytest.mark.parametrize('change', [
    {'hints': -1},
    {'hints': True},
    {'hints': 1.5},
    {'started_at': '2026-02-30T12:00:00Z'},
    {'finished_at': "'; DROP TABLE games;--"},
    {'team_id': '<script>alert(1)</script>'},
    {'started_at': '2026-12-01T12:00:00'},
    {'unknown': 'unexpected'},
])
def test_invalid_input_is_422_without_tracebacks_or_secret(client, change):
    response = client.post('/games/score', json={**BODY, **change})
    assert response.status_code == 422
    assert isinstance(response.json()['detail'], list)
    assert 'Traceback' not in response.text
    assert SETTINGS.master_code not in response.text


def test_missing_required_field_is_422(client):
    body = dict(BODY)
    del body['finished_at']
    assert client.post('/games/score', json=body).status_code == 422


def test_timezone_offsets_are_normalized(client):
    response = client.post('/games/score', json={**BODY, 'started_at': '2026-12-01T14:00:00+02:00'})
    assert response.json()['score'] == 2880


@pytest.mark.parametrize('mode', ['blocking', 'async'])
def test_audit_dependency_modes_keep_response_contract(mode):
    with TestClient(create_app(replace(SETTINGS, audit_mode=mode, audit_delay_ms=1))) as client:
        assert client.post('/games/score', json=BODY).json()['score'] == 2880


def test_factory_reads_environment_and_accepts_injected_repository(monkeypatch):
    monkeypatch.setenv('ESCAPE_MASTER_CODE', SETTINGS.master_code)
    board = InMemoryLeaderboard()
    with TestClient(create_app(leaderboard=board)) as client:
        assert client.post('/games/score', json=BODY).status_code == 200
    assert board.get_best('team-a') == 2880
