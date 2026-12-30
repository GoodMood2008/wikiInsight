"""
test_credential_database.py — 凭据入库、加密、不回传明文。
"""
from __future__ import annotations

from pathlib import Path

from back_end.wikiinsight.credential_database import CredentialDatabase


class TestCredentialDatabase:
    def test_save_and_load_roundtrip(self, tmp_path: Path) -> None:
        db = CredentialDatabase(str(tmp_path / "credentials.db"))
        db.save("u1001", "secret-pass")
        assert db.load_password("u1001") == "secret-pass"
        assert db.has_credentials("u1001") is True

    def test_password_is_encrypted_on_disk(self, tmp_path: Path) -> None:
        path = tmp_path / "credentials.db"
        db = CredentialDatabase(str(path))
        db.save("u1001", "secret-pass")
        raw = path.read_bytes()
        assert b"secret-pass" not in raw

    def test_missing_user_returns_none(self, tmp_path: Path) -> None:
        db = CredentialDatabase(str(tmp_path / "credentials.db"))
        assert db.load_password("nobody") is None
        assert db.has_credentials("nobody") is False

    def test_overwrite_password(self, tmp_path: Path) -> None:
        db = CredentialDatabase(str(tmp_path / "credentials.db"))
        db.save("u1001", "old")
        db.save("u1001", "new")
        assert db.load_password("u1001") == "new"
