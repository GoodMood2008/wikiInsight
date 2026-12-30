---
name: git-commit
description: WikiInsight 统一 Git 提交工作流：LF 行尾、7 步提交法、先按改动路径分类再验证。纯文档或开发 skill 跳过产品测试；改代码时再跑 back_end pytest / front_end lint·test·build。在用户要求提交代码、开 PR 前自检、或修复行尾/脏提交时使用。
---

# Git Commit - Unified Workflow

本 skill 为 **WikiInsight** 仓库提供标准化提交流程：**LF 行尾** + **7 步提交法** + **先分类再验证**。纯文档或开发 skill 提交不要跑产品测试。

仓库结构：`back_end/`（FastAPI + SQLite，`9300`）+ `front_end/`（Next.js 15，`3005`）。**所有 git 命令须在仓库根目录执行。**

相关 skill：
- `.claude/skills/unit-test/` — 后端 `test_<模块>.py` 规范与 pytest 用法
- `.claude/skills/quality-check/` — 修改端口、路由前缀、数据目录或 Docker 配置后的边界检查

PR 描述 HTML 规范在本 skill 内：`references/code-review-guide.md`、`references/pr-writeup-template.html`。

## When to Use This Skill

Use this skill when:
- Committing code changes on Windows or Linux
- Seeing inconsistent line endings (CRLF vs LF) in your repository
- Setting up a new development environment
- After modifying `.gitattributes` or Git configuration
- Before submitting pull requests to ensure consistent formatting

## Why Line Endings Matter

**The Problem:**
- Windows uses CRLF (`\r\n`) as line endings
- Linux/Unix uses LF (`\n`) as line endings
- Mixed line endings cause:
  - Unnecessary diffs in version control
  - Merge conflicts
  - Inconsistent code formatting
  - CI/CD failures

**The Solution:**
- Enforce **LF** line endings consistently across all platforms
- Use `.gitattributes` to declare line ending rules
- Configure Git to respect these rules
- Normalize existing files before committing

## Workflow Overview

### 7-Step Commit Method (推荐工作流)

**目标**: 确保提交前与远程代码同步，避免因代码不一致导致的冲突和问题。

```
┌─────────────────────────────────────────────────────────────────────┐
│                        7步提交法工作流                                │
├─────────────────────────────────────────────────────────────────────┤
│  1. 检查状态        → git status / git diff                         │
│  2. 拉取远程        → git pull --rebase (首选) 或 git pull            │
│  3. 解决冲突        → 如有冲突，手动合并后 git add                     │
│  4. 先分类再验证    → 纯文档/skill 跳过产品测试；有代码再跑对应测试   │
│  5. 行尾规范化      → git add --renormalize .                        │
│  6. 提交            → git commit -m "message"                       │
│  7. 推送(可选)      → git push                                       │
└─────────────────────────────────────────────────────────────────────┘
```

#### Step 1: 检查当前状态

```bash
# 查看工作区状态
git status

# 查看未暂存的更改
git diff

# 查看已暂存的更改
git diff --cached
```

**目的**: 明确当前有哪些更改，避免意外提交。

**⚠️ 重要：区分源码与过程输出**

提交前务必检查，**不要将编译/调试过程输出物作为源码提交**：

| 类型 | 典型文件/目录 | 说明 |
|------|--------------|------|
| **Python 编译/缓存** | `**/__pycache__/`, `*.pyc`, `.pytest_cache/`, `.mypy_cache/` | 已在 `.gitignore` |
| **前端依赖与构建** | `front_end/node_modules/`, `front_end/.next/`, `front_end/dist/` | 已在 `.gitignore` |
| **本地工作区** | `.wiki_insight/`, `workspace/`, `private/` | 运行时数据与日志 |
| **日志** | `logs/`, `*.log` | 已在 `.gitignore` |
| **环境变量** | `.env`, `.env.local` | 密钥与本地配置 |
| **虚拟环境** | `.venv/`, `venv/`, `~/agent_venv`（路径本身不入库） | 本地 Python 环境 |
| **IDE** | `.vscode/`, `.idea/` | 已在 `.gitignore` |

**检查方法**:
```bash
# 从仓库根目录检查
git status

# 对照根目录 .gitignore（勿重复 echo 已存在的规则）
cat .gitignore

# 已被追踪的不当文件，先取消追踪
git rm --cached <file>
git commit -m "chore: remove artifacts from tracking"
```

