"""endpoint_thinking_config.py 单测：fail-fast / 规范化 / 最长前缀。"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from back_end.model.endpoint_thinking_config import (
    EndpointThinkingConfigLoader,
    get_endpoint_thinking_config,
    reset_endpoint_thinking_config_for_tests,
)


def _write_yaml(content: str) -> Path:
    fd, path = tempfile.mkstemp(suffix=".yaml")
    import os

    os.close(fd)
    p = Path(path)
    p.write_text(content, encoding="utf-8")
    return p


class TestEndpointThinkingConfigLoader(unittest.TestCase):
    def tearDown(self) -> None:
        reset_endpoint_thinking_config_for_tests()

    def test_load_valid_and_empty_endpoints(self):
        path = _write_yaml("endpoints: []\n")
        self.addCleanup(path.unlink, missing_ok=True)
        loader = EndpointThinkingConfigLoader(path)
        rules = loader.load()
        self.assertEqual(rules, [])

    def test_load_missing_file(self):
        loader = EndpointThinkingConfigLoader("/tmp/does-not-exist-thinking.yaml")
        with self.assertRaises(FileNotFoundError):
            loader.load()

    def test_load_invalid_yaml(self):
        path = _write_yaml(":\n  - bad\n")
        self.addCleanup(path.unlink, missing_ok=True)
        loader = EndpointThinkingConfigLoader(path)
        with self.assertRaises(ValueError):
            loader.load()

    def test_load_missing_enabled(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    disabled:
      extra_body: {}
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(ValueError):
            EndpointThinkingConfigLoader(path).load()

    def test_load_unknown_key(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled:
      extra_body: {}
      foo: 1
    disabled:
      extra_body: {}
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(ValueError):
            EndpointThinkingConfigLoader(path).load()

    def test_load_duplicate_prefix(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
  - base_url_prefix: "https://X/v1/"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(ValueError):
            EndpointThinkingConfigLoader(path).load()

    def test_normalize_and_match_boundaries(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://Host.Example/v1"
    enabled:
      extra_body:
        chat_template_kwargs: {enable_thinking: true}
      reasoning_effort: "xhigh"
    disabled:
      extra_body:
        chat_template_kwargs: {enable_thinking: false}
  - base_url_prefix: "https://host.example/v1/nested"
    enabled: {extra_body: {k: 1}}
    disabled: {extra_body: {}}
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        loader = EndpointThinkingConfigLoader(path)
        loader.load()

        # /v1 不匹配 /v10
        self.assertIsNone(loader.match("https://host.example/v10"))
        # 尾斜杠 / 大小写
        hit = loader.match("https://HOST.example/v1/")
        self.assertIsNotNone(hit)
        self.assertEqual(hit.enabled_reasoning_effort, "xhigh")
        # 最长前缀
        nested = loader.match("https://host.example/v1/nested/extra")
        self.assertIsNotNone(nested)
        self.assertEqual(nested.enabled_extra_body.get("k"), 1)

    def test_default_repo_yaml_loads(self):
        reset_endpoint_thinking_config_for_tests()
        cfg = get_endpoint_thinking_config(reload=True)
        self.assertGreaterEqual(len(cfg.rules), 1)
        rule = cfg.match("https://nebulacoder-maas.zte.com.cn/v1")
        self.assertIsNotNone(rule)
        self.assertEqual(rule.enabled_reasoning_effort, "xhigh")
        # 设计 88：nebula 须配 retry_after
        self.assertEqual(rule.retry_after_source_header, "x-tokenratelimit-reset")
        self.assertEqual(rule.retry_after_margin_seconds, 1)

    def test_retry_after_block_parsed(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
    retry_after:
      source_header: "x-tokenratelimit-reset"
      margin_seconds: 2
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        rule = EndpointThinkingConfigLoader(path).load()[0]
        self.assertEqual(rule.retry_after_source_header, "x-tokenratelimit-reset")
        self.assertEqual(rule.retry_after_margin_seconds, 2)

    def test_retry_after_omitted_fields_empty(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        rule = EndpointThinkingConfigLoader(path).load()[0]
        self.assertIsNone(rule.retry_after_source_header)
        self.assertEqual(rule.retry_after_margin_seconds, 1)

    def test_retry_after_empty_source_header_fail_fast(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
    retry_after:
      source_header: "  "
      margin_seconds: 1
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(ValueError):
            EndpointThinkingConfigLoader(path).load()

    def test_retry_after_negative_margin_fail_fast(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
    retry_after:
      source_header: "x-tokenratelimit-reset"
      margin_seconds: -1
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(ValueError):
            EndpointThinkingConfigLoader(path).load()

    def test_retry_after_unknown_key_fail_fast(self):
        path = _write_yaml(
            """
endpoints:
  - base_url_prefix: "https://x/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
    retry_after:
      source_header: "x-tokenratelimit-reset"
      margin_seconds: 1
      foo: 1
"""
        )
        self.addCleanup(path.unlink, missing_ok=True)
        with self.assertRaises(ValueError):
            EndpointThinkingConfigLoader(path).load()


if __name__ == "__main__":
    unittest.main()
