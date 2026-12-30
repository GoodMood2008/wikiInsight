import pytest


class _FakeDB:
    def __init__(self):
        self._models = []  # list[dict]
        self._default = {}

    # ---- model configs ----
    def list_model_configs_visible_to_user(self, user_id: str):
        # 规则：public 对所有人可见；private 仅创建者可见
        out = []
        for m in self._models:
            if m["scope"] == "public" or m["user_id"] == user_id:
                out.append(m)
        # 保证“创建时间最早”在前：这里用插入顺序模拟
        return out

    def get_user_default_model(self, user_id: str):
        return self._default.get(user_id)

    def update_user_default_model(self, user_id: str, name):
        if name is None:
            self._default.pop(user_id, None)
        else:
            self._default[user_id] = name

    def create_model_config(self, name, user_id, model_name, open_api_key, base_url, scope,
                            context_window=128000, max_output_tokens=8000, use_proxy=False,
                            thinking_enabled=True):
        self._models.append(
            {
                "name": name,
                "user_id": user_id,
                "model_name": model_name,
                "open_api_key": open_api_key,
                "base_url": base_url,
                "scope": scope,
                "context_window": context_window,
                "max_output_tokens": max_output_tokens,
                "use_proxy": int(use_proxy),
                "thinking_enabled": int(thinking_enabled),
            }
        )

    def update_model_config(self, user_id, name, model_name, open_api_key, base_url, scope,
                            context_window=128000, max_output_tokens=8000, use_proxy=False,
                            thinking_enabled=None):
        for m in self._models:
            if m["name"] == name:
                te = (
                    m.get("thinking_enabled", 1)
                    if thinking_enabled is None
                    else int(thinking_enabled)
                )
                m.update(
                    {
                        "user_id": user_id,
                        "model_name": model_name,
                        "open_api_key": open_api_key,
                        "base_url": base_url,
                        "scope": scope,
                        "context_window": context_window,
                        "max_output_tokens": max_output_tokens,
                        "use_proxy": int(use_proxy),
                        "thinking_enabled": te,
                    }
                )
                return
        raise KeyError("not found")

    def delete_model_config(self, user_id, name):
        self._models = [m for m in self._models if not (m["name"] == name and m["user_id"] == user_id)]

    def get_model_config(self, name):
        for m in self._models:
            if m["name"] == name:
                return dict(m)
        return None

    def list_same_model_keys(self, user_id, model_name_alpha):
        # 找到该用户该别名的 model_name + base_url
        target = None
        for m in self._models:
            if m["name"] == model_name_alpha and m["user_id"] == user_id:
                target = m
                break
        if target is None:
            return []
        return [
            m for m in self._models
            if m["model_name"] == target["model_name"]
            and m["base_url"] == target["base_url"]
        ]


def _new_mgr(monkeypatch):
    from back_end.model import chat_llm_config_manager as mod

    fake = _FakeDB()

    class _DBFactory:
        def __new__(cls, *args, **kwargs):
            return fake

    monkeypatch.setattr(mod, "LLMConfigDatabase", _DBFactory)
    return mod.ChatLLMConfigManager(), fake


def test_list_user_models_requires_any_model(monkeypatch):
    mgr, _db = _new_mgr(monkeypatch)
    with pytest.raises(ValueError):
        mgr.list_user_models("u1")


def test_first_create_sets_default(monkeypatch):
    mgr, db = _new_mgr(monkeypatch)
    mgr.create_model_config(
        "u1",
        {
            "model_name_alpha": "m1",
            "model_name": "gpt-4",
            "open_api_key": "sk",
            "base_url": "http://x",
            "scope": "private",
        },
    )
    assert db.get_user_default_model("u1") == "m1"


def test_ensure_default_falls_back_to_first_visible(monkeypatch):
    mgr, db = _new_mgr(monkeypatch)
    # u1 创建两个模型，先后顺序 m1, m2
    db.create_model_config("m1", "u1", "a", "k", "b", "private")
    db.create_model_config("m2", "u1", "a", "k", "b", "private")
    # 默认被设置成不存在的值，应回填为最早的 m1
    db.update_user_default_model("u1", "missing")
    dto = mgr.list_user_models("u1")
    assert dto.default_model_name_alpha == "m1"
    assert any(x.model_name_alpha == "m1" and x.is_default for x in dto.model_config_list)


def test_get_model_config_permission(monkeypatch):
    mgr, db = _new_mgr(monkeypatch)
    db.create_model_config("pub", "u2", "a", "k", "b", "public")
    db.create_model_config("pvt", "u2", "a", "k", "b", "private")

    # u1 可读 public
    assert mgr.get_model_config("u1", "pub")["scope"] == "public"
    # u1 不可读 u2 的 private
    with pytest.raises(ValueError):
        mgr.get_model_config("u1", "pvt")


# ── list_same_model_keys 权限测试 ──


def _setup_multi_user_models(db):
    """构造 3 用户、同模型同 URL 的测试数据。"""
    db.create_model_config("nc-v8", "u1", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "private")
    db.create_model_config("nc-v8-u2", "u2", "nebulacoder-v8.0", "KEY-B", "https://api/v1", "public")
    db.create_model_config("nc-prod", "u3", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "public")


def test_list_same_model_keys_admin_sees_all(monkeypatch):
    """管理员能看到全库所有同模型的 key。"""
    mgr, db = _new_mgr(monkeypatch)
    _setup_multi_user_models(db)

    monkeypatch.setattr(
        "back_end.config.admin_config.AdminConfig.is_admin",
        lambda uid: uid == "u1",
    )

    keys = mgr.list_same_model_keys("u1", "nc-v8")
    assert len(keys) == 3
    key_strs = [k.open_api_key for k in keys]
    assert "KEY-A" in key_strs
    assert "KEY-B" in key_strs


def test_list_same_model_keys_nonadmin_sees_only_own(monkeypatch):
    """非管理员只能看到自己的 key。"""
    mgr, db = _new_mgr(monkeypatch)
    _setup_multi_user_models(db)

    monkeypatch.setattr(
        "back_end.config.admin_config.AdminConfig.is_admin",
        lambda uid: False,
    )

    keys = mgr.list_same_model_keys("u1", "nc-v8")
    assert len(keys) == 1
    assert keys[0].open_api_key == "KEY-A"
    assert keys[0].create_user_id == "u1"


def test_list_same_model_keys_nonadmin_no_cross_user(monkeypatch):
    """非管理员 u2 只能看到自己的 key，看不到 u1 和 u3 的。"""
    mgr, db = _new_mgr(monkeypatch)
    _setup_multi_user_models(db)

    monkeypatch.setattr(
        "back_end.config.admin_config.AdminConfig.is_admin",
        lambda uid: False,
    )

    keys = mgr.list_same_model_keys("u2", "nc-v8-u2")
    assert len(keys) == 1
    assert keys[0].open_api_key == "KEY-B"
    assert keys[0].create_user_id == "u2"


def test_list_same_model_keys_alias_not_found(monkeypatch):
    """别名不存在时返回空列表。"""
    mgr, db = _new_mgr(monkeypatch)
    _setup_multi_user_models(db)

    monkeypatch.setattr(
        "back_end.config.admin_config.AdminConfig.is_admin",
        lambda uid: uid == "u1",
    )

    keys = mgr.list_same_model_keys("u1", "not-exist")
    assert keys == []

