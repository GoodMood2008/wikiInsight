"""
test_credential_store.py — CredentialStore 往返 / 路径解耦 / 穿越防护。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from back_end.app.icenter.credential_store import DEFAULT_CRED_ROOT, CredentialStore


class TestCredentialStoreRoundTrip:
    def test_save_load_password(self, tmp_path: Path) -> None:
        store = CredentialStore(root=tmp_path)
        store.save("u1001", "secret-pass")
        assert store.load_password("u1001") == "secret-pass"
        raw = json.loads((tmp_path / "u1001_private.json").read_text(encoding="utf-8"))
        assert raw["work_id"] == "u1001"
        assert raw["private"] != "secret-pass"
        assert "secret-pass" not in raw["private"]

    def test_load_missing_returns_none(self, tmp_path: Path) -> None:
        store = CredentialStore(root=tmp_path)
        assert store.load_password("nobody") is None

    def test_delete_idempotent(self, tmp_path: Path) -> None:
        store = CredentialStore(root=tmp_path)
        store.save("u1", "p")
        store.delete("u1")
        store.delete("u1")
        assert store.load_password("u1") is None


class TestCredentialStorePathSafety:
    def test_default_root_not_under_ops_agent(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("WIKI_INSIGHT_CRED_ROOT", raising=False)
        store = CredentialStore()
        assert store.root == DEFAULT_CRED_ROOT
        assert ".wiki_insight" not in str(store.root)

    def test_env_override(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_CRED_ROOT", str(tmp_path / "cred"))
        store = CredentialStore()
        assert store.root == tmp_path / "cred"
        store.save("u2", "pw")
        assert store.load_password("u2") == "pw"

    def test_reject_ops_agent_root(self, tmp_path: Path) -> None:
        bad = tmp_path / ".wiki_insight" / "private"
        bad.mkdir(parents=True)
        with pytest.raises(ValueError, match=r"\.wiki_insight"):
            CredentialStore(root=bad)

    def test_sanitize_blocks_path_traversal(self, tmp_path: Path) -> None:
        store = CredentialStore(root=tmp_path)
        evil = "../../etc/passwd"
        store.save(evil, "x")
        files = list(tmp_path.iterdir())
        assert len(files) == 1
        # 净化后文件名仍可能含 "."，但必须落在 root 下、不可逃逸
        assert files[0].resolve().parent == tmp_path.resolve()
        assert files[0].resolve().is_relative_to(tmp_path.resolve())
        safe = CredentialStore.sanitize_userid(evil)
        assert "/" not in safe and "\\" not in safe
        assert store.load_password(safe) == "x"
        assert store.load_password(evil) == "x"

    def test_empty_userid_rejected(self, tmp_path: Path) -> None:
        store = CredentialStore(root=tmp_path)
        with pytest.raises(ValueError):
            store.save("@@@", "p")
        with pytest.raises(ValueError):
            store.sanitize_userid("")
