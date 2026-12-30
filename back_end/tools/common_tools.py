"""
通用工具：文本抽取、压缩解压与本机地址。
链路位置：后端工具层，供后续业务模块复用；当前 MVP 无独立业务入口。
"""
import logging
import os
import re
import socket
import zipfile
from typing import Dict, List

from back_end.tools.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

PID_SWITCH = False
ERROR = -1
OK = 0


def normal_content(content_dict: Dict[str, str]) -> str:
    context_parts: List[str] = []
    for file_path, content in content_dict.items():
        header = f"## File Path: {file_path}\n\n"
        context_parts.append(f"{header}{content}")
    return ("\n\n" + "-" * 10 + "\n\n").join(context_parts)




# 将AI生成的java代码抽出
def extract_first_markdown_content(data):
    pattern = r"```markdown(.*?)```"
    return extract_first_content_with_pattern(data, pattern)


# 将AI生成的java代码抽出
def extract_first_java_content(data):
    pattern = r"```java(.*?)```"
    return extract_first_content_with_pattern(data, pattern)

# 将AI生成的yaml代码抽出
def extract_first_yaml_content(data):
    pattern = r"```yaml(.*?)```"
    return extract_first_content_with_pattern(data, pattern)

# 将AI生成的json代码抽出
def extract_first_json_content(data):
    pattern = r"```json(.*?)```"
    return extract_first_content_with_pattern(data, pattern)

def extract_first_content_with_pattern(data, pattern):
    result = re.findall(pattern, data, re.DOTALL)
    if result:
        return result[0].strip()
    return data

def get_host_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception as e:
        print(e)
        s.close()
        return ""

def get_file_names(input_dir, suffix):
    file_names = []
    for file in sorted(os.listdir(input_dir)):
        file_name = re.match(r"(\S+)" + suffix, file).group(1)
        file_names.append(file_name)
    return file_names

def unzip_file(zip_file_path,unzip_path):
    try:
        if os.path.exists(zip_file_path):     
            with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
                # 解压文件到指定目录
                zip_ref.extractall(unzip_path)
    except Exception as e:
        logger.error(f"解压缩文件 {zip_file_path} 失败:\n {repr(e)}")

def zip_dir(path, zip_name):
    try:
        if os.path.exists(path): 
            # 创建一个zipfile对象，第一个参数是要创建的zip文件的名称
            with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zip_ref:
                # 遍历目录下的所有文件和子目录
                for root, dirs, files in os.walk(path):
                    for file in files:
                        # 将文件添加到zip文件中
                        zip_ref.write(os.path.join(root, file))
                    
    except Exception as e:
        logger.error(f"压缩文件夹 {path} 失败:\n {repr(e)}")

