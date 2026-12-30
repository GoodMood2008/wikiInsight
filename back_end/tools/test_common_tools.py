import os
from pathlib import Path


def test_extract_first_content_with_pattern():
    from back_end.tools.common_tools import extract_first_java_content

    s = "aaa\n```java\nclass A {}\n```\nbbb"
    assert extract_first_java_content(s) == "class A {}"


def test_zip_and_unzip(tmp_path: Path):
    from back_end.tools.common_tools import zip_dir, unzip_file

    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("hi", encoding="utf-8")

    zip_path = tmp_path / "out.zip"
    zip_dir(str(src), str(zip_path))

    dst = tmp_path / "dst"
    dst.mkdir()
    unzip_file(str(zip_path), str(dst))

    # common_tools.zip_dir 使用 zip_ref.write(os.path.join(root, file))，会把绝对/相对路径一并写入
    # 因此解压后通常会带上 src 目录层级
    extracted = dst / str(src).lstrip(os.sep) / "a.txt"
    assert extracted.exists()
    assert extracted.read_text(encoding="utf-8") == "hi"

