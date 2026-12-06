"""HTTP validation and an optional measurable audit-I/O bottleneck."""
import asyncio
import time
from fastapi import FastAPI, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool
from .config import Settings
from .service import FixedClock, InMemoryLeaderboard, ScoreService


class ScoreRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    team_id: str = Field(min_length=1, max_length=40, pattern=r'^[A-Za-z0-9_-]+$')
    started_at: AwareDatetime
    finished_at: AwareDatetime
    hints: int = Field(ge=0, strict=True)


class ScoreResponse(BaseModel):
    score: int
    eligible_for_record: bool
    record_updated: bool


def create_app(settings=None, leaderboard=None):
    settings = settings if settings is not None else Settings.from_env()
    board = leaderboard if leaderboard is not None else InMemoryLeaderboard()
    app = FastAPI(title='Escape Lab score API', version='0.1.0')
    app.state.leaderboard = board

    @app.get('/health')
    async def health():
        return {'status': 'ok'}

    @app.post('/games/score', response_model=ScoreResponse)
    async def score_game(body: ScoreRequest):
        # A controlled external audit-I/O surrogate; never logs the master code.
        if settings.audit_delay_ms:
            delay = settings.audit_delay_ms / 1000
            if settings.audit_mode == 'blocking':
                await run_in_threadpool(time.sleep, delay)
            else:
                await asyncio.sleep(delay)
        service = ScoreService(FixedClock(body.finished_at), board)
        try:
            result = service.finish(body.team_id, body.started_at, body.hints)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from None
        return ScoreResponse(score=result.score, eligible_for_record=result.eligible,
                             record_updated=result.record_updated)

    return app