#### Step 2: 拉取远程最新代码

**推荐方式 (rebase)**:
```bash
git pull --rebase
```

**优势**:
- 保持线性提交历史
- 将本地提交"叠加"在远程最新提交之上
- 更容易定位问题

**传统方式 (merge)**:
```bash
git pull
```

**注意**: 如使用 `--rebase`，需要团队成员对 rebase 有基本了解。

#### Step 3: 处理冲突 (如有)

**当出现冲突时**:

```bash
# Git 会提示冲突文件
# 查看冲突状态
git status

# 编辑冲突文件，手动解决冲突
# 冲突标记格式:
# <<<<<<< HEAD
# 你的代码
# =======
# 远程代码
# >>>>>>> origin/main

# 解决后标记文件为已解决
git add <conflicted-file>

# 继续完成 rebase
git rebase --continue

# 或放弃 rebase 回到原状态
git rebase --abort
```

**冲突解决原则**:
1. **理解双方更改** - 不要盲目选择一方
2. **保留功能** - 确保两个更改的功能都保留
3. **测试验证** - 冲突解决后必须测试
4. **寻求帮助** - 不确定时联系原作者

#### Step 4: 先分类再验证（WikiInsight）

**先看本次待提交路径，再决定跑不跑产品测试。** 不要在未分类前直接跑全量 `pytest` / `npm test` / `lint` / `build`。

```bash
git status --short
git diff --name-only
git diff --cached --name-only
git ls-files --others --exclude-standard
```

**非代码路径**（这些单独出现时，跳过产品测试）：

- `docs/**`
- `.claude/skills/**`
- 仓库根说明：`CLAUDE.md`、`README.md`、`Agent.md`、`bug.md`
- `.gitignore`、`.gitattributes`、`.editorconfig`、`LICENSE`

**代码路径**（出现任一即验证对应层）：

- `back_end/**`、`front_end/**`、`tests/**`
- `.langchain_agentx/provider/**`（模型 profile）
- 依赖与构建清单，例如 `back_end/requirements.txt`、`front_end/package.json`

| 改动范围 | 命令（在仓库根目录） |
|----------|----------------------|
| **全部是非代码路径** | 不跑产品测试。做 LF 检查；若改了开发 skill，校验 `SKILL.md` frontmatter 与相对链接 |
| **仅 `back_end/`** | `source ~/agent_venv/bin/activate && pytest back_end/ -v` |
| **仅 `front_end/`** | `cd front_end && npm run lint && npm test && npm run build` |
| **前后端都改了** | 上两项都跑 |
| **路由前缀、端口、Dockerfile、docker-compose.yml、next.config.ts** | 另跑 `quality-check`（见 `.claude/skills/quality-check/SKILL.md`） |
| **出现无法归类的路径** | 按触及的代码层验证；仍无法判断时再跑全栈 |

纯文档或开发 skill 提交，不要用“保险起见”跑全量测试。只有改动触及的代码层必须验证。

**后端 — 常用细分**:
```bash
source ~/agent_venv/bin/activate

# 触及后端时的全量
pytest back_end/ -v

# 单文件（改哪个测哪个，test_<被测文件名>.py 同目录）
pytest back_end/app/test_main.py -v

# 覆盖率（可选）
pytest back_end/ -v --cov=back_end --cov-report=html
```

**前端 — 脚本来自 `front_end/package.json`**（无独立的 `type-check` / `format:check`）:
```bash
cd front_end

npm run lint      # next lint
npm test          # vitest run
npm run build     # next build（编译检查，CLAUDE.md 推荐）
```

**编码约束自检**（`CLAUDE.md`）:
- 后端业务逻辑在类中，测试文件 `test_<被测文件名>.py` 与源文件同目录一对一
- 新增/重构模块文件头 1–3 行职责说明
- **仅在用户明确要求时提交**；本 skill 用于准备 commit，不代替用户授权

#### Step 5: 行尾规范化

### Step 5A: 检查 Git 行尾配置

First, verify your Git line ending settings:

```bash
git config core.autocrlf
git config core.eol
```

**Expected Configuration for LF-Only Repository:**
- `core.autocrlf` should be **`false`**
- `core.eol` should be **`lf`** (optional, as `.gitattributes` overrides it)

**If `core.autocrlf=true`:**
This conflicts with `.gitattributes` that declare `eol=lf`. Git will convert LF to CRLF on checkout, causing inconsistencies.

