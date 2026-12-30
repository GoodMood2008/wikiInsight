import sys
from pathlib import Path

# WHY: pydantic 2.12.x 的 RootModel 泛型在 mcp.types 模块级定义时，会查
# sys.modules['pydantic.root_model']；正常导入顺序会提前触发该子模块加载，
# 但 coverage 的 tracer 改变导入时序后该键可能尚未存在，导致
# KeyError: 'pydantic.root_model'（仅在开覆盖率时复现）。这里 eager-import
# 预注册，使 coverage 下也能正常收集依赖 back_end.app.main 的测试。
import pydantic.root_model  # noqa: F401

import gc
import time

import pytest

from back_end.tools.test_platform import IS_WINDOWS, close_if_possible, patch_shutil_rmtree


def pytest_configure():
    # 确保测试时可以 import back_end.*（在某些运行方式下 sys.path 不包含 repo root）
    repo_root = Path(__file__).resolve().parents[1]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    patch_shutil_rmtree()


@pytest.fixture(autouse=True)
def _close_unittest_test_clients(request):
    """Windows：unittest TestCase 上的 TestClient 在 tearDown 前关闭，避免 SQLite 锁文件。"""
    yield
    inst = getattr(request, "instance", None)
    if inst is not None:
        close_if_possible(getattr(inst, "client", None))
    if IS_WINDOWS:
        gc.collect()
        time.sleep(0.01)

