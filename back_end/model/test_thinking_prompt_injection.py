"""PromptConfig thinking 注入门禁（设计 87 D87-9 / A10）。"""
from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from langchain_agentx.loop.config.loop_config import AgentLoopConfig, PromptConfig

from back_end.model.endpoint_thinking_chat_openai import apply_llm_thinking_to_config


class TestThinkingPromptInjection(unittest.TestCase):
    def test_apply_helper_factory_style(self):
        """模拟 ask factory：thinking_enabled=False → PromptConfig False。"""
        llm = MagicMock()
        llm.thinking_enabled = False
        cfg = AgentLoopConfig(
            prompt=PromptConfig(
                system="sys",
                thinking_generation_enabled=bool(
                    getattr(llm, "thinking_enabled", True)
                ),
            )
        )
        self.assertFalse(cfg.prompt.thinking_generation_enabled)

    def test_apply_helper_leaf_style(self):
        """模拟业务侧 apply。"""
        llm = type("L", (), {"thinking_enabled": False})()
        cfg = AgentLoopConfig(prompt=PromptConfig(system="leaf"))
        out = apply_llm_thinking_to_config(cfg, llm)
        self.assertFalse(out.prompt.thinking_generation_enabled)

    def test_fake_llm_defaults_true(self):
        cfg = AgentLoopConfig(
            prompt=PromptConfig(system="x", thinking_generation_enabled=False)
        )
        out = apply_llm_thinking_to_config(cfg, object())
        self.assertTrue(out.prompt.thinking_generation_enabled)


if __name__ == "__main__":
    unittest.main()
