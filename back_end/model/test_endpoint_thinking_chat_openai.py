"""endpoint_thinking_chat_openai.py 单测：payload 覆盖 / Retry-After 挂载。"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from httpx import Headers, Request, Response
from openai import APIStatusError

from langchain_core.messages import AIMessage, HumanMessage
from langchain_agentx.loop.config.loop_config import AgentLoopConfig, PromptConfig

from back_end.model.endpoint_thinking_chat_openai import (
    EndpointThinkingChatOpenAI,
    apply_llm_thinking_to_config,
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


_NEBULA_YAML = """
endpoints:
  - base_url_prefix: "https://nebulacoder-maas.zte.com.cn/v1"
    enabled:
      extra_body:
        chat_template_kwargs:
          enable_thinking: true
      reasoning_effort: "xhigh"
    disabled:
      extra_body:
        chat_template_kwargs:
          enable_thinking: false
    retry_after:
      source_header: "x-tokenratelimit-reset"
      margin_seconds: 1
"""


def _openai_429() -> APIStatusError:
    req = Request(
        "POST", "https://nebulacoder-maas.zte.com.cn/v1/chat/completions"
    )
    resp = Response(
        429,
        request=req,
        headers=Headers({"x-tokenratelimit-reset": "7"}),
    )
    return APIStatusError("rate limited", response=resp, body=None)


class TestEndpointThinkingChatOpenAI(unittest.TestCase):
    def setUp(self) -> None:
        reset_endpoint_thinking_config_for_tests()
        self._yaml = _write_yaml(_NEBULA_YAML)
        self.addCleanup(self._yaml.unlink, missing_ok=True)
        loader = EndpointThinkingConfigLoader(self._yaml)
        loader.load()
        # 注入为单例
        import back_end.model.endpoint_thinking_config as mod

        mod._loader_singleton = loader

    def tearDown(self) -> None:
        reset_endpoint_thinking_config_for_tests()

    def _llm(self, base_url: str, **kwargs):
        return EndpointThinkingChatOpenAI(
            model="deepseek-v4-flash",
            api_key="sk-test",
            base_url=base_url,
            streaming=False,
            extra_body={"repetition_penalty": 1.15},
            **kwargs,
        )

    def test_hit_enabled_replaces_standard_thinking(self):
        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        payload = llm._get_request_payload(
            [HumanMessage(content="hi")],
            thinking={"type": "enabled"},
            reasoning_effort="high",
        )
        extra = payload.get("extra_body") or {}
        self.assertNotIn("thinking", extra)
        self.assertNotIn("thinking", payload)
        self.assertEqual(
            extra.get("chat_template_kwargs", {}).get("enable_thinking"), True
        )
        self.assertEqual(payload.get("reasoning_effort"), "xhigh")
        # 保留既有非冲突键
        self.assertEqual(extra.get("repetition_penalty"), 1.15)

    def test_hit_disabled(self):
        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        payload = llm._get_request_payload(
            [HumanMessage(content="hi")],
            thinking={"type": "disabled"},
        )
        extra = payload.get("extra_body") or {}
        self.assertEqual(
            extra.get("chat_template_kwargs", {}).get("enable_thinking"), False
        )
        self.assertNotIn("reasoning_effort", payload)
        self.assertNotIn("thinking", extra)

    def test_miss_keeps_sdk_standard(self):
        llm = self._llm("http://10.55.87.68:31405/v1")
        payload = llm._get_request_payload(
            [HumanMessage(content="hi")],
            thinking={"type": "enabled"},
            reasoning_effort="high",
        )
        extra = payload.get("extra_body") or {}
        self.assertEqual(extra.get("thinking"), {"type": "enabled"})
        self.assertEqual(payload.get("reasoning_effort"), "high")

    def test_no_thinking_intent_no_rewrite(self):
        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        payload = llm._get_request_payload([HumanMessage(content="hi")])
        extra = payload.get("extra_body") or {}
        self.assertNotIn("chat_template_kwargs", extra)
        self.assertNotIn("reasoning_effort", payload)

    def test_history_reasoning_content_preserved(self):
        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        history = AIMessage(
            content="prev",
            additional_kwargs={"reasoning_content": "think-prev"},
        )
        payload = llm._get_request_payload(
            [history, HumanMessage(content="next")],
            thinking={"type": "enabled"},
        )
        msgs = payload.get("messages") or []
        self.assertTrue(any(
            isinstance(m, dict) and m.get("reasoning_content") == "think-prev"
            for m in msgs
        ))

    def test_apply_llm_thinking_to_config(self):
        cfg = AgentLoopConfig(prompt=PromptConfig(system="x"))
        llm_off = type("L", (), {"thinking_enabled": False})()
        out = apply_llm_thinking_to_config(cfg, llm_off)
        self.assertFalse(out.prompt.thinking_generation_enabled)

        llm_missing = type("L", (), {})()
        out2 = apply_llm_thinking_to_config(
            AgentLoopConfig(
                prompt=PromptConfig(system="x", thinking_generation_enabled=False)
            ),
            llm_missing,
        )
        # getattr default True → 打开
        self.assertTrue(out2.prompt.thinking_generation_enabled)

    def test_generate_normalizes_retry_after_on_same_exc(self):
        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        boom = _openai_429()

        def _raise(*_a, **_k):
            raise boom

        with patch.object(
            EndpointThinkingChatOpenAI.__mro__[1], "_generate", _raise
        ):
            with self.assertRaises(APIStatusError) as ctx:
                llm._generate([HumanMessage(content="hi")])
        self.assertIs(ctx.exception, boom)
        self.assertEqual(boom.response.headers.get("retry-after"), "11")

    def test_agenerate_normalizes_retry_after_on_same_exc(self):
        import asyncio

        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        boom = _openai_429()

        async def _raise(*_a, **_k):
            raise boom

        async def _run():
            with patch.object(
                EndpointThinkingChatOpenAI.__mro__[1], "_agenerate", _raise
            ):
                with self.assertRaises(APIStatusError) as ctx:
                    await llm._agenerate([HumanMessage(content="hi")])
                self.assertIs(ctx.exception, boom)
                self.assertEqual(
                    boom.response.headers.get("retry-after"), "11"
                )

        asyncio.run(_run())

    def test_astream_normalizes_retry_after_on_same_exc(self):
        import asyncio

        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        boom = _openai_429()

        async def _raise(*_a, **_k):
            raise boom
            yield  # pragma: no cover — make it an async generator

        async def _run():
            with patch.object(
                EndpointThinkingChatOpenAI.__mro__[1], "_astream", _raise
            ):
                with self.assertRaises(APIStatusError) as ctx:
                    async for _ in llm._astream([HumanMessage(content="hi")]):
                        pass
                self.assertIs(ctx.exception, boom)
                self.assertEqual(
                    boom.response.headers.get("retry-after"), "11"
                )

        asyncio.run(_run())

    def test_generate_success_unaffected(self):
        from langchain_core.outputs import ChatGeneration, ChatResult

        llm = self._llm("https://nebulacoder-maas.zte.com.cn/v1")
        ok = ChatResult(
            generations=[ChatGeneration(message=AIMessage(content="ok"))]
        )

        with patch.object(
            EndpointThinkingChatOpenAI.__mro__[1],
            "_generate",
            return_value=ok,
        ):
            out = llm._generate([HumanMessage(content="hi")])
        self.assertIs(out, ok)


if __name__ == "__main__":
    unittest.main()