**Fix:**
```bash
git config core.autocrlf false
```

### Step 5B: 验证 .gitattributes

本仓库**已配置**根目录 `.gitattributes`（`* text=auto eol=lf`，`*.bat|*.cmd|*.ps1` 为 CRLF）。提交前确认其仍在版本库中:

```bash
git ls-files .gitattributes .editorconfig
# 行尾策略与 EditorConfig 一致：根目录 .editorconfig 已设 end_of_line = lf
```

### Step 5C: 规范化现有文件

After fixing Git configuration, normalize existing files to LF:

```bash
# Add all changes with line ending normalization
git add --renormalize .

# Check what will be committed (should show line ending changes)
git status

# Preview the diff to verify LF normalization
git diff --cached
```

**What to Expect:**
- If files previously had CRLF, you'll see them converted to LF
- This is a one-time operation per file
- Future commits will maintain LF automatically

### Step 5D: 提交并强制 LF 检查

Use the provided script to commit with automatic LF verification:

```bash
# For automated commit with LF check
.claude/skills/git-commit/scripts/git-commit.sh "Your commit message"

# Or use git commit normally after normalization
git commit -m "Your commit message"
```

### Step 5D+: Commit Message 推理信息（重要）

**目的**: 在 Git log 中保留完整的推理上下文，避免 Code Review 时需要重新推理改动原因。

#### 为什么需要推理信息

- **Review 效率**: Reviewer 不需要重新推理"为什么这样改"，直接从 commit message 获取上下文
- **历史追溯**: 后续维护者能快速理解设计决策的来龙去脉
- **知识传递**: 记录被排除的方案，避免重复讨论同样的设计权衡
- **风险标注**: 明确标注需要特别注意的地方，降低引入 bug 的风险

#### Commit Message 模板

```
<type>(<scope>): <subject>

# 为什么改（What & Why）
- 改动解决了什么问题
- 问题的影响范围和严重程度
- 业务/技术背景

# 为什么这样做（How & Why This Way）
- 选择此方案的原因
- 方案的核心思路
- 与现有架构的关系

# 排除的方案（Alternatives Considered）
- 方案 A: <描述> → 为何不选：<原因>
- 方案 B: <描述> → 为何不选：<原因>
- ...

# 需要特别注意（Attention Points）
- <风险点1>: <说明>
- <风险点2>: <说明>
- ...

# 测试验证（Testing）
- <验证方法1>: <结果>
- <验证方法2>: <结果>
```

#### 实例对比

**❌ 不好的 Commit Message**:
```
fix(frontend): update css
```

**✅ 好的 Commit Message**（本仓库示例）:
```
fix(frontend): 设置弹窗登录失败时保留错误提示

# 为什么改
- 登录失败后弹窗立刻关闭，用户看不到失败原因

# 为什么这样做
- 失败时保持弹窗打开，并在表单下展示后端返回文案
- 成功路径仍关闭弹窗并刷新 authOk

# 排除的方案
- 方案 A: 只用 toast
  → 不选：设置弹窗内操作，提示应留在弹窗内
- 方案 B: 失败后清空密码并跳转首页
  → 不选：打断用户重试

# 需要特别注意
- 未登录时首页仍可浏览使用手册卡片

# 测试验证
- cd front_end && npm run build 通过
- pytest back_end/app/routers/test_auth.py -v
```

#### 快速检查清单

提交前确保 commit message 包含：

- [ ] **改动原因**: 清楚说明为什么要改
- [ ] **方案选择**: 说明为什么选这个方案
- [ ] **排除方案**: 列出被排除的方案及原因
- [ ] **注意点**: 标注需要特别注意的地方
- [ ] **验证结果**: 说明如何验证改动正确

### Step 5E: 验证提交

After committing, verify line endings:

```bash
# Check for any CRLF files in the repository (excluding intentionally CRLF files)
git ls-files -z | xargs -0 file | grep -v "CRLF" | grep "CRLF"

# Or use the verification script
.claude/skills/git-commit/scripts/verify-lf.sh
```

## Common Issues and Solutions

### Issue 1: Editor Keeps Converting to CRLF

**Symptoms:**
- Git shows files as LF
- Editor status bar shows CRLF
- Files revert to CRLF after saving

**Solutions:**

**VS Code / Cursor:**
1. Check status bar: Should show "LF"
2. If it shows "CRLF", click it and select "LF"
3. Add to `.vscode/settings.json`:
   ```json
   {
     "files.eol": "\n"
   }
   ```

