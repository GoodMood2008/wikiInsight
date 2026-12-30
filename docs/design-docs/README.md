# 设计文档

> 本目录存放 WikiInsight 技术方案。定时任务方案 v0.11 评审通过：一轮一个编译 loop 逐页 ingest，进度落盘。实施计划 v0.2 四个 Phase 已落地。

| 文档 | 说明 |
|------|------|
| [01_定时任务.html](01_定时任务.html) | 全栈方案：任务卡、启动前检测登录与模型、凭据入库、token 续期对 workflow 透明、宿主下载、workflow 计费 / allow_tools / hook、首页用量入口、目录树、当前看板、runs/ 每轮记录、定时启停、链式 workflow、常驻 prompt、按日期主题报告 |
| [02_权限限制.html](02_权限限制.html) | 全栈方案：登录后仅 10041713 为管理员；配置、新建任务与任务操作仅管理员；普通用户只读 |

相关文档：

- [架构文档](../architecture/README.md)
- [方案编写指南](../../.claude/skills/design-doc/references/design-doc-authoring-guide.md)
