"""model/model_profile_writer.py — 将模型能力参数写入外部 YAML 文件。

职责：
    - 读写 .langchain_agentx/provider/model_profiles.yaml
    - 按 model_id_prefix 精确匹配执行 upsert（存在则更新，不存在则追加）
    - 文件或目录不存在时自动创建

链路位置：
    ChatLLMConfigManager 创建/更新模型配置后调用，将参数同步到 yaml。
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_YAML_PATH = str(_PROJECT_ROOT / ".langchain_agentx" / "provider" / "model_profiles.yaml")
_DEFAULTS: Dict[str, Any] = {
    "context_window": 32000,
    "max_output_tokens": 8192,
    "provider": "openai",
    "supports_cache": False,
    "default_temperature": 0.7,
    "default_top_p": 0.5,
}


class ModelProfileWriter:
    """读写 .langchain_agentx/provider/model_profiles.yaml。"""

    def __init__(self, yaml_path: str | None = None) -> None:
        self._yaml_path = yaml_path or _DEFAULT_YAML_PATH

    @property
    def yaml_path(self) -> Path:
        return Path(self._yaml_path)

    def upsert_profile(
        self,
        model_id_prefix: str,
        context_window: int,
        max_output_tokens: int,
    ) -> None:
        """按 model_id_prefix 精确匹配 upsert 一条 profile。

        - 匹配到相同 model_id_prefix：更新 context_window 和 max_output_tokens
        - 未匹配：追加新条目（provider 默认 openai）
        """
        data = self._read_yaml()
        profiles: List[Dict[str, Any]] = data.get("profiles") or []

        # 设计 87 §05b：DeepSeek 系 default_top_p=null（新建与更新都收敛）
        is_deepseek = "deepseek" in model_id_prefix.lower()
        found = False
        for p in profiles:
            if p.get("model_id_prefix") == model_id_prefix:
                p["context_window"] = context_window
                p["max_output_tokens"] = max_output_tokens
                if is_deepseek:
                    p["default_top_p"] = None
                found = True
                break

        if not found:
            top_p = None if is_deepseek else 0.5
            profiles.append({
                "model_id_prefix": model_id_prefix,
                "context_window": context_window,
                "max_output_tokens": max_output_tokens,
                "provider": "openai",
                "supports_cache": False,
                "default_temperature": 0.7,
                "default_top_p": top_p,
            })

        data["profiles"] = profiles
        if "defaults" not in data:
            data["defaults"] = dict(_DEFAULTS)

        self._write_yaml(data)

    def _read_yaml(self) -> Dict[str, Any]:
        """读取并解析 yaml 文件；文件不存在时返回空结构。"""
        path = self.yaml_path
        if not path.exists():
            return {"profiles": [], "defaults": dict(_DEFAULTS)}
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = yaml.safe_load(f)
            return raw if isinstance(raw, dict) else {"profiles": [], "defaults": dict(_DEFAULTS)}
        except Exception as e:
            logger.warning("读取 model_profiles.yaml 失败: %s", e)
            return {"profiles": [], "defaults": dict(_DEFAULTS)}

    def _write_yaml(self, data: Dict[str, Any]) -> None:
        """将数据写入 yaml 文件，自动创建父目录。"""
        path = self.yaml_path
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, sort_keys=False, default_flow_style=False, allow_unicode=True)
        logger.info("已写入 model_profiles.yaml: %s", path)


_writer_singleton: Optional[ModelProfileWriter] = None


def get_model_profile_writer() -> ModelProfileWriter:
    global _writer_singleton
    if _writer_singleton is None:
        _writer_singleton = ModelProfileWriter()
    return _writer_singleton