**Prettier:**
- Add to `.prettierrc`:
   ```json
   {
     "endOfLine": "lf"
   }
   ```

**EditorConfig:**
- 本仓库根目录已有 `.editorconfig`（`end_of_line = lf`）；编辑器需启用 EditorConfig 插件

### Issue 2: core.autocrlf Keeps Reverting to true

**Possible Causes:**
- Global Git configuration overriding local config
- IDE or Git GUI tool resetting it

**Solutions:**
```bash
# Set globally (affects all repositories)
git config --global core.autocrlf false

# Or set locally (only this repository)
git config --local core.autocrlf false

# Verify it's set correctly
git config --get-regexp autocrlf
```

### Issue 3: Some Files Still Show CRLF After Normalization

**Check if they're intentionally CRLF:**
- `.bat`, `.cmd`, `.ps1` files should be CRLF (see `.gitattributes`)
- If other files show CRLF, they may not be covered by `.gitattributes`

**Fix:**
- Add specific rules to `.gitattributes`:
  ```
  *.ext text eol=lf
  ```
- Re-run normalization:
  ```bash
  git add --renormalize .
  ```

## Best Practices

### Before Committing (提交前检查清单)

1. **拉取最新代码:**
   ```bash
   git pull --rebase
   ```
   - 确保与远程同步，减少冲突

2. **检查 Git 配置:**
   ```bash
   git config core.autocrlf  # Should be false
   ```

3. **检查编辑器行尾:**
   - VS Code/Cursor 状态栏应显示 "LF"
   - 如显示 "CRLF"，点击切换为 "LF"

4. **检查待提交内容:**
   - `git status` 查看是否有过程输出物（`*.pyc`, `node_modules/`, `dist/`, `*.log` 等）
   - 确认只提交源码和配置文件

5. **先分类，再决定是否跑代码检查**（见 Step 4）:
   - 仅 `docs/**`、`.claude/skills/**`、入口说明：跳过产品测试
   - 后端: `source ~/agent_venv/bin/activate && pytest back_end/ -v`
   - 前端: `cd front_end && npm run lint && npm test && npm run build`

### During Development

1. **Configure Editor:**
   - Set default line endings to LF
   - Add format-on-save with LF enforcement

2. **Use .editorconfig:**
   ```ini
   root = true

   [*]
   charset = utf-8
   end_of_line = lf
   insert_final_newline = true
   ```

3. **Pre-commit Hooks (Optional):**
   - Add pre-commit hooks to check line endings
   - Block commits with CRLF (except intentionally CRLF files)

### After Committing

1. **Verify Repository State:**
   ```bash
   # Check for CRLF files (should only be .bat, .cmd, .ps1)
   .claude/skills/git-commit/scripts/verify-lf.sh
   ```

2. **Update CI/CD Pipeline:**
   - Add line ending checks to CI
   - Fail builds if unexpected CRLF files found

3. **Document in README:**
   - Add line ending requirements to project README
   - Include setup instructions for contributors

## Troubleshooting Guide

### Problem: "Files keep showing as modified"

**Cause:** Line ending mismatch between Git index and working directory

**Diagnosis:**
```bash
git diff  # Shows entire file as changed
```

**Solution:**
```bash
# Normalize line endings
git add --renormalize .
git commit -m "Normalize line endings to LF"
```

### Problem: "Team members have different line endings"

**Cause:** Inconsistent Git configuration across team

**Solution:**
1. Add `.gitattributes` to repository (if not present)
2. Document required Git configuration in README
3. Add pre-commit hooks to enforce line endings
4. Consider adding `core.autocrlf=false` to project setup guide

### Problem: "GitHub shows CRLF in PR diffs"

**Cause:** Repository not fully normalized or `.gitattributes` missing

**Solution:**
```bash
# Ensure .gitattributes is committed
git add .gitattributes
git commit -m "Add .gitattributes for LF normalization"

# Renormalize entire repository
git add --renormalize .
git commit -m "Normalize all files to LF"
```

## Quick Reference

### One-Time Setup (per developer)

```bash
# Configure Git for LF
git config core.autocrlf false

# Configure editor (VS Code)
# Add to .vscode/settings.json:
# { "files.eol": "\n" }

# Normalize existing files
git add --renormalize .
git commit -m "Normalize line endings to LF"
```

