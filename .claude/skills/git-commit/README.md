# Git Commit — WikiInsight

本 skill 适配 **WikiInsight** 仓库：`back_end/` + `front_end/`，LF 行尾 + 7 步提交法。

完整说明见 `SKILL.md`；关联 skill：`unit-test`、`quality-check`。

## 一次性设置

```bash
# 在仓库根目录
git config core.autocrlf false

# 后端测试环境（与 CLAUDE.md 一致）
source ~/agent_venv/bin/activate
```

## 提交前验证（先分类再跑）

先看 `git status --short`。若全部是 `docs/**`、`.claude/skills/**`、入口说明，跳过产品测试。

```bash
# 仅后端
source ~/agent_venv/bin/activate && pytest back_end/ -v

# 仅前端
cd front_end && npm run lint && npm test && npm run build

# 端口 / 前缀 / Docker 配置改动
# → 另见 .claude/skills/quality-check/SKILL.md
```

## 提交

```bash
# 仓库根目录
git add --renormalize .
.claude/skills/git-commit/scripts/git-commit.sh "feat: your commit message"
```

或手动：

```bash
git config core.autocrlf   # 应为 false
git add --renormalize .
git commit -m "feat: your commit message"
```

**注意**：仅在用户明确要求时执行 `git commit` / `git push`。

## 验证行尾

```bash
.claude/skills/git-commit/scripts/verify-lf.sh
```

## 本仓库已有配置

| 文件 | 作用 |
|------|------|
| `.gitattributes` | `* text=auto eol=lf` |
| `.editorconfig` | `end_of_line = lf` |
| `.gitignore` | `front_end/.next`、`logs/`、`.wiki_insight/` 等 |

## 平台说明

- **Windows**：用 Git Bash / WSL 跑脚本；编辑器 `files.eol: "\n"`
- **Linux**：默认 LF；仍建议 `core.autocrlf=false`

## 故障排除

见 `SKILL.md` 的 Common Issues；行尾问题统一：

```bash
git add --renormalize .
git commit -m "chore: normalize line endings to LF"
```
