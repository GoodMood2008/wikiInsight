# 架构文档

> 本目录存放 WikiInsight 架构设计。系统总体架构仍待补齐；定时任务子系统已单独成文。

| 文档 | 说明 |
|------|------|
| [01_定时任务子系统.html](01_定时任务子系统.html) | 专题架构：每任务独立 llm-wiki；启动前检测登录与模型；凭据入库；token 续期对 workflow 透明；宿主下载；workflow 计费 / allow_tools / hook；首页用量入口；后台观测落盘；登录后仅 10041713 为管理员，普通用户只读 |

相关文档：

- [设计文档](../design-docs/README.md)
- [架构文档编写指南](../../.claude/skills/architecture-design/references/architecture-authoring-guide.md)
