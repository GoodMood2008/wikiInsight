import chardet
import os
import csv
import shutil
import time
from pathlib import Path
from typing import Union, Any

import yaml
from back_end.tools.logging_config import setup_logging
import logging

setup_logging()
logger = logging.getLogger(__name__)


def safe_read_text(file_path: Union[str, os.PathLike]) -> str:
    """
    安全地读取文件内容，自动检测编码格式
    支持 UTF-8, GBK, GB2312 等常见编码
    """
    encodings_to_try = ['utf-8', 'gbk', 'gb2312', 'latin-1']
    
    # 首先尝试使用 chardet 检测编码
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            if result['encoding'] and result['confidence'] > 0.7:
                detected_encoding = result['encoding']
                try:
                    return raw_data.decode(detected_encoding)
                except (UnicodeDecodeError, LookupError):
                    pass
    except Exception:
        pass
    
    # 如果自动检测失败，按顺序尝试常见编码
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
            
    # 如果所有编码都失败，使用 errors='ignore' 读取
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            print(f"警告: 文件 {file_path} 包含无法解码的字符，已忽略")
            return content
    except Exception as e:
        raise RuntimeError(f"无法读取文件 {file_path}: {e}")


def safe_read_yaml(file_path: Union[str, os.PathLike]) -> str:
    """
    安全地读取 YAML 文件内容，自动修复常见的格式问题
    
    修复内容：
    1. 将 Tab 字符替换为空格（YAML 规范不允许 Tab）
    2. 自动检测编码格式
    
    Args:
        file_path: YAML 文件路径
    
    Returns:
        修复后的 YAML 文件内容
    """
    # 使用 safe_read_text 读取文件内容
    content = safe_read_text(file_path)
    
    # 1. 将 Tab 替换为 2 个空格（YAML 标准缩进）
    if '\t' in content:
        content = content.replace('\t', '  ')
        logger.warning(f"YAML file {file_path} contains tabs, automatically converted to spaces")

    return content

def safe_write_text(file_path: Union[str, os.PathLike], content: str, encoding: str = 'utf-8') -> None:
    """
    原子写入：同目录 tmp + os.replace，避免并发读者读到半截文件。
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{time.time_ns()}.tmp")
    try:
        with open(tmp, "w", encoding=encoding) as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            if tmp.is_file():
                tmp.unlink()
        except OSError:
            pass
        raise


# ---- legacy-compatible helpers (kept for compatibility with common_tools.py) ----
def read_file(file: Union[str, os.PathLike], cwd: Any = None) -> str:
    if cwd:
        file = Path(cwd) / file
    data = ""
    try:
        if os.path.exists(file):
            with open(file, "r", encoding="utf-8", errors="ignore") as f:
                data = f.read()
            if "\xa0" in data:
                data = data.replace("\xa0", " ")
    except Exception as e:
        logger.error(f"read {file} failed:\n {repr(e)}")
    return data


def write_file(file: Union[str, os.PathLike], data: str, cwd: Any = None, style: str = "w") -> None:
    if cwd:
        file = Path(cwd) / file
    try:
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        with open(file, style, encoding="utf-8", errors="ignore") as f:
            f.write(data)
            if style == "a":
                f.write("\n")
        logger.info(f"请查看: {file}")
    except Exception as e:
        logger.error(f"write {file} failed:\n {repr(e)}\ndata:\n{data}")


def read_yaml(file: Union[str, os.PathLike], cwd: Any = None) -> dict:
    if cwd:
        file = Path(cwd) / file
    data: dict = {}
    try:
        if os.path.exists(file):
            content = safe_read_yaml(file)
            data = yaml.safe_load(content) or {}
    except Exception as e:
        logger.error(f"read {file} failed:\n {repr(e)}")
    return data


def write_yaml(file: Union[str, os.PathLike], data: dict, cwd: Any = None) -> None:
    if cwd:
        file = Path(cwd) / file
    try:
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        with open(file, "w", encoding="utf-8", errors="ignore") as f:
            yaml.dump(data, f, sort_keys=False, default_flow_style=False, allow_unicode=True)
    except Exception as e:
        logger.error(f"write {file} failed:\n {repr(e)}\ndata:\n{data}")


def print_yaml(data: dict) -> None:
    print(yaml.dump(data, sort_keys=False, default_flow_style=False, allow_unicode=True))


def copy_file(src_file: Union[str, os.PathLike], dst_file: str, dst_dir: Union[str, os.PathLike]) -> None:
    dst_dir = Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    if os.path.exists(src_file):
        shutil.copy(src_file, dst_dir / dst_file)


def bak_file(src_file: str, src_dir: Union[str, os.PathLike], dst_dir: Union[str, os.PathLike]) -> None:
    timestamp = int(time.time())
    formatted_timestamp = time.strftime("%Y%m%d%H%M%S", time.localtime(timestamp))
    dst_file = f"{formatted_timestamp}_{src_file}"
    src_dir = Path(src_dir)
    dst_dir = Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    if os.path.exists(src_dir / src_file):
        shutil.move(src_dir / src_file, dst_dir / dst_file)


def remove_file(file: Union[str, os.PathLike], cwd: Any = None) -> None:
    if cwd:
        file = Path(cwd) / file
    if os.path.exists(file):
        try:
            os.remove(file)
            logger.info(f"成功删除文件: {file}")
        except Exception as e:
            logger.error(f"删除文件失败: \n{repr(e)}")


def remove_folder(folder: Union[str, os.PathLike]) -> None:
    if os.path.exists(folder):
        try:
            shutil.rmtree(folder)
            logger.info(f"成功删除文件夹: {folder}")
        except Exception as e:
            logger.error(f"删除文件夹失败: \n{repr(e)}")


def read_csv(file: Union[str, os.PathLike], cwd: Any = None) -> list[dict]:
    if cwd:
        file = Path(cwd) / file
    try:
        with open(file, "r", encoding="utf-8") as csvfile:
            reader = csv.reader(csvfile)
            lines = list(reader)
        if not lines:
            return []
        title = lines[0]
        rows = lines[1:]
        return [dict(zip(title, row)) for row in rows]
    except Exception as e:
        logger.error(f"读取csv文件 {file} 失败:\n {repr(e)}")
        return []


def write_csv(file: Union[str, os.PathLike], data: list[dict], cwd: Any = None) -> None:
    if cwd:
        file = Path(cwd) / file
    try:
        if not data:
            write_file(file, "", cwd=None, style="w")
            return
        title = list(data[0].keys())
        csv_data = [title] + [list(item.get(k, "") for k in title) for item in data]
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        with open(file, "w", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerows(csv_data)
        logger.info(f"请查看: {file}")
    except Exception as e:
        logger.error(f"写入csv文件 {file} 失败:\n {repr(e)}\ndata:\n{data}")
