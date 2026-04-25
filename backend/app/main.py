from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings, refresh_settings
from app.core.logging_config import get_logger, setup_logging
from app.db.database import async_engine
from app.api.routes import auth, runs, workflows, websocket

setup_logging("INFO", json_logs=True)
log = get_logger("flowai.main")

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    refresh_settings()
    try:
        async with async_engine.connect() as c:
            await c.execute(text("SELECT 1"))
    except OSError as e:  # noqa: BLE001
        log.error("db_unreachable", exc_info=True)
    yield
    await async_engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(StarletteHTTPException)
async def http_exc_handler(  # type: ignore[no-untyped-def]
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content={"detail": exc.detail}
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(  # type: ignore[no-untyped-def]
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422, content={"detail": exc.errors()}
    )


@app.get("/api/health", tags=["health"])
async def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "flowai-backend",
        "ts": datetime.now(timezone.utc).isoformat(),
    }


app.include_router(auth.router, prefix="/api")
app.include_router(workflows.router, prefix="/api")
app.include_router(runs.router, prefix="/api")
app.include_router(websocket.router)
