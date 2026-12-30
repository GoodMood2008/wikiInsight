from pathlib import Path


def test_ensure_wiki_insight_persistence_dir_creates_dir(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from back_end.config.settings import (
        ensure_wiki_insight_persistence_dir,
        WIKI_INSIGHT_PERSISTENCE_DIR,
    )

    ensure_wiki_insight_persistence_dir()
    assert (tmp_path / WIKI_INSIGHT_PERSISTENCE_DIR).exists()
