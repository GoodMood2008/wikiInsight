# 实施计划指针

编写规范与模板在本 skill 内。

## 本 skill 内

| 用途 | 路径 |
|------|------|
| 计划编写规范 | [implementation-plan-authoring-guide.md](implementation-plan-authoring-guide.md) |
| 计划 HTML 模板 | [implementation-plan-template.html](implementation-plan-template.html) |
| 编码风格 | [coding-style-guide.html](coding-style-guide.html) |

## 项目前置

| 用途 | 路径 |
|------|------|
| 计划索引 | `docs/exec-plan/README.md` |
| 大功能必须先有计划 | `CLAUDE.md` 工作计划规则 |
| 对应方案 | 功能改进：`docs/design-docs/` 中本次功能的 HTML |
| 方案索引 | `docs/design-docs/README.md` |
| 故障修复前置 | 故障现象、`docs/bug/` 故障单，或 `fault-diagnose` 根因结论；不因缺少方案 HTML 停手 |
| 架构对照 | `architecture-design` skill 与 `docs/architecture/README.md` |
| 功能改进收尾 | `docs/release/README.md`；最后阶段写 `docs/release/YYYY-MM-DD-<主题>.md` |
| 故障修复收尾 | `docs/bug/README.md`；最后阶段写 `docs/bug/<主题>-YYYY-MM-DD.md` |

## 验收命令（按改动范围选用）

- 后端：`source ~/agent_venv/bin/activate && pytest back_end/ -v`，或单文件 `pytest back_end/<目录>/test_<模块>.py -v`
- 前端：`cd front_end && npm run build`

## 上下游 skill

- 架构：`architecture-design`
- 方案：`design-doc`
- 评审已有计划：`doc-review`
- 故障定位：`fault-diagnose`
- 测试：`unit-test`
- 端口 / 前缀 / 数据目录 / Docker 边界：`quality-check`
- 提交：`git-commit`
