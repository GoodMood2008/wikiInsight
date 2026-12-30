# Git Commit Skill — WikiInsight 快速参考

## 一键命令（仓库根目录）

```bash
# 提交（LF 校验 + 行尾规范化）
.claude/skills/git-commit/scripts/git-commit.sh "feat: your commit message"

# 检查仓库 LF 合规
.claude/skills/git-commit/scripts/verify-lf.sh
```

## 一次性设置

```bash
git config core.autocrlf false
git config --global core.autocrlf false   # 可选，全局
source ~/agent_venv/bin/activate        # 后端测试
```

## 验证矩阵

| 改了什么 | 跑什么 |
|----------|--------|
| 仅 `docs/**`、`.claude/skills/**`、入口说明 | 跳过产品测试；做 LF / skill 结构检查 |
| `back_end/**` | `pytest back_end/ -v` |
| `front_end/**` | `cd front_end && npm run lint && npm test && npm run build` |
| 全栈 | 上两项 |
| 端口 / 前缀 / Docker 配置 | + `quality-check` skill |

## 7 步提交法（简版）

```
1. git status / git diff
2. git pull --rebase
3. 解决冲突（如有）
4. 按上表验证
5. git add --renormalize .
6. git commit（用户明确要求后）
7. git push（用户明确要求后）
```

## 勿提交（本仓库 .gitignore 要点）

- `front_end/node_modules/`, `front_end/.next/`, `front_end/dist/`
- `**/__pycache__/`, `.pytest_cache/`, `logs/`, `*.log`
- `.wiki_insight/`, `workspace/`, `private/`
- `.env`, `.venv/`, `.vscode/`, `.idea/`

## Commit Message 要点

- 说明 **为什么改**、**为何选此方案**、**排除的方案**
- 测试栏写实际跑过的命令与结果（如 `pytest back_end/ -v: N passed`）
- 示例见 `SKILL.md` Step 5D+

## 编辑器

本仓库已有 `.editorconfig`（LF）。VS Code / Cursor 工作区可加：

```json
{
  "files.eol": "\n",
  "files.insertFinalNewline": true
}
```

## Skill 结构

```
.claude/skills/git-commit/
├── SKILL.md           # 完整 7 步法 + 行尾 + WikiInsight 适配
├── README.md          # 本仓库快速开始
├── REFERENCE.md       # 本文件
└── scripts/
    ├── git-commit.sh
    └── verify-lf.sh
```

---

**仓库**: WikiInsight  
**平台**: Windows (Git Bash) / Linux / macOS
