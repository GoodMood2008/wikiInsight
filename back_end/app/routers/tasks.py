"""
任务 CRUD 与运行控制路由。
链路位置：前端 → /wikiinsight/tasks* → TaskStore / TaskRunner / TaskBrowser。
当前范围：CRUD、立即运行、目录树、文件只读、当前看板、定时启停、停止本轮。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from back_end.app.auth_user import get_authenticated_user_id, require_admin
from back_end.wikiinsight.run_cancel_helper import RunCancelHelper
from back_end.wikiinsight.task_browser import TaskBrowser, TaskBrowserError
from back_end.wikiinsight.task_runner import get_task_runner
from back_end.wikiinsight.task_start_guard import StartGuardError, TaskStartGuard
from back_end.wikiinsight.task_store import (
    TaskConflictError,
    TaskNotFoundError,
    TaskPermissionError,
    TaskStore,
    TaskStoreError,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/wikiinsight/tasks", tags=["tasks"])


class ScheduleBody(BaseModel):
    mode: str
    daily_at: Optional[str] = None
    interval_minutes: Optional[int] = None


class TaskCreateBody(BaseModel):
    name: str
    urls: List[str]
    description: str = ""
    prompt: str = ""
    start_at: str
    schedule: ScheduleBody


class TaskUpdateBody(BaseModel):
    name: Optional[str] = None
    urls: Optional[List[str]] = None
    description: Optional[str] = None
    prompt: Optional[str] = None
    schedule: Optional[ScheduleBody] = None
    start_at: Optional[str] = Field(default=None)


def _store() -> TaskStore:
    return TaskStore()


def _http_from_store(exc: Exception) -> HTTPException:
    if isinstance(exc, TaskNotFoundError):
        return HTTPException(status_code=404, detail="任务不存在")
    if isinstance(exc, TaskPermissionError):
        return HTTPException(status_code=403, detail="无权访问该任务")
    if isinstance(exc, TaskConflictError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, StartGuardError):
        return HTTPException(status_code=exc.status_code, detail=exc.message)
    if isinstance(exc, TaskBrowserError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, FileNotFoundError):
        return HTTPException(status_code=404, detail="文件不存在")
    if isinstance(exc, TaskStoreError):
        return HTTPException(status_code=400, detail=str(exc))
    raise exc


@router.get("")
async def list_tasks(request: Request) -> Dict[str, Any]:
    await get_authenticated_user_id(request)
    items = _store().list_all_summaries()
    return {"items": items, "total": len(items)}


@router.post("")
async def create_task(request: Request, body: TaskCreateBody) -> Dict[str, Any]:
    user_id = await require_admin(request)
    try:
        return _store().create(user_id, body.model_dump())
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.post("/{task_id}/run")
async def run_task(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await require_admin(request)
    try:
        return await get_task_runner().start_background(
            task_id,
            user_id,
            trigger="manual",
            require_web_session=True,
        )
    except StartGuardError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.post("/{task_id}/stop")
async def stop_task(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await require_admin(request)
    try:
        return await RunCancelHelper(store=_store(), runner=get_task_runner()).stop(
            task_id, user_id
        )
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.post("/{task_id}/schedule/start")
async def start_schedule(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await require_admin(request)
    store = _store()
    try:
        summary = store.get_summary(task_id, user_id)
        if summary.get("schedule_enabled"):
            raise TaskConflictError("定时已启动")
        task = store.load_task(task_id)
        await TaskStartGuard().assert_can_start(task, user_id, require_web_session=True)
        return store.set_schedule_enabled(task_id, user_id, True)
    except StartGuardError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.post("/{task_id}/schedule/stop")
async def stop_schedule(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await require_admin(request)
    store = _store()
    try:
        summary = store.get_summary(task_id, user_id)
        if not summary.get("schedule_enabled"):
            raise TaskConflictError("定时未启动")
        return store.set_schedule_enabled(task_id, user_id, False)
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.get("/{task_id}/tree")
async def get_tree(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await get_authenticated_user_id(request)
    try:
        return TaskBrowser(_store()).tree(task_id, user_id)
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.get("/{task_id}/file")
async def get_file(
    task_id: str,
    request: Request,
    path: str = Query(..., min_length=1),
) -> Dict[str, Any]:
    user_id = await get_authenticated_user_id(request)
    try:
        return TaskBrowser(_store()).read_file(task_id, user_id, path)
    except (
        TaskStoreError,
        TaskNotFoundError,
        TaskPermissionError,
        TaskConflictError,
        TaskBrowserError,
        FileNotFoundError,
    ) as exc:
        raise _http_from_store(exc) from exc


@router.get("/{task_id}/status")
async def get_status(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await get_authenticated_user_id(request)
    try:
        return TaskBrowser(_store()).status(task_id, user_id)
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.get("/{task_id}")
async def get_task(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await get_authenticated_user_id(request)
    try:
        return _store().get_summary(task_id, user_id)
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.put("/{task_id}")
async def update_task(task_id: str, request: Request, body: TaskUpdateBody) -> Dict[str, Any]:
    user_id = await require_admin(request)
    payload = body.model_dump(exclude_unset=True)
    try:
        return _store().update(task_id, user_id, payload)
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc


@router.delete("/{task_id}")
async def delete_task(task_id: str, request: Request) -> Dict[str, Any]:
    user_id = await require_admin(request)
    try:
        _store().delete(task_id, user_id)
        return {"success": True}
    except (TaskStoreError, TaskNotFoundError, TaskPermissionError, TaskConflictError) as exc:
        raise _http_from_store(exc) from exc
