"""endpoint_retry_after.py 单测 + Retrier 集成（设计 88）。"""
from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from httpx import Headers, Request, Response
from openai import APIStatusError

from langchain_agentx.loop.model.retry_policy import (
    RetryDelayPolicy,
    parse_retry_after_seconds,
)

from back_end.model.endpoint_retry_after import (
    RetryAfterHeaderNormalizer,
    compute_retry_after_seconds,
)
from back_end.model.endpoint_thinking_config import (
    EndpointThinkingConfigLoader,
    reset_endpoint_thinking_config_for_tests,
)


def _write_yaml(content: str) -> Path:
    import os

    fd, path = tempfile.mkstemp(suffix=".yaml")
    os.close(fd)
    p = Path(path)
    p.write_text(content, encoding="utf-8")
    return p


_YAML = """
endpoints:
  - base_url_prefix: "https://nebulacoder-maas.zte.com.cn/v1"
    enabled: {extra_body: {}}
    disabled: {extra_body: {}}
    retry_after:
      source_header: "x-tokenratelimit-reset"
      margin_seconds: 1
"""


def _openai_429(*, headers: dict[str, str]) -> APIStatusError:
    req = Request(
        "POST", "https://nebulacoder-maas.zte.com.cn/v1/chat/completions"
    )
    resp = Response(429, request=req, headers=Headers(headers))
    return APIStatusError("rate limited", response=resp, body=None)


class TestComputeRetryAfterSeconds(unittest.TestCase):
    def test_formula_table(self):
        self.assertEqual(compute_retry_after_seconds(3, margin_seconds=1), 5)
        self.assertEqual(compute_retry_after_seconds(7, margin_seconds=1), 11)
        self.assertEqual(compute_retry_after_seconds(13, margin_seconds=1), 19)


class TestRetryAfterHeaderNormalizer(unittest.TestCase):
    def setUp(self) -> None:
        reset_endpoint_thinking_config_for_tests()
        self._yaml = _write_yaml(_YAML)
        self.addCleanup(self._yaml.unlink, missing_ok=True)
        loader = EndpointThinkingConfigLoader(self._yaml)
        loader.load()
        import back_end.model.endpoint_thinking_config as mod

        mod._loader_singleton = loader
        self._base = "https://nebulacoder-maas.zte.com.cn/v1"

    def tearDown(self) -> None:
        reset_endpoint_thinking_config_for_tests()

    def test_hit_writes_compensated_retry_after(self):
        exc = _openai_429(headers={"x-tokenratelimit-reset": "7"})
        self.assertFalse(hasattr(exc, "headers"))
        out = RetryAfterHeaderNormalizer(self._base).normalize(exc)
        self.assertIs(out, exc)
        self.assertEqual(exc.response.headers.get("retry-after"), "11")
        self.assertEqual(parse_retry_after_seconds(exc), 11)

    def test_existing_standard_header_not_overwritten(self):
        exc = _openai_429(
            headers={
                "x-tokenratelimit-reset": "7",
                "retry-after": "13",
            }
        )
        RetryAfterHeaderNormalizer(self._base).normalize(exc)
        self.assertEqual(exc.response.headers.get("retry-after"), "13")

    def test_unconfigured_endpoint_untouched(self):
        exc = _openai_429(headers={"x-tokenratelimit-reset": "7"})
        RetryAfterHeaderNormalizer("http://10.55.87.68:31405/v1").normalize(exc)
        self.assertIsNone(exc.response.headers.get("retry-after"))

    def test_missing_private_header_untouched(self):
        exc = _openai_429(headers={"x-other": "1"})
        RetryAfterHeaderNormalizer(self._base).normalize(exc)
        self.assertIsNone(exc.response.headers.get("retry-after"))

    def test_preserves_other_response_headers(self):
        exc = _openai_429(
            headers={
                "x-tokenratelimit-reset": "7",
                "x-should-retry": "true",
            }
        )
        RetryAfterHeaderNormalizer(self._base).normalize(exc)
        self.assertEqual(exc.response.headers.get("x-should-retry"), "true")
        self.assertEqual(exc.response.headers.get("retry-after"), "11")

    def test_immutable_headers_copy_fallback(self):
        class FrozenHeaders(dict):
            def __setitem__(self, key, value):  # noqa: ANN001
                raise TypeError("immutable")

        response = SimpleNamespace(
            headers=FrozenHeaders({"x-tokenratelimit-reset": "7"})
        )
        exc = SimpleNamespace(response=response)
        RetryAfterHeaderNormalizer(self._base).normalize(exc)  # type: ignore[arg-type]
        self.assertEqual(response.headers.get("retry-after"), "11")
        self.assertEqual(
            response.headers.get("x-tokenratelimit-reset"), "7"
        )


class TestRetryAfterRetrierIntegration(unittest.TestCase):
    """真实 APIStatusError 形 + RetryDelayPolicy；断言 delay ≥ reset。"""

    def setUp(self) -> None:
        reset_endpoint_thinking_config_for_tests()
        self._yaml = _write_yaml(_YAML)
        self.addCleanup(self._yaml.unlink, missing_ok=True)
        loader = EndpointThinkingConfigLoader(self._yaml)
        loader.load()
        import back_end.model.endpoint_thinking_config as mod

        mod._loader_singleton = loader
        self._base = "https://nebulacoder-maas.zte.com.cn/v1"

    def tearDown(self) -> None:
        reset_endpoint_thinking_config_for_tests()

    def _delays_for_reset(self, reset: int, *, normalize: bool) -> list[float]:
        policy = RetryDelayPolicy(
            initial_delay=2.0,
            backoff_factor=2.0,
            max_delay=15.0,
            jitter=False,
            jitter_retry_after=True,
            retry_after_as_floor=True,
        )
        delays: list[float] = []
        for attempt in range(3):
            exc = _openai_429(
                headers={"x-tokenratelimit-reset": str(reset)}
            )
            if normalize:
                RetryAfterHeaderNormalizer(self._base).normalize(exc)
            random.seed(42 + attempt)
            delays.append(
                policy.compute_delay_seconds(attempt=attempt, exc=exc)
            )
        return delays

    def test_normalized_delays_not_before_reset(self):
        for reset in (3, 7, 13):
            delays = self._delays_for_reset(reset, normalize=True)
            for d in delays:
                self.assertGreaterEqual(
                    d, reset, msg=f"reset={reset} delays={delays}"
                )

    def test_without_normalize_uses_exponential_backoff(self):
        delays = self._delays_for_reset(7, normalize=False)
        # jitter_retry_after 无头 → 纯退避；jitter=False → 精确 2/4/8
        self.assertEqual(delays, [2.0, 4.0, 8.0])


if __name__ == "__main__":
    unittest.main()
