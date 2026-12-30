# 经验沉淀

> 本目录收录 WikiInsight 可复用的构建经验。下列 workflow 文档从 `new_agent/docs/experience/` 原样拷入，供方案与实现对照护栏。原文里的 new_agent 设计编号、产品名和仓库路径保持不动；本工程落地以 `docs/architecture/` 与 `docs/design-docs/` 为准。

| 文档 | 说明 |
|------|------|
| [02_host-cancel-stop-pitfalls.md](02_host-cancel-stop-pitfalls.md) | 宿主 Stop / Cancel：cancel_tree(L0)、canceled 不等于已完成、Stop 后清锁 |
| [03_workflow-agent-loop-defense.html](03_workflow-agent-loop-defense.html) | Workflow / Agent Loop 防御：headless、禁 AskUser、LoopGuard、Type A、并行闸、默认不 fork |
| [04_workflow-run-tree-usage-audit.md](04_workflow-run-tree-usage-audit.md) | Workflow 产品桶与用量审计：壳一次锚定、leaf `for_workflow`、缺锚点 fail-loud |
| [05_agent-tool-lifecycle-leaf-scope.html](05_agent-tool-lifecycle-leaf-scope.html) | 工具生命周期跟 leaf 走；单次调用先做成短活 |

相关文档：

- [定时任务方案](../design-docs/01_定时任务.html)
- [定时任务架构](../architecture/01_定时任务子系统.html)
