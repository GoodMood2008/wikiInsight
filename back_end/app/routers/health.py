"""健康检查与版本。"""
from __future__ import annotations

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def get_health() -> dict:
    """健康检查，供前端探测后端是否可用。"""
    return {"status": "ok", "version": "0.1.0"}
