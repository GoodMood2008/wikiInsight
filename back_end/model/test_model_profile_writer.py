"""test_model_profile_writer.py — ModelProfileWriter 单测。"""
import os
import tempfile

import pytest
import yaml

from back_end.model.model_profile_writer import ModelProfileWriter


@pytest.fixture
def tmp_yaml_path(tmp_path):
    return str(tmp_path / "provider" / "model_profiles.yaml")


class TestModelProfileWriter:
    def test_upsert_creates_file(self, tmp_yaml_path):
        writer = ModelProfileWriter(tmp_yaml_path)
        writer.upsert_profile("GLM-5.1", 128000, 8000)

        assert os.path.exists(tmp_yaml_path)
        with open(tmp_yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        profiles = data["profiles"]
        assert len(profiles) == 1
        assert profiles[0]["model_id_prefix"] == "GLM-5.1"
        assert profiles[0]["context_window"] == 128000
        assert profiles[0]["max_output_tokens"] == 8000
        assert "defaults" in data

    def test_upsert_updates_existing(self, tmp_yaml_path):
        writer = ModelProfileWriter(tmp_yaml_path)
        writer.upsert_profile("GLM-5.1", 128000, 8000)
        writer.upsert_profile("GLM-5.1", 204800, 32000)

        with open(tmp_yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        profiles = data["profiles"]
        assert len(profiles) == 1
        assert profiles[0]["context_window"] == 204800
        assert profiles[0]["max_output_tokens"] == 32000

    def test_upsert_adds_new_prefix(self, tmp_yaml_path):
        writer = ModelProfileWriter(tmp_yaml_path)
        writer.upsert_profile("GLM-5.1", 128000, 8000)
        writer.upsert_profile("deepseek-v4-pro", 1048576, 32000)

        with open(tmp_yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        profiles = data["profiles"]
        assert len(profiles) == 2
        by_prefix = {p["model_id_prefix"]: p for p in profiles}
        assert "GLM-5.1" in by_prefix
        assert "deepseek-v4-pro" in by_prefix
        assert by_prefix["GLM-5.1"]["default_top_p"] == 0.5
        assert by_prefix["deepseek-v4-pro"]["default_top_p"] is None

    def test_upsert_clears_existing_deepseek_top_p(self, tmp_yaml_path):
        """已有 DeepSeek 条目 top_p=0.5 时，upsert 应收敛为 null（D87-8）。"""
        os.makedirs(os.path.dirname(tmp_yaml_path), exist_ok=True)
        with open(tmp_yaml_path, "w", encoding="utf-8") as f:
            yaml.dump({
                "profiles": [{
                    "model_id_prefix": "DeepSeek-V4.1-Flash-1214",
                    "context_window": 128000,
                    "max_output_tokens": 8000,
                    "default_top_p": 0.5,
                }],
                "defaults": {},
            }, f)

        writer = ModelProfileWriter(tmp_yaml_path)
        writer.upsert_profile("DeepSeek-V4.1-Flash-1214", 256000, 32000)

        with open(tmp_yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        p = data["profiles"][0]
        assert p["context_window"] == 256000
        assert p["default_top_p"] is None

    def test_upsert_preserves_existing_file(self, tmp_yaml_path):
        writer = ModelProfileWriter(tmp_yaml_path)

        # Pre-create yaml with existing content
        os.makedirs(os.path.dirname(tmp_yaml_path), exist_ok=True)
        with open(tmp_yaml_path, "w", encoding="utf-8") as f:
            yaml.dump({
                "profiles": [{
                    "model_id_prefix": "existing-model",
                    "context_window": 64000,
                    "max_output_tokens": 4096,
                    "provider": "claude",
                    "supports_cache": True,
                    "default_temperature": 1.0,
                    "default_top_p": None,
                }],
                "defaults": {
                    "context_window": 32000,
                    "max_output_tokens": 8192,
                    "provider": "openai",
                    "supports_cache": False,
                },
            }, f)

        writer.upsert_profile("new-model", 256000, 16000)

        with open(tmp_yaml_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        profiles = data["profiles"]
        assert len(profiles) == 2
        # Existing profile preserved
        existing = next(p for p in profiles if p["model_id_prefix"] == "existing-model")
        assert existing["provider"] == "claude"
        assert existing["supports_cache"] is True
        # New profile added
        new = next(p for p in profiles if p["model_id_prefix"] == "new-model")
        assert new["context_window"] == 256000
        assert new["max_output_tokens"] == 16000
