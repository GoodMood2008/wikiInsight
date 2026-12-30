# 后端开发指南

> 本指南帮助开发者快速上手 WikiInsight 后端开发。

---

## 目录结构

```
back_end/
├── app/
│   ├── main.py                 # FastAPI 入口，端口 9300
│   ├── routers/
│   │   ├── health.py           # 健康检查
│   │   ├── home.py             # 首页卡片
│   │   ├── auth.py             # 登录
│   │   ├── admin.py            # 管理员
│   │   └── llm_config.py           # 模型配置
│   ├── auth/                   # JWT 与登录服务
│   └── mcp_client/             # 登录用 ZTE 客户端
├── database/
│   ├── admin_database.py
│   └── llm_config_database.py
├── model/
│   ├── chat_llm.py
│   └── chat_llm_config_manager.py
└── config/
    └── settings.py             # 数据目录 .wiki_insight
```

---

## 开发环境

```bash
python3 -m venv ~/agent_venv
source ~/agent_venv/bin/activate
pip install -r back_end/requirements.txt
```

启动（必须从项目根目录）：

```bash
python3 -m back_end.app.main
```

- API: http://localhost:9300
- Docs: http://localhost:9300/docs
- Health: http://localhost:9300/wikiinsight/health

---

## 核心原则

### 1. 绝对导入

```python
from back_end.database.admin_database import AdminDatabase
```

### 2. 单例模式

数据库类使用单例，写操作后关闭连接。

### 3. API 前缀

业务接口使用 `/wikiinsight` 前缀；登录与模型配置沿用 `/api/auth`、`/api/llm-config`。

```python
router = APIRouter(prefix="/wikiinsight/home", tags=["home"])
```

---

## 添加新路由

```python
# back_end/app/routers/new_feature.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/new-feature")
async def get_new_feature():
    return {"message": "Hello"}
```

在 `main.py` 中：

```python
app.include_router(new_feature.router, prefix="/wikiinsight", tags=["new-feature"])
```

前端 `next.config.ts` 已代理 `/wikiinsight/:path*` 到 `http://localhost:9300`。

---

## 测试

```bash
source ~/agent_venv/bin/activate
pytest back_end/ -v
pytest back_end/database/test_admin_database.py -v
```

每个 `.py` 文件需有对应的 `test_*.py`。

---

## 相关文档

- `docs/design-docs/README.md`
- `docs/architecture/README.md`
- `unit-test` skill 的 `references/testing-guide.md`
