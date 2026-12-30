"""
back_end FastAPI 入口：最简 API，供前端调用。

端口 9300，路由前缀 /wikiinsight。
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
import os
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from back_end.app.routers import (
    health,
    auth,
    llm_config,
    home,
    admin,
    tasks,
)
from back_end.wikiinsight.task_scheduler import get_task_scheduler
from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.usage_audit_host import UsageAuditHost
from back_end.tools.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

# 统一把进程工作目录固定到工程根目录，确保 `.wiki_insight/...` 落在本工程下。
_REPO_ROOT_DIR = Path(__file__).resolve().parents[2]
try:
    os.chdir(_REPO_ROOT_DIR)
except Exception:
    logger.warning("Failed to chdir to repo root: %s", _REPO_ROOT_DIR, exc_info=True)

from back_end.model.endpoint_thinking_config import get_endpoint_thinking_config

get_endpoint_thinking_config(reload=True)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    TaskStore().align_owners_to_admin()
    scheduler = get_task_scheduler()
    await scheduler.start()
    try:
        yield
    finally:
        await scheduler.stop()


app = FastAPI(
    title="WikiInsight API",
    description="WikiInsight MVP API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/wikiinsight", tags=["health"])
app.include_router(home.router, prefix="/wikiinsight/home", tags=["home"])

app.include_router(auth.router)
app.include_router(llm_config.router)
app.include_router(admin.router)
app.include_router(tasks.router)
UsageAuditHost().install(app)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """请求日志中间件。"""
    req_id = uuid.uuid4().hex[:8]
    start = time.monotonic()
    logger.info(
        "req.start id=%s method=%s path=%s query=%s client=%s",
        req_id,
        request.method,
        request.url.path,
        request.url.query,
        getattr(request.client, "host", "-"),
    )
    try:
        response = await call_next(request)
    except Exception:
        elapsed_ms = int((time.monotonic() - start) * 1000)
        logger.exception("req.error id=%s elapsed_ms=%s", req_id, elapsed_ms)
        raise

    elapsed_ms = int((time.monotonic() - start) * 1000)
    logger.info(
        "req.end id=%s status=%s elapsed_ms=%s",
        req_id,
        response.status_code,
        elapsed_ms,
    )
    response.headers["X-Request-ID"] = req_id
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "Unhandled exception path=%s method=%s error=%s",
        request.url.path,
        request.method,
        exc,
    )
    return JSONResponse(status_code=500, content={"detail": str(exc)})


def run_server(host: str = "0.0.0.0", port: int = 9300) -> None:
    import uvicorn

    logger.info("Starting WikiInsight API server on %s:%s", host, port)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
