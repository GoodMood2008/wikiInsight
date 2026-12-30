"""
test_platform.py — 跨平台测试辅助（Windows / Linux 文件锁与路径差异）。

职责：safe_rmtree、safe_unlink、路径断言、TestClient 清理。
链路位置：back_end/conftest.py · 单测 tearDown / fixture。
"""

from __future__ import annotations

import gc
import os
import platform
import shutil
import stat
import time
from pathlib import Path
from typing import Any

_ORIGINAL_RMTREE = shutil.rmtree
_ORIGINAL_REMOVE = os.remove

IS_WINDOWS = platform.system() == "Windows"
IS_LINUX = platform.system() == "Linux"


def _chmod_writable(path: str) -> None:
    try:
        os.chmod(path, stat.S_IWRITE)
    except OSError:
        pass


def _remove_readonly_handler(func, path: str, _exc_info) -> None:
    _chmod_writable(path)
    func(path)


def safe_rmtree(
    path: os.PathLike[str] | str,
    *,
    ignore_errors: bool = False,
    onerror=None,
) -> None:
    """删除目录树；Windows 上对 WinError 32 重试并清除只读位。"""
    target = str(path)
    if not os.path.exists(target):
        return
    gc.collect()
    handler = onerror if onerror is not None else _remove_readonly_handler
    attempts = 10 if IS_WINDOWS else 1
    last_error: BaseException | None = None
    for attempt in range(attempts):
        try:
            _ORIGINAL_RMTREE(target, onerror=handler)
            return
        except PermissionError as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(0.05 * (attempt + 1))
                gc.collect()
    if ignore_errors:
        return
    if last_error is not None:
        raise last_error
    _ORIGINAL_RMTREE(target, onerror=handler)


def safe_unlink(path: os.PathLike[str] | str) -> None:
    """删除单个文件；Windows 上文件句柄释放后重试。"""
    target = Path(path)
    if not target.is_file():
        return
    gc.collect()
    attempts = 10 if IS_WINDOWS else 1
    last_error: BaseException | None = None
    for attempt in range(attempts):
        try:
            target.unlink()
            return
        except PermissionError as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(0.05 * (attempt + 1))
                gc.collect()
    if last_error is not None:
        raise last_error
    target.unlink()


def restore_backup_file(backup_path: str) -> None:
    """从 .bak 恢复文件；Windows 上目标已存在时需先删除。"""
    if not os.path.isfile(backup_path):
        return
    target = backup_path.removesuffix(".bak")
    if os.path.isfile(target):
        os.remove(target)
    os.rename(backup_path, target)


def paths_equal(a: os.PathLike[str] | str, b: os.PathLike[str] | str) -> bool:
    """跨平台路径等价比较（normpath + normcase）。"""
    return os.path.normcase(os.path.normpath(str(a))) == os.path.normcase(
        os.path.normpath(str(b))
    )


def path_as_posix(path: os.PathLike[str] | str) -> str:
    """断言用：统一为正斜杠形式。"""
    return str(path).replace("\\", "/")


def path_ends_with(path: os.PathLike[str] | str, suffix: str) -> bool:
    return path_as_posix(path).endswith(path_as_posix(suffix))


def close_if_possible(obj: Any) -> None:
    close = getattr(obj, "close", None)
    if callable(close):
        close()


def patch_shutil_rmtree() -> None:
    """将 shutil.rmtree / os.remove 替换为跨平台安全版本（pytest 启动时调用一次）。"""

    def _patched_rmtree(
        path: os.PathLike[str] | str,
        ignore_errors: bool = False,
        onerror=None,
    ) -> None:
        safe_rmtree(path, ignore_errors=ignore_errors, onerror=onerror)

    def _patched_remove(path: os.PathLike[str] | str) -> None:
        safe_unlink(path)

    shutil.rmtree = _patched_rmtree  # type: ignore[method-assign]
    os.remove = _patched_remove  # type: ignore[method-assign]
