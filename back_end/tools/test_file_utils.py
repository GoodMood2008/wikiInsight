from pathlib import Path


def test_safe_read_yaml_replaces_tabs(tmp_path: Path):
    from back_end.tools.file_utils import safe_read_yaml

    p = tmp_path / "a.yaml"
    p.write_text("a:\t1\n", encoding="utf-8")
    content = safe_read_yaml(p)
    assert "\t" not in content
    assert "a:" in content


def test_safe_write_text_and_read_text(tmp_path: Path):
    from back_end.tools.file_utils import safe_write_text, safe_read_text

    p = tmp_path / "a.txt"
    safe_write_text(p, "hello", encoding="utf-8")
    assert safe_read_text(p) == "hello"


def test_read_yaml_handles_tabs(tmp_path: Path):
    from back_end.tools.file_utils import read_yaml

    p = tmp_path / "b.yaml"
    p.write_text("a:\n\tb: 1\n", encoding="utf-8")
    data = read_yaml(p)
    assert data == {"a": {"b": 1}}

