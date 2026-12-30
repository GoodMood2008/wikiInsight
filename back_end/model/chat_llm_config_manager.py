from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from back_end.database.llm_config_database import LLMConfigDatabase
from back_end.model.model_profile_writer import get_model_profile_writer


@dataclass(frozen=True)
class UserModelConfigDTO:
    create_user_id: str
    model_name_alpha: str
    base_url: str
    model_name: str
    open_api_key: str
    scope: str  # public/private
    is_fix: bool
    is_default: bool
    context_window: int = 128000
    max_output_tokens: int = 8000
    use_proxy: bool = False
    thinking_enabled: bool = True


@dataclass(frozen=True)
class UserPrivateModelConfigDTO:
    user_id: str
    model_config_list: List[UserModelConfigDTO]
    default_model_name_alpha: str


class ChatLLMConfigManager:
    """仅基于本地数据库的 LLM 配置管理器（不合并任何配置文件）。"""

    def __init__(self) -> None:
        self.db = LLMConfigDatabase()
        self._profile_writer = get_model_profile_writer()
        self._logger = logging.getLogger(__name__)

    def _ensure_default_model(self, user_id: str) -> str:
        """确保用户有一个有效默认模型。

        规则：
        - 如果用户可见模型为空：报错
        - 如果用户未设置默认：取创建时间最早的那条作为默认
        - 如果默认已不存在：同样回填为最早那条
        """
        visible = self.db.list_model_configs_visible_to_user(user_id)
        if not visible:
            raise ValueError("当前用户没有任何可用模型配置，请先创建模型")

        current_default = self.db.get_user_default_model(user_id)
        visible_names = {m["name"] for m in visible}
        if current_default and current_default in visible_names:
            return current_default

        first_name = visible[0]["name"]
        self.db.update_user_default_model(user_id, first_name)
        return first_name

    def list_user_models(self, user_id: str) -> UserPrivateModelConfigDTO:
        default_name = self._ensure_default_model(user_id)
        visible = self.db.list_model_configs_visible_to_user(user_id)

        items: List[UserModelConfigDTO] = []
        for cfg in visible:
            items.append(
                UserModelConfigDTO(
                    create_user_id=cfg["user_id"],
                    model_name_alpha=cfg["name"],
                    base_url=cfg["base_url"],
                    model_name=cfg["model_name"],
                    open_api_key=cfg["open_api_key"],
                    scope=cfg["scope"],
                    is_fix=(cfg["user_id"] != user_id),
                    is_default=(cfg["name"] == default_name),
                    context_window=cfg.get("context_window", 128000),
                    max_output_tokens=cfg.get("max_output_tokens", 8000),
                    use_proxy=bool(cfg.get("use_proxy", 0)),
                    thinking_enabled=bool(cfg.get("thinking_enabled", 1)),
                )
            )

        return UserPrivateModelConfigDTO(
            user_id=user_id,
            model_config_list=items,
            default_model_name_alpha=default_name,
        )

    def set_default_model(self, user_id: str, model_name_alpha: str) -> None:
        visible = self.db.list_model_configs_visible_to_user(user_id)
        if not visible:
            raise ValueError("当前用户没有任何可用模型配置，请先创建模型")
        visible_names = {m["name"] for m in visible}
        if model_name_alpha not in visible_names:
            raise ValueError("默认模型必须是当前用户可见的模型配置")
        self.db.update_user_default_model(user_id, model_name_alpha)

    def create_model_config(self, user_id: str, payload: Dict[str, Any]) -> None:
        name = str(payload.get("model_name_alpha", "")).strip()
        model_name = str(payload.get("model_name", "")).strip()
        base_url = str(payload.get("base_url", "")).strip()
        open_api_key = str(payload.get("open_api_key", "")).strip()
        scope = str(payload.get("scope", "")).strip()
        context_window = int(payload.get("context_window", 128000))
        max_output_tokens = int(payload.get("max_output_tokens", 8000))
        use_proxy = bool(payload.get("use_proxy", False))
        raw_thinking = payload.get("thinking_enabled", None)
        thinking_enabled = True if raw_thinking is None else bool(raw_thinking)

        self.db.create_model_config(
            name=name,
            user_id=user_id,
            model_name=model_name,
            open_api_key=open_api_key,
            base_url=base_url,
            scope=scope,
            context_window=context_window,
            max_output_tokens=max_output_tokens,
            use_proxy=use_proxy,
            thinking_enabled=thinking_enabled,
        )

        # 第一次创建模型时，自动设为默认模型
        current_default = self.db.get_user_default_model(user_id)
        if not current_default:
            self.db.update_user_default_model(user_id, name)

        self._sync_model_profile_yaml(model_name, context_window, max_output_tokens)

    def update_model_config(self, user_id: str, payload: Dict[str, Any]) -> None:
        name = str(payload.get("model_name_alpha", "")).strip()
        model_name = str(payload.get("model_name", "")).strip()
        base_url = str(payload.get("base_url", "")).strip()
        open_api_key = str(payload.get("open_api_key", "")).strip()
        scope = str(payload.get("scope", "")).strip()
        context_window = int(payload.get("context_window", 128000))
        max_output_tokens = int(payload.get("max_output_tokens", 8000))
        use_proxy = bool(payload.get("use_proxy", False))
        raw_thinking = payload.get("thinking_enabled", None)
        thinking_enabled = None if raw_thinking is None else bool(raw_thinking)

        self.db.update_model_config(
            user_id=user_id,
            name=name,
            model_name=model_name,
            open_api_key=open_api_key,
            base_url=base_url,
            scope=scope,
            context_window=context_window,
            max_output_tokens=max_output_tokens,
            use_proxy=use_proxy,
            thinking_enabled=thinking_enabled,
        )

        self._sync_model_profile_yaml(model_name, context_window, max_output_tokens)

    def delete_model_config(self, user_id: str, model_name_alpha: str) -> None:
        self.db.delete_model_config(user_id=user_id, name=model_name_alpha)

        # 如果删掉的是默认模型，则回填默认
        current_default = self.db.get_user_default_model(user_id)
        if current_default == model_name_alpha:
            # 清空后由 _ensure_default_model 再回填（若无可用模型会报错）
            self.db.update_user_default_model(user_id, None)
            try:
                self._ensure_default_model(user_id)
            except ValueError:
                # 没有任何模型时允许删除成功；后续查询列表时再按规则报错
                pass

    def get_model_config(self, user_id: str, model_name_alpha: str) -> Dict[str, Any]:
        cfg = self.db.get_model_config(model_name_alpha)
        if not cfg:
            raise ValueError("模型配置不存在")
        # 仅允许访问 public 或自己的 private
        if cfg["scope"] != "public" and cfg["user_id"] != user_id:
            raise ValueError("无权限访问该模型配置")
        return cfg

    def list_same_model_keys(self, user_id: str, model_name_alpha: str) -> List[UserModelConfigDTO]:
        """系统级接口：根据用户模型别名，查同 model_name + base_url 的 key 列表。

        管理员：返回全库所有匹配 key（跨用户）。
        非管理员：受平台开关 admin_api_keys_admin_only（设计 82 §6b）；默认含管理员 key，勾选后仅自有。
        """
        from back_end.config.admin_config import AdminConfig

        rows = self.db.list_same_model_keys(user_id, model_name_alpha)
        if AdminConfig.is_admin(user_id):
            filtered = rows
        else:
            filtered = [r for r in rows if r["user_id"] == user_id]
        return [
            UserModelConfigDTO(
                create_user_id=r["user_id"],
                model_name_alpha=r["name"],
                base_url=r["base_url"],
                model_name=r["model_name"],
                open_api_key=r["open_api_key"],
                scope=r["scope"],
                is_fix=(r["user_id"] != user_id),
                is_default=False,
                context_window=r.get("context_window", 128000),
                max_output_tokens=r.get("max_output_tokens", 8000),
                use_proxy=bool(r.get("use_proxy", 0)),
                thinking_enabled=bool(r.get("thinking_enabled", 1)),
            )
            for r in filtered
        ]

    def _sync_model_profile_yaml(
        self, model_name: str, context_window: int, max_output_tokens: int
    ) -> None:
        """将模型能力参数同步到外部 model_profiles.yaml（失败不阻塞主流程）。"""
        try:
            self._profile_writer.upsert_profile(
                model_id_prefix=model_name,
                context_window=context_window,
                max_output_tokens=max_output_tokens,
            )
        except Exception as e:
            self._logger.warning("同步 model_profiles.yaml 失败 (%s): %s", model_name, e)


_manager_singleton: Optional[ChatLLMConfigManager] = None


def get_chat_llm_config_manager() -> ChatLLMConfigManager:
    global _manager_singleton
    if _manager_singleton is None:
        _manager_singleton = ChatLLMConfigManager()
    return _manager_singleton

