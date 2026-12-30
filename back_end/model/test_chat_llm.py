"""test_chat_llm.py — get_chat_llm / 采样 extra_body（设计 87 §05b）。"""
import unittest
from unittest.mock import MagicMock, patch

from back_end.model.chat_llm import (
    chat_llm_default_headers,
    chat_llm_extra_body,
)


class TestChatLlm(unittest.TestCase):
    def test_extra_body_empty_no_repetition_penalty(self):
        body = chat_llm_extra_body()
        self.assertEqual(body, {})
        self.assertNotIn("repetition_penalty", body)

    def test_default_headers_from_uac_app_id_env(self):
        with patch.dict("os.environ", {}, clear=False):
            import os

            os.environ.pop("UAC_APP_ID", None)
            self.assertIsNone(chat_llm_default_headers())
            os.environ["UAC_APP_ID"] = " 229430388597 "
            self.assertEqual(
                chat_llm_default_headers(),
                {"X-UAC-APP-ID": "229430388597"},
            )
            os.environ.pop("UAC_APP_ID", None)

    def test_test_chat_llm_success_mock(self):
        import importlib

        chat_llm = importlib.import_module("back_end.model.chat_llm")

        class _DummyResp:
            def __init__(self, content: str):
                self.content = content

        class _DummyLLM:
            last_kwargs = None

            def __init__(self, *args, **kwargs):
                type(self).last_kwargs = kwargs

            def invoke(self, messages):
                return _DummyResp("ok")

        with patch.object(chat_llm, "get_chat_llm_config_manager") as mock_get_mgr, patch.object(
            chat_llm, "EndpointThinkingChatOpenAI", _DummyLLM
        ):
            mock_mgr = mock_get_mgr.return_value
            mock_mgr.get_model_config.return_value = {
                "model_name": "gpt-4",
                "open_api_key": "sk-test",
                "base_url": "https://api.example.com",
                "scope": "private",
                "user_id": "u1",
                "name": "m1",
                "thinking_enabled": 1,
            }

            ok, detail = chat_llm.test_chat_llm(user_id="u1", model_name_alpha="m1", timeout=1)
            self.assertTrue(ok)
            self.assertIn("测试成功", detail)
            self.assertEqual(_DummyLLM.last_kwargs.get("extra_body"), {})
            self.assertIs(_DummyLLM.last_kwargs.get("stream_usage"), True)
            self.assertTrue(_DummyLLM.last_kwargs.get("thinking_enabled"))

    def test_get_chat_llm_passes_extra_body_and_thinking(self):
        import importlib

        chat_llm = importlib.import_module("back_end.model.chat_llm")

        class _DummyLLM:
            last_kwargs = None

            def __init__(self, *args, **kwargs):
                type(self).last_kwargs = kwargs

        with patch.object(chat_llm, "get_current_user_id", return_value="u1"), patch.object(
            chat_llm, "get_chat_llm_config_manager"
        ) as mock_get_mgr, patch.object(
            chat_llm, "EndpointThinkingChatOpenAI", _DummyLLM
        ), patch.object(chat_llm, "ModelProfileRegistry") as mock_reg:
            mock_mgr = mock_get_mgr.return_value
            mock_mgr.list_user_models.return_value = MagicMock(
                default_model_name_alpha="m1"
            )
            mock_mgr.get_model_config.return_value = {
                "model_name": "gpt-4",
                "open_api_key": "sk-test",
                "base_url": "https://api.example.com",
                "use_proxy": 0,
                "thinking_enabled": 0,
            }
            profile = MagicMock()
            profile.default_temperature = 0.7
            profile.max_output_tokens = 32000
            profile.default_top_p = None
            mock_reg.return_value.get.return_value = profile
            mock_reg.from_files.return_value.get.return_value = profile

            chat_llm.get_chat_llm()
            self.assertEqual(_DummyLLM.last_kwargs.get("extra_body"), {})
            self.assertIs(_DummyLLM.last_kwargs.get("stream_usage"), True)
            self.assertIs(_DummyLLM.last_kwargs.get("top_p"), None)
            self.assertFalse(_DummyLLM.last_kwargs.get("thinking_enabled"))
            self.assertNotIn("frequency_penalty", _DummyLLM.last_kwargs)
            self.assertNotIn("repetition_penalty", _DummyLLM.last_kwargs.get("extra_body") or {})


if __name__ == "__main__":
    unittest.main()