### Daily Workflow (7步提交法 · WikiInsight)

```bash
# 仓库根目录
cd /path/to/wikiInsight

# === Step 1: 检查状态 ===
git status
git diff

# === Step 2: 拉取远程代码 ===
git pull --rebase

# === Step 3: 如有冲突，解决后 ===
# git add <conflicted-files>
# git rebase --continue

# === Step 4: 先分类再验证 ===
# 仅 docs/ 或 .claude/skills/ ：跳过产品测试
# 仅后端: source ~/agent_venv/bin/activate && pytest back_end/ -v
# 仅前端: cd front_end && npm run lint && npm test && npm run build && cd ..
# 前后端都改了：上两项都跑

# === Step 5: 规范化行尾并暂存 ===
git add --renormalize .

# === Step 6: 提交（须用户明确要求后再执行） ===
git commit -m "feat: description"
# 或: .claude/skills/git-commit/scripts/git-commit.sh "feat: description"

# === Step 7: 推送（须用户明确要求） ===
git push
```

### 快捷版本

先按 Step 4 分类。下面只适用于**前后端都改了**的提交；纯文档 / skill 提交不要套用。

```bash
git pull --rebase && \
source ~/agent_venv/bin/activate && pytest back_end/ -v && \
(cd front_end && npm run lint && npm test && npm run build) && \
git add --renormalize . && \
git commit -m "feat: description"
# git push   # 仅用户要求时
```

### Verification

```bash
# Check repository for CRLF issues
.claude/skills/git-commit/scripts/verify-lf.sh

# Check specific file
file path/to/file.py
```

## Platform-Specific Notes

### Windows

1. **Git Bash / WSL:**
   - Use provided scripts without modification
   - Scripts automatically detect platform

2. **PowerShell:**
   - Scripts work in Git Bash
   - For PowerShell, use Git Bash or WSL

3. **Editors:**
   - VS Code/Cursor: Set `files.eol: "\n"`
   - Notepad++: Edit → EOL Conversion → Unix (LF)
   - Avoid Windows Notepad (doesn't support LF properly)

### Linux

1. **Git Configuration:**
   - Usually defaults to LF
   - Still recommend setting `core.autocrlf=false` for consistency

2. **Editors:**
   - Most Linux editors default to LF
   - No special configuration needed

3. **Docker/WSL:**
   - Ensure `.gitattributes` is accessible
   - Normalize files inside container if needed

## Resources

### Bundled Scripts

**git-commit.sh**
- Automated commit script with LF verification
- Usage: `./scripts/git-commit.sh "commit message"`
- Features:
  - Checks Git configuration
  - Verifies `.gitattributes`
  - Normalizes line endings
  - Commits with verification

**verify-lf.sh**
- Repository-wide LF verification
- Usage: `./scripts/verify-lf.sh`
- Reports files with unexpected CRLF

### References

- [Git Attributes Documentation](https://git-scm.com/docs/gitattributes)
- [Git Line Ending Configuration](https://docs.github.com/en/get-started/getting-started-with-git/configuring-git-to-handle-line-endings)
- [EditorConfig](https://editorconfig.org/)
- [VS Code Line Ending Settings](https://code.visualstudio.com/docs/CodeEditor/UserGuide#_line-endings)

## Summary

**7步提交法核心原则:**
1. **先同步** - `git pull --rebase` 确保与远程一致
2. **解决冲突** - 有冲突先合并再提交
3. **先分类再验证** - 纯文档 / 开发 skill 跳过产品测试；改代码再跑对应层测试
4. **只提交源码** - 排除编译产物、日志、临时文件
5. **LF everywhere** - 强制 LF 行尾符
6. **Configure once** - 设置 `core.autocrlf=false`
7. **Normalize** - 使用 `git add --renormalize .`
8. **Verify** - 提交后验证行尾符

**提交前自检:**
- [ ] 已拉取远程最新代码
- [ ] 已解决所有冲突
- [ ] 已按改动路径分类：纯文档 / skill 已跳过产品测试；改代码的层已验证
- [ ] 未包含过程输出物（`*.pyc`, `node_modules/`, `dist/`, `*.log` 等）
- [ ] 行尾符为 LF

**Result:**
- 代码与远程保持一致，减少冲突
- 只提交源码，仓库干净整洁
- 一致的行尾符，跨平台兼容
- 更清晰的 diff 历史
- 更愉快的协作体验 🎉
