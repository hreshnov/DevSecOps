"""Read configuration from the environment without exposing secret values."""
from dataclasses import dataclass, field
import os
import re

MASTER_PATTERN = re.compile(r"ESC-[0-9]{4}-[0-9]{4}-[0-9]{4}\Z")


@dataclass(frozen=True)
class Settings:
    master_code: str = field(repr=False)
    database_url: str = "sqlite:///escape.db"
    environment: str = "development"
    audit_mode: str = "async"
    audit_delay_ms: int = 0

    @classmethod
    def from_env(cls):
        code = os.getenv("ESCAPE_MASTER_CODE", "")
        if not code:
            raise ValueError("ESCAPE_MASTER_CODE обов'язкова")
        if MASTER_PATTERN.fullmatch(code) is None:
            raise ValueError("ESCAPE_MASTER_CODE має неправильний формат")
        mode = os.getenv("AUDIT_MODE", "async")
        if mode not in {"async", "blocking"}:
            raise ValueError("AUDIT_MODE: використайте async або blocking")
        try:
            delay = int(os.getenv("AUDIT_DELAY_MS", "0"))
        except ValueError:
            raise ValueError("AUDIT_DELAY_MS має бути цілим числом") from None
        if not 0 <= delay <= 1000:
            raise ValueError("AUDIT_DELAY_MS має бути від 0 до 1000")
        return cls(code, os.getenv("DATABASE_URL", "sqlite:///escape.db"),
                   os.getenv("APP_ENV", "development"), mode, delay)
