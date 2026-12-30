#!/usr/bin/env python3
"""export_coclaw_auth.py — 用 OPS 本地凭证经 ZTE MCP 换 token，写出 coclaw 环境变量。

链路：CredentialStore（网页登录落盘）→ ICenterLoginService → ZteServiceClient.login(MCP)
      → 写出 coclaw_empno / coclaw_token（供 studio-space-manager 脚本读取）。

用法（仓库根目录）:
  source ~/agent_venv/bin/activate
  python .langchain_agentx/skills/studio-space-manager/scripts/export_coclaw_auth.py \\
      --userid <工号> [--print-exports | --write-env PATH]

安全：默认只写 0600 的 env 文件；--print-exports 会在终端打印 token，慎用。
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path


def _repo_root() -> Path:
    # .../skills/studio-space-manager/scripts/this.py → 仓库根
    return Path(__file__).resolve().parents[4]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--userid", required=True, help="工号（与 OPS 登录 userid 一致）")
    ap.add_argument(
        "--write-env",
        default="",
        help="写入 source 用的 env 文件（默认: /tmp/coclaw_auth.env）",
    )
    ap.add_argument(
        "--print-exports",
        action="store_true",
        help="向 stdout 打印 export 语句（含 token，慎用）",
    )
    args = ap.parse_args()

    root = _repo_root()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    from back_end.app.icenter.credential_store import CredentialStore
    from back_end.app.icenter.icenter_login import ICenterLoginService
    from back_end.app.icenter.icenter_page_client import ICenterImportError

    userid = (args.userid or "").strip()
    store = CredentialStore()
    if not store.load_password(userid):
        print(
            f"错误: CredentialStore 无工号 {userid!r} 的本地密码。"
            f"请先在 OPS Agent 网页登录（/api/auth/login 会加密落盘到 "
            f"{store.root}），或设置 OPS_ICENTER_CRED_ROOT。",
            file=sys.stderr,
        )
        return 2

    async def _login() -> str:
        return await ICenterLoginService(store).resolve_token(userid)

    try:
        token = asyncio.run(_login())
    except ICenterImportError as exc:
        print(f"错误: iCenter MCP 登录失败: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # noqa: BLE001
        print(f"错误: 登录上游异常: {exc}", file=sys.stderr)
        return 4

    token = (token or "").strip()
    if not token:
        print("错误: MCP 返回空 token", file=sys.stderr)
        return 5

    exports = (
        f"export coclaw_empno={userid}\n"
        f"export coclaw_token={token}\n"
        f"export ICENTER_ENV=${{ICENTER_ENV:-prod}}\n"
    )

    env_path = Path(args.write_env or "/tmp/coclaw_auth.env")
    env_path.write_text(exports, encoding="utf-8")
    try:
        os.chmod(env_path, 0o600)
    except OSError:
        pass
    print(f"已写入 {env_path}（0600）。请执行: source {env_path}", file=sys.stderr)

    if args.print_exports:
        sys.stdout.write(exports)
    else:
        # 不回显 token，仅确认长度
        print(
            f"ok userid={userid} token_len={len(token)}",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
