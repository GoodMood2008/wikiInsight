"""test_logging_config.py — 日志路径锚定仓库根，不随 CWD 漂移。"""

from __future__ import annotations

from pathlib import Path


def test_setup_logging_anchors_to_repo_not_cwd(
    tmp_path: Path, monkeypatch
) -> None:
    """进程 cwd 偏离仓库根时，日志仍须锚定仓库根。"""
    page = tmp_path / "nested" / "workdir" / "tmp"
    page.mkdir(parents=True)
    monkeypatch.chdir(page)
    monkeypatch.delenv("LOG_FILE_PATH", raising=False)

    from back_end.tools import logging_config

    logging_config.reset_logging_config()
    logging_config.setup_logging(force=True)

    assert not (page / "workspace").exists()
    expected = logging_config.default_application_log_path()
    assert expected.is_file()
    repo_logs = (
        Path(logging_config.__file__).resolve().parents[2]
        / "workspace"
        / "logs"
    )
    assert expected.parent.resolve() == repo_logs.resolve()
