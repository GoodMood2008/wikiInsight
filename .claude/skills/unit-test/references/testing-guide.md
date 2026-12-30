# 测试开发指南

> 本指南描述 WikiInsight 项目的测试规范和实践。

---

## 测试原则

1. **测试覆盖** - 每个 `.py` 文件需有对应的 `test_*.py`
2. **单元测试优先** - 使用临时目录隔离测试
3. **单例重置** - 数据库类测试需重置单例状态
4. **Mock 外部依赖** - 不依赖真实网络或文件系统

---

## 测试结构

```
back_end/
├── database/
│   ├── admin_database.py
│   └── test_admin_database.py
├── app/
│   ├── routers/
│   │   ├── health.py
│   │   └── test_health.py
│   └── test_main.py
└── model/
    ├── chat_llm.py
    └── test_chat_llm.py
```

---

## 测试运行

### 运行所有测试

```bash
source ~/agent_venv/bin/activate && pytest back_end/ -v
```

### 运行特定测试

```bash
pytest back_end/database/test_admin_database.py -v
pytest back_end/database/test_admin_database.py::TestAdminDatabase -v
```

### 运行覆盖率

```bash
pytest back_end/ -v --cov=back_end --cov-report=html
```

---

## 单元测试规范

### 数据库测试模板

```python
import pytest
import tempfile
from pathlib import Path
from unittest.mock import patch

class TestNewDatabase:
    """NewDatabase 单元测试"""

    def setup_method(self):
        """每个测试前重置单例"""
        self.temp_dir = tempfile.mkdtemp()
        NewDatabase._instance = None
        NewDatabase._initialized = False

    def teardown_method(self):
        """每个测试后清理"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('back_end.database.new_database.NEW_DATABASE_PATH')
    def test_insert_and_query(self, mock_path):
        """测试插入和查询"""
        mock_path.__str__ = lambda self: str(Path(self.temp_dir) / 'new.db')
        mock_path.parent.mkdir.return_value = None

        db = NewDatabase()
        db.insert({"id": "1", "name": "test"})

        result = db.get_by_id("1")
        assert result is not None
        assert result["name"] == "test"

    def test_query_nonexistent(self):
        """测试查询不存在的记录"""
        db = NewDatabase()
        result = db.get_by_id("nonexistent")
        assert result is None
```

### 服务测试模板

```python
import pytest
from unittest.mock import Mock, patch

class TestMyService:
    """MyService 单元测试"""

    def test_process_success(self):
        """测试正常处理"""
        service = MyService()
        result = service.process("input")
        assert result == "expected_output"

    def test_process_error(self):
        """测试错误处理"""
        service = MyService()
        with pytest.raises(ValueError):
            service.process("invalid_input")

    @patch('back_end.services.my_service.external_call')
    def test_with_mock(self, mock_call):
        """测试使用 Mock"""
        mock_call.return_value = {"key": "value"}
        service = MyService()
        result = service.process_with_external("input")
        mock_call.assert_called_once_with("input")
```

---

## 前端测试

### 编译检查

```bash
cd front_end && npm run build
```

### 类型检查

```bash
cd front_end && npx tsc --noEmit
```

---

## Mock 最佳实践

### Mock 数据库路径

```python
from unittest.mock import patch
from pathlib import Path

@patch.object(NewDatabase, '_db_path')
def test_with_mock_path(mock_path, tmp_path):
    mock_path.__str__ = lambda self: str(tmp_path / 'test.db')
    db = NewDatabase()
    # ...
```

### Mock 外部 API

```python
from unittest.mock import patch, Mock

@patch('requests.get')
def test_external_api(mock_get):
    mock_get.return_value = Mock(
        json=lambda: {"data": "value"},
        status_code=200
    )
    # ...
```

### Mock 文件系统

```python
from unittest.mock import patch, mock_open

@patch('builtins.open', mock_open(read_data='content'))
def test_file_read():
    with open('file.txt') as f:
        content = f.read()
    assert content == 'content'
```

---

## 测试数据

### 使用 Fixtures

```python
# conftest.py
import pytest
from pathlib import Path

@pytest.fixture
def temp_db_dir(tmp_path):
    """临时数据库目录"""
    return tmp_path
```

---

## 常见问题

### Q: 单例模式导致测试间相互影响

**A**: 在 `setup_method` 和 `teardown_method` 中重置单例：

```python
def setup_method(self):
    MyClass._instance = None
    MyClass._initialized = False
```

### Q: 数据库文件被锁定

**A**: 确保每次操作后关闭连接，使用 `with` 语句：

```python
def _connect(self):
    conn = sqlite3.connect(self._db_path)
    conn.row_factory = sqlite3.Row
    return conn

# 使用时
with self._connect() as conn:
    conn.execute(...)
```

### Q: 测试运行太慢

**A**:
1. 使用 `pytest -x` 在第一个失败时停止
2. 使用 `pytest -k "test_name"` 只运行匹配的测试
3. 将慢速集成测试标记为 `@pytest.mark.slow`

---

## 相关文档

- `design-doc` skill 的 `references/backend-guide.md` — 后端开发规范
- `design-doc` skill 的 `references/frontend-guide.md` — 前端开发规范
