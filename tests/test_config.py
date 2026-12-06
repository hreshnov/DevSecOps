import pytest
from escape_lab.config import Settings

TEST_MASTER = 'ESC-0000-0000-0000'  # gitleaks:allow -- exact nonfunctional fixture


def test_reads_environment_and_redacts_repr(monkeypatch):
    monkeypatch.setenv('ESCAPE_MASTER_CODE', TEST_MASTER)
    monkeypatch.setenv('DATABASE_URL', 'sqlite:///test.db')
    monkeypatch.setenv('APP_ENV', 'test')
    monkeypatch.setenv('AUDIT_MODE', 'blocking')
    monkeypatch.setenv('AUDIT_DELAY_MS', '50')
    settings = Settings.from_env()
    assert settings.master_code == TEST_MASTER
    assert (settings.database_url, settings.environment, settings.audit_mode, settings.audit_delay_ms) == ('sqlite:///test.db', 'test', 'blocking', 50)
    assert TEST_MASTER not in repr(settings)


def test_optional_defaults(monkeypatch):
    monkeypatch.setenv('ESCAPE_MASTER_CODE', TEST_MASTER)
    for key in ('DATABASE_URL', 'APP_ENV', 'AUDIT_MODE', 'AUDIT_DELAY_MS'):
        monkeypatch.delenv(key, raising=False)
    settings = Settings.from_env()
    assert (settings.database_url, settings.environment, settings.audit_mode, settings.audit_delay_ms) == ('sqlite:///escape.db', 'development', 'async', 0)


def test_missing_secret_has_no_secret_value(monkeypatch):
    monkeypatch.delenv('ESCAPE_MASTER_CODE', raising=False)
    with pytest.raises(ValueError, match="^ESCAPE_MASTER_CODE обов'язкова$"):
        Settings.from_env()


@pytest.mark.parametrize('code', ['ESC-123-1234-1234', 'ESC-1234-1234-12345', 'ESC-1234-1234-1234-extra', 'wrong'])
def test_wrong_secret_format_never_echoes_input(monkeypatch, code):
    monkeypatch.setenv('ESCAPE_MASTER_CODE', code)
    with pytest.raises(ValueError) as error:
        Settings.from_env()
    assert str(error.value) == 'ESCAPE_MASTER_CODE має неправильний формат'
    assert code not in str(error.value)


@pytest.mark.parametrize('mode,delay,message', [
    ('other', '0', 'AUDIT_MODE: використайте async або blocking'),
    ('async', 'invalid', 'AUDIT_DELAY_MS має бути цілим числом'),
    ('async', '-1', 'AUDIT_DELAY_MS має бути від 0 до 1000'),
    ('async', '1001', 'AUDIT_DELAY_MS має бути від 0 до 1000'),
])
def test_invalid_audit_configuration(monkeypatch, mode, delay, message):
    monkeypatch.setenv('ESCAPE_MASTER_CODE', TEST_MASTER)
    monkeypatch.setenv('AUDIT_MODE', mode)
    monkeypatch.setenv('AUDIT_DELAY_MS', delay)
    with pytest.raises(ValueError) as error:
        Settings.from_env()
    assert str(error.value) == message
