# tests/

当前 MVP 的后端单测放在 `back_end/**/test_*.py`，由仓库根目录 `pytest.ini` 收集。

```bash
source ~/agent_venv/bin/activate
pytest back_end/ -v
```

前端测试：

```bash
cd front_end && npm test
```
