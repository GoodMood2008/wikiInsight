#!/usr/bin/env python3
"""WikiInsight MVP 边界检查。"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

FORBIDDEN_DIRS = (
    "back_end/wiki",
    "back_end/icenter_wiki",
    "back_end/component_tree",
    "back_end/extractor",
    "back_end/codebase_scan",
    "front_end/src/app/wiki",
    "front_end/src/components/workflow",
)

SCAN_GLOBS = (
    "back_end/**/*.py",
    "front_end/src/**/*.{ts,tsx,js,json}",
    "front_end/next.config.ts",
    "scripts/*.sh",
    "*.sh",
    "Dockerfile",
    "docker-compose.yml",
)

FORBIDDEN_TEXT = (
    "prefix=\"/ops\"",
    "prefix='/ops'",
    "/ops/health",
    "localhost:9100",
    "localhost:3002",
    ".ops_agent",
)


@dataclass
class Report:
    issues: list[dict[str, str]] = field(default_factory=list)
    passed: list[str] = field(default_factory=list)

    def add(self, title: str, path: str, detail: str) -> None:
        self.issues.append({"title": title, "path": path, "detail": detail})

    def ok(self, msg: str) -> None:
        self.passed.append(msg)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""


def iter_scan_files() -> list[Path]:
    files: list[Path] = []
    for pattern in (
        "back_end/**/*.py",
        "front_end/src/**/*.ts",
        "front_end/src/**/*.tsx",
        "front_end/src/**/*.json",
        "scripts/*.sh",
        "*.sh",
    ):
        files.extend(ROOT.glob(pattern))
    for name in ("Dockerfile", "docker-compose.yml", "front_end/next.config.ts", "front_end/package.json"):
        p = ROOT / name
        if p.exists():
            files.append(p)
    return files


def check(rpt: Report) -> None:
    main_py = read(ROOT / "back_end/app/main.py")
    if 'port: int = 9300' in main_py or "port=9300" in main_py:
        rpt.ok("backend default port 9300")
    else:
        rpt.add("后端默认端口不是 9300", "back_end/app/main.py", "run_server 应使用 9300")

    health = read(ROOT / "back_end/app/routers/health.py")
    main_text = main_py
    if '/wikiinsight' in main_text and "health" in main_text:
        rpt.ok("health mounted under /wikiinsight")
    else:
        rpt.add("健康检查前缀不是 /wikiinsight", "back_end/app/main.py", "应挂载 /wikiinsight/health")

    pkg = read(ROOT / "front_end/package.json")
    if '"dev": "next dev --port 3005"' in pkg:
        rpt.ok("frontend dev port 3005")
    else:
        rpt.add("前端开发端口不是 3005", "front_end/package.json", "dev 脚本应为 next dev --port 3005")

    next_cfg = read(ROOT / "front_end/next.config.ts")
    if "/wikiinsight/:path*" in next_cfg and "9300" in next_cfg:
        rpt.ok("frontend rewrites /wikiinsight to 9300")
    else:
        rpt.add("前端代理未指向 /wikiinsight:9300", "front_end/next.config.ts", "rewrites 需代理 /wikiinsight 到 9300")

    compose = read(ROOT / "docker-compose.yml")
    if "wikiinsight:V1.0" in compose and '"9300:9300"' in compose and '"3005:3005"' in compose:
        rpt.ok("compose image and ports")
    else:
        rpt.add("compose 镜像名或端口不正确", "docker-compose.yml", "应为 wikiinsight:V1.0，端口 9300/3005")
    if ".wiki_insight:/app/.wiki_insight" in compose:
        rpt.ok("compose mounts .wiki_insight")
    else:
        rpt.add("compose 未挂载 .wiki_insight", "docker-compose.yml", "数据目录应为 $HOME/.wiki_insight")

    dockerfile = read(ROOT / "Dockerfile")
    if 'ARG ARTIFACTORY_API_KEY=""' in dockerfile:
        rpt.ok("Dockerfile artifactory key is build-arg only")
    else:
        rpt.add("Dockerfile 密钥参数不正确", "Dockerfile", "ARTIFACTORY_API_KEY 默认值应为空")
    if "EXPOSE 9300 3005" in dockerfile:
        rpt.ok("Dockerfile exposes 9300/3005")
    else:
        rpt.add("Dockerfile 暴露端口不正确", "Dockerfile", "应 EXPOSE 9300 3005")

    settings = read(ROOT / "back_end/config/settings.py")
    if 'DATA_ROOT = ".wiki_insight"' in settings:
        rpt.ok("settings data root .wiki_insight")
    else:
        rpt.add("数据根目录不是 .wiki_insight", "back_end/config/settings.py", "DATA_ROOT 应为 .wiki_insight")

    for rel in FORBIDDEN_DIRS:
        if (ROOT / rel).exists():
            rpt.add("存在已删除业务目录", rel, "当前 MVP 不应保留该目录")
        else:
            rpt.ok(f"absent {rel}")

    for path in iter_scan_files():
        text = read(path)
        rel = str(path.relative_to(ROOT))
        if path.name.startswith("test_") or path.name.endswith("_test.py"):
            continue
        for needle in FORBIDDEN_TEXT:
            if needle in text:
                rpt.add("源码残留旧工程痕迹", rel, f"发现 {needle}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    rpt = Report()
    check(rpt)
    if args.json:
        print(json.dumps({"issues": rpt.issues, "passed": rpt.passed}, ensure_ascii=False, indent=2))
    else:
        print("## WikiInsight 质量检查")
        if args.verbose:
            for item in rpt.passed:
                print(f"- 通过: {item}")
        if rpt.issues:
            print(f"发现问题 {len(rpt.issues)} 项")
            for issue in rpt.issues:
                print(f"- {issue['title']}: {issue['path']} — {issue['detail']}")
        else:
            print("结论: 全部通过")
    return 1 if rpt.issues else 0


if __name__ == "__main__":
    sys.exit(main())
