#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=================================================================
studio-空间-搜索 (studio-ispace-space-search) - v1.0.0
=================================================================
独立的空间关键词搜索脚本（非交互）。

设计目标：
- 将「按关键词搜索 iCenter 空间」从 space_member_setting.py 中独立出来，
  供不同流程（空间管理、页面搜索、模板创建、转发等）统一复用。
- 非交互：搜索后直接输出结果并退出，不进入 input() 交互选择，
  适配 run_shell_command 等网关/自动化调用场景。

用法：
  python3 space_search.py <关键词>              # 可读表格输出（默认）
  python3 space_search.py --keyword <关键词>    # 同上
  python3 space_search.py --keyword <关键词> --json-output   # 纯 JSON 输出
  python3 space_search.py --keyword <关键词> --size 20       # 指定返回条数（默认10）

依赖：
  - Python 3.6+
  - requests
  - 环境变量：coclaw_empno / coclaw_token（由 Co-Claw 服务注入），coclaw_env 切换环境

作者：Co-Claw Team
创建：2026-10-27
"""

import os
import sys
import json
import re
import requests
import argparse

from system_param import (
    build_icenter_api_url,
    get_user_and_token,
)
from _platform_utils import configure_stdio_utf8


# iCenter 空间搜索 API
SPACE_SEARCH_API = build_icenter_api_url(
    "/zte-icenter-search-bff/zte-icenter-search-api/search"
)

# 默认返回条数
DEFAULT_SIZE = 10


def clean_html_tags(text: str) -> str:
    """清理 HTML 标签（与 studio-space-search 技能实现一致）"""
    if not text:
        return ""
    text = text.replace('<em class="search-highlight">', "").replace("</em>", "")
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def search_spaces(keyword: str, size: int = DEFAULT_SIZE) -> list:
    """
    按关键词搜索 iCenter 空间

    Args:
        keyword: 空间名称关键词
        size: 返回条数（默认10）

    Returns:
        list: 空间列表，每个空间包含 id, name, url
    """
    emp_no, token = get_user_and_token(strict=False)
    emp_no = (emp_no or "").strip()
    token = (token or "").strip()

    if not emp_no or not token:
        raise ValueError(
            "未找到认证信息，请确保环境变量 coclaw_empno 和 coclaw_token 已设置，如仍报错请重启 Co-Claw 服务后重试"
        )

    headers = {
        "X-Auth-Value": token,
        "X-Emp-No": emp_no,
        "X-Lang-Id": "zh_CN",
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
    }

    request_body = {
        "keyword": keyword,
        "app": "space",
        "searchFilters": {},
        "page": 1,
        "size": size,
        "correctKeyword": True,
        "keywordCorrected": False,
        "domain": "universal",
        "isDeepThinking": True,
    }

    try:
        response = requests.post(
            SPACE_SEARCH_API, headers=headers, json=request_body, timeout=30
        )
        response.raise_for_status()

        result = response.json()

        # 检查返回状态
        code_info = result.get("code", {})
        if code_info.get("code") != "0000":
            error_msg = code_info.get("msg", "未知错误")
            raise Exception(f"搜索空间失败: {error_msg}")

        # 提取空间列表
        rows = result.get("bo", {}).get("rows", [])
        spaces = []

        for row in rows:
            title = clean_html_tags(row.get("title", ""))
            space_id = row.get("extraFields", {}).get("spaceId", "")

            spaces.append(
                {
                    "id": space_id,
                    "name": title,
                    "url": f"https://i.zte.com.cn/index/ispace/#/space/{space_id}",
                }
            )

        return spaces

    except requests.exceptions.RequestException as e:
        raise Exception(f"请求失败: {str(e)}")
    except json.JSONDecodeError as e:
        raise Exception(f"JSON 解析错误: {str(e)}")
    except Exception as e:
        raise Exception(f"搜索空间失败: {str(e)}")


def format_space_table(spaces: list) -> str:
    """格式化空间列表为表格形式"""
    if not spaces:
        return "未找到相关空间，可能是空间不存在或当前账号无访问权限，请确认空间名称或权限后重试。"

    headers = ["编号", "空间名称", "空间地址"]
    rows = []

    for i, space in enumerate(spaces, 1):
        rows.append([str(i), space.get("name", ""), space.get("url", "")])

    # 计算每列最大宽度
    col_widths = []
    for col_idx in range(len(headers)):
        max_width = len(headers[col_idx])
        for row in rows:
            cell_length = len(str(row[col_idx]))
            if cell_length > max_width:
                max_width = cell_length
        col_widths.append(max_width + 2)

    # 构建表格
    separator_start = "┌"
    for width in col_widths:
        separator_start += "─" * width + "┬"
    separator_start = separator_start[:-1] + "┐"

    header_line = "│"
    for i, header in enumerate(headers):
        header_line += f" {header.ljust(col_widths[i] - 1)} │"

    separator = "├"
    for width in col_widths:
        separator += "─" * width + "┤"

    separator_end = "└"
    for width in col_widths:
        separator_end += "─" * width + "┴"
    separator_end = separator_end[:-1] + "┘"

    data_lines = []
    for row in rows:
        line = "│"
        for i, cell in enumerate(row):
            line += f" {str(cell).ljust(col_widths[i] - 1)} │"
        data_lines.append(line)

    table = f"{separator_start}\n{header_line}\n{separator}\n"
    for line in data_lines:
        table += f"{line}\n"
    table += separator_end

    return table


def main() -> int:
    configure_stdio_utf8()

    parser = argparse.ArgumentParser(
        description="按关键词搜索 iCenter 空间（非交互）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "keyword_pos", nargs="?", help="空间名称关键词（位置参数）"
    )
    parser.add_argument("--keyword", help="空间名称关键词（推荐）")
    parser.add_argument(
        "--json-output",
        action="store_true",
        help="输出 JSON 格式结果（便于结构化解析）",
    )
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE, help="返回条数（默认10）")

    args = parser.parse_args()

    keyword = args.keyword or args.keyword_pos
    if not keyword:
        parser.print_help()
        return 1

    try:
        spaces = search_spaces(keyword, size=args.size)

        if not spaces:
            print(
                f"❌ 未找到包含「{keyword}」的空间，可能是空间不存在或当前账号无访问权限，请确认空间名称或权限后重试。"
            )
            return 0

        if args.json_output:
            print(
                json.dumps(
                    {
                        "status": "success",
                        "keyword": keyword,
                        "total": len(spaces),
                        "spaces": spaces,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            print(f"🔍 找到 {len(spaces)} 个匹配的空间：")
            print(format_space_table(spaces))

        return 0

    except ValueError as e:
        print(f"❌ 配置错误: {str(e)}")
        return 1
    except requests.exceptions.RequestException as e:
        print(f"❌ 网络请求错误: {str(e)}")
        return 1
    except json.JSONDecodeError as e:
        print(f"❌ JSON 解析错误: {str(e)}")
        return 1
    except Exception as e:
        print(f"❌ 错误: {str(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
