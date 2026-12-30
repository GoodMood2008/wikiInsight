"""端点 thinking / Retry-After 覆盖配置：YAML + 最长前缀匹配（设计 87 §05 · 88 §03）。"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit, urlunsplit

import yaml

from back_end.tools.file_utils import safe_read_yaml

_DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[2] / "config" / "llm_thinking_endpoints.yaml"
)

_ALLOWED_BRANCH_KEYS = frozenset({"extra_body", "reasoning_effort"})
_ALLOWED_ITEM_KEYS = frozenset(
    {"base_url_prefix", "enabled", "disabled", "retry_after"}
)
_ALLOWED_RETRY_AFTER_KEYS = frozenset({"source_header", "margin_seconds"})


@dataclass(frozen=True)
class EndpointThinkingRule:
    """单条 base_url 前缀：thinking 覆盖 + 可选 retry_after 归一化规则。"""

    base_url_prefix: str
    enabled_extra_body: dict[str, Any]
    enabled_reasoning_effort: Optional[str]
    disabled_extra_body: dict[str, Any]
    disabled_reasoning_effort: Optional[str]
    retry_after_source_header: Optional[str] = None
    retry_after_margin_seconds: int = 1


class EndpointThinkingConfigLoader:
    """加载并匹配 llm_thinking_endpoints.yaml；非法配置 fail-fast。"""

    def __init__(self, path: Path | str | None = None) -> None:
        self._path = Path(path) if path is not None else _DEFAULT_CONFIG_PATH
        self._rules: list[EndpointThinkingRule] = []
        self._loaded = False

    @property
    def path(self) -> Path:
        return self._path

    @property
    def rules(self) -> list[EndpointThinkingRule]:
        if not self._loaded:
            self.load()
        return list(self._rules)

    def load(self) -> list[EndpointThinkingRule]:
        if not self._path.is_file():
            raise FileNotFoundError(
                f"llm thinking endpoints 配置不存在: {self._path}"
            )
        try:
            raw = yaml.safe_load(safe_read_yaml(self._path))
        except Exception as exc:  # noqa: BLE001
            raise ValueError(
                f"llm thinking endpoints YAML 解析失败: {self._path}: {exc}"
            ) from exc
        if not isinstance(raw, dict):
            raise ValueError(
                f"llm thinking endpoints 顶层必须是 dict: {self._path}"
            )
        endpoints = raw.get("endpoints")
        if not isinstance(endpoints, list):
            raise ValueError(
                f"llm thinking endpoints.endpoints 必须是 list: {self._path}"
            )
        unknown_top = set(raw.keys()) - {"endpoints"}
        if unknown_top:
            raise ValueError(
                f"llm thinking endpoints 含未知顶层键: {sorted(unknown_top)}"
            )

        rules: list[EndpointThinkingRule] = []
        seen_prefixes: set[str] = set()
        for idx, item in enumerate(endpoints):
            rule = self._parse_item(item, idx)
            if rule.base_url_prefix in seen_prefixes:
                raise ValueError(
                    f"llm thinking endpoints 重复前缀: {rule.base_url_prefix}"
                )
            seen_prefixes.add(rule.base_url_prefix)
            rules.append(rule)

        self._rules = rules
        self._loaded = True
        return list(self._rules)

    def match(self, base_url: str) -> Optional[EndpointThinkingRule]:
        if not self._loaded:
            self.load()
        try:
            url_norm = self.normalize_base_url(base_url)
        except ValueError:
            return None
        best: Optional[EndpointThinkingRule] = None
        best_len = -1
        for rule in self._rules:
            prefix = rule.base_url_prefix
            if url_norm == prefix or url_norm.startswith(prefix + "/"):
                if len(prefix) > best_len:
                    best = rule
                    best_len = len(prefix)
        return best

    @staticmethod
    def normalize_base_url(url: str) -> str:
        text = (url or "").strip()
        if not text:
            raise ValueError("base_url 不能为空")
        parts = urlsplit(text)
        scheme = (parts.scheme or "").lower()
        netloc = (parts.netloc or "").lower()
        path = parts.path or ""
        while path.endswith("/"):
            path = path[:-1]
        # 无 scheme 的裸路径：仅 strip 尾斜杠
        if not scheme and not netloc:
            norm = text.rstrip("/")
            if not norm:
                raise ValueError("base_url 不能为空")
            return norm
        return urlunsplit((scheme, netloc, path, "", ""))

    def _parse_item(self, item: Any, idx: int) -> EndpointThinkingRule:
        if not isinstance(item, dict):
            raise ValueError(
                f"llm thinking endpoints[{idx}] 必须是 dict"
            )
        prefix_raw = item.get("base_url_prefix")
        if not isinstance(prefix_raw, str) or not prefix_raw.strip():
            raise ValueError(
                f"llm thinking endpoints[{idx}].base_url_prefix 必须是非空 str"
            )
        unknown = set(item.keys()) - _ALLOWED_ITEM_KEYS
        if unknown:
            raise ValueError(
                f"llm thinking endpoints[{idx}] 含未知键: {sorted(unknown)}"
            )
        enabled = item.get("enabled")
        disabled = item.get("disabled")
        if not isinstance(enabled, dict) or not isinstance(disabled, dict):
            raise ValueError(
                f"llm thinking endpoints[{idx}] 必须含 enabled/disabled dict"
            )
        en_extra, en_effort = self._parse_branch(enabled, idx, "enabled")
        dis_extra, dis_effort = self._parse_branch(disabled, idx, "disabled")
        source_header, margin = self._parse_retry_after(
            item.get("retry_after"), idx
        )
        prefix = self.normalize_base_url(prefix_raw)
        return EndpointThinkingRule(
            base_url_prefix=prefix,
            enabled_extra_body=en_extra,
            enabled_reasoning_effort=en_effort,
            disabled_extra_body=dis_extra,
            disabled_reasoning_effort=dis_effort,
            retry_after_source_header=source_header,
            retry_after_margin_seconds=margin,
        )

    @staticmethod
    def _parse_retry_after(
        block: Any, idx: int
    ) -> tuple[Optional[str], int]:
        if block is None:
            return None, 1
        if not isinstance(block, dict):
            raise ValueError(
                f"llm thinking endpoints[{idx}].retry_after 必须是 dict"
            )
        unknown = set(block.keys()) - _ALLOWED_RETRY_AFTER_KEYS
        if unknown:
            raise ValueError(
                f"llm thinking endpoints[{idx}].retry_after 含未知键: "
                f"{sorted(unknown)}"
            )
        source = block.get("source_header")
        if not isinstance(source, str) or not source.strip():
            raise ValueError(
                f"llm thinking endpoints[{idx}].retry_after.source_header "
                "必须是非空 str"
            )
        margin = block.get("margin_seconds", 1)
        if type(margin) is not int or margin < 0:
            raise ValueError(
                f"llm thinking endpoints[{idx}].retry_after.margin_seconds "
                "必须是非负 int"
            )
        return source.strip(), margin

    @staticmethod
    def _parse_branch(
        branch: dict[str, Any], idx: int, name: str
    ) -> tuple[dict[str, Any], Optional[str]]:
        unknown = set(branch.keys()) - _ALLOWED_BRANCH_KEYS
        if unknown:
            raise ValueError(
                f"llm thinking endpoints[{idx}].{name} 含未知键: {sorted(unknown)}"
            )
        extra = branch.get("extra_body", {})
        if extra is None:
            extra = {}
        if not isinstance(extra, dict):
            raise ValueError(
                f"llm thinking endpoints[{idx}].{name}.extra_body 必须是 dict"
            )
        effort = branch.get("reasoning_effort", None)
        if effort is not None and not isinstance(effort, str):
            raise ValueError(
                f"llm thinking endpoints[{idx}].{name}.reasoning_effort "
                "必须是 str 或 null"
            )
        return dict(extra), effort


_loader_singleton: Optional[EndpointThinkingConfigLoader] = None


def get_endpoint_thinking_config(
    *, reload: bool = False
) -> EndpointThinkingConfigLoader:
    """进程级单例；首次（或 reload）加载，失败即抛。"""
    global _loader_singleton
    if _loader_singleton is None or reload:
        loader = EndpointThinkingConfigLoader()
        loader.load()
        _loader_singleton = loader
    return _loader_singleton


def reset_endpoint_thinking_config_for_tests() -> None:
    """测试用：清空单例。"""
    global _loader_singleton
    _loader_singleton = None
