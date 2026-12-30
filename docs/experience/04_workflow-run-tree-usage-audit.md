# 04 · Workflow Run 树与用量审计（宿主经验）

> 日期：2026-12-10（同步 Doc-39 H-NA）  
> 关联：SDK **≥2.7.5** Doc-39 壳 fail-loud / ctx 继承 / Skill 禁 mkdir · Doc-38 单产品桶 · Doc-37 异构入口  
> Release：[`2026-12-10-graph-product-bucket-shell-anchor-hna.md`](../release/2026-12-10-graph-product-bucket-shell-anchor-hna.md)（本批）；[`2026-12-09-…`](../release/2026-12-09-workflow-usage-for-workflow-hna.md)（入口收薄）  
> 状态：三轨构造 SSOT（Ask / 同构 / 异构）；本仓 **6 Graph 壳一次锚定** + **6 leaf** `for_workflow(product_root=, lineage_id=)`

---

## 1. 心智

| 形态 | 目录 / 审计 |
|------|-------------|
| **Ask** | 一层 session jsonl；**禁止**写 `runs/`；**禁止** `product_bucket` |
| **Graph（同构或异构）** | **单产品桶** `projects/{sanitize(product_root)--sanitize(lineage)}/` 内：`runs/` + `consolidate-feed/` + `memory/`；合计 = `runs` 子树全部 jsonl（含 `consolidate/`） |

要点：

- **同构与异构落盘同形**；差别只在「谁建 graph」（factory vs leaf 内 `for_workflow`）。
- 产品 key = `sanitize(product_root)--sanitize(lineage)`（例：`…--wf-icenter-wiki`）。  
  `--wf-*` 是 **谱系后缀**，不是一次 run 名；UI 首层认 **产品 key**，再进 `list_runs(product)`。
- **壳一次锚定**：`BaseWorkflow(product_root=, memory_lineage_id=)` → META/runs 与 leaf **同桶**（2.7.5 缺参 `ValueError`）。
- **叶**：显式 `for_workflow(product_root=, lineage_id=)` **或** 靠 adapter 从壳 caps 写入 ctx 再继承（Doc-39 R2：显式 > ctx > config）；半套显式 fail-loud。
- **禁止**旧「三根双 key」：不要再拆 `sess` 桶与 L2 桶；不要用页路径当 `session_cwd`（会 mkdir 空 `*-raw-*`；R3 后 Skill 发现默认不 mkdir，但仍勿用页路径作 sess）。

设计 SSOT：SDK Doc-39（封装）· Doc-38（目录）· Doc-37（入口）。

---

## 2. 三轨正确构造

### 2.1 Ask（交互）

```python
loop_config = UsageAuditSwitch.apply(loop_config)
# 裸 create_loop_agent / create_agent_session
# —— 不要 for_workflow，不要 usage_workflow_id，不要 product_root/lineage 灌桶
```

- `container_type=interactive`；记忆可用 SDK 默认 full。
- 账本：平铺 `projects/{key}/{session}.jsonl`（Ask layout；`product_bucket=False`）。

### 2.2 同构 Graph（共享 factory）

适用：各节点共用同一套 model/config/services。本仓主路径暂未用；**新代码必须带产品锚点**。

```python
from langchain_agentx.workflow.runtime import make_workflow_graph_factory
from back_end.memory import HostMemoryProfile, require_workflow_product_anchor

config = UsageAuditSwitch.apply(config)
# memory: HostMemoryProfile.workflow(lineage)；workspace_root=记忆产品根；勿 MemoryMode.FULL
product_root, lineage_id = require_workflow_product_anchor(config)
factory = make_workflow_graph_factory(
    model=llm,
    config=config,
    services=services,
    product_root=product_root,
    lineage_id=lineage_id,
)
wf = ParallelizationWorkflow(..., graph_factory=factory, ...)
# AgentNode：graph = factory(WorkflowAgentRuntime.from_context(ctx))
```

身份来自 `WorkflowAgentRuntime` / ctx；缺 `workflow_id`/`task_key` 或缺产品锚点 → SDK **fail-loud**。

### 2.3 异构 Graph（本仓主路径 · invocation-first）

适用：每 leaf 不同 LLM 通道、loader、写根、守卫（Wiki / iCenter / 组件树 / K8s）。

**正确（2026-12-10 · Doc-38/39）**：

```python
from langchain_agentx.workflow.runtime import create_loop_agent_for_workflow
from back_end.memory import require_workflow_product_anchor

config = UsageAuditSwitch.apply(build_agent_config(...))
# loader 已设：
#   workspace.workspace_root = workspace.session_cwd = resolve_ops_memory_product_root(...)
#   memory = HostMemoryProfile.workflow(LINEAGE_WF_*)
product_root, lineage_id = require_workflow_product_anchor(config)
graph = create_loop_agent_for_workflow(
    model=llm,
    config=config,
    context=ctx,              # WorkflowNodeContext —— 用量身份 SSOT
    services=services,
    product_root=product_root,
    lineage_id=lineage_id,    # 单产品桶锚点 —— 与身份同等强制
)
return LoopInvocation.from_context(
    context=ctx, messages=[...], graph=graph, recovery=...
)
```

壳（所有生产 Graph 外壳，含 Meta 无 LLM）：

```python
from back_end.memory import LINEAGE_WF_*, resolve_workflow_shell_anchor

product_root, lineage_id = resolve_workflow_shell_anchor(
    repo_root=..., state_dir=..., lineage_id=LINEAGE_WF_*,
)
super().__init__(
    ...,
    product_root=product_root,
    memory_lineage_id=lineage_id,
)
# 嵌套 Chaining/Parallel 共享已锚定 caps（V-SHELL-5）；勿另开裸仓
```

**错误（已废弃）**：

```python
# ❌ 壳不传 product_root/memory_lineage_id（2.7.5 → ValueError；旧版会裸仓 META）
super().__init__(workflow_id=..., hook_registry=..., capabilities=caps)

# ❌ 只传 context、不传产品锚点且 ctx/config 也无（升 2.7.2+ ValueError）
graph = create_loop_agent_for_workflow(model=..., config=config, context=ctx, services=...)

# ❌ 裸 create_loop_agent + 手写 usage_* / 本仓 WorkflowUsageIdentity（已删除）
config = WorkflowUsageIdentity.apply(config, ctx)
graph = create_loop_agent(model=..., config=config, services=...)

# ❌ Graph 仍用 resolve_lineage_layout（Ask 平铺；L2≠sess 双 mkdir）
#    LoopGuard / 记忆写根请用 resolve_workflow_product_memory_dir
```

缺 `ctx.workflow_id` / `task_key` / `product_root` / `lineage_id` → SDK 或宿主 **抛错**，禁止静默掉成 Ask 平铺。

---

## 3. 并行与 adapter

SDK `_call_resolve_loop_task_node` **按子类签名过滤** kwargs。  
宿主 override 若只写 `owner, task_key`，`item_key`/`group_key` **静默丢弃** → 无

`runs/.../nodes/.../items/{item_key}/`

正确：四个 `*WorkflowNodeAdapter` 声明并 `super(..., item_key=, group_key=)`。  
SDK 2.7.5+ 基类还会从 `owner.capabilities` 填入 `ctx.product_root` / `memory_lineage_id`（叶可省略显式锚点仍同桶）。

---

## 4. 记忆与产品桶

| 场景 | memory / 路径 |
|------|----------------|
| Graph（同构/异构） | `HostMemoryProfile.workflow(lineage)` → **READ_ONLY** + `consolidate_on_stop` |
| Graph 产品根 | `resolve_ops_memory_product_root` → `workspace_root` **=** `session_cwd`（禁 `/app` 壳） |
| Graph 写根放行（iCenter LoopGuard） | `resolve_workflow_product_memory_dir(product_root, lineage)`（**不要** `resolve_lineage_layout`） |
| Ask | 可用 full；平铺 layout；禁把 Graph 锚点灌进 Ask |

Workflow 入口对显式 `MemoryMode.FULL` **fail-loud**。

桶内三通道（对照 Doc-37 6b / Doc-38）：

| 通道 | 落点 |
|------|------|
| Leaf 用量 | `{product_key}/runs/{owner}/nodes/…` |
| Consolidate 用量 | `{product_key}/runs/{owner}/consolidate/cons-*.jsonl` |
| 原料 feed | `{product_key}/consolidate-feed/{sid}.jsonl` |
| 谱系 L2 | `{product_key}/memory/`（与 sess **同 key**） |

---

## 5. 运维与面板

1. **F-0**：升 **2.7.5** / stream-ui **1.1.5** 后清空 `~/.langchain_agentx/projects/`（无旧盘兼容；旧三 key / 裸仓 META / 空 raw 会误导面板）。
2. **读面**：`list_graph_products` → `list_runs(product)` → tree/totals（含 `consolidate/`）。  
   **停用**把全局 `list_workflow_runs` 当 workflow 导航。
3. Host 只挂路由（`UsageAuditHost`）；前端跟 stream_ui **≥1.1.5** 产品→run 双层；**禁止**猜 sanitize 父子。
4. **写面**：六 leaf `require_workflow_product_anchor` + `for_workflow`；**全部 6 Graph 壳**一次锚定（含 OpsWikiMeta / IcenterMeta）。
5. 依赖钉：BE `langchain-agentx-stream-ui-backend≥1.1.5`（传递 python≥2.7.5）；FE `langchain_agentx_stream_ui≥1.1.5`。

---

## 6. new_agent 落点（全量 · 勿漏）

| 产品 | 轨 | 入口 |
|------|----|------|
| Wiki / iCenter×3 / 组件树 / K8s leaf | 异构 | `require_workflow_product_anchor` → `create_loop_agent_for_workflow(product_root=, lineage_id=)` |
| **WikiBuild** | 壳 | `LINEAGE_WF_WIKI_TREE` + `resolve_workflow_shell_anchor` |
| **OpsWikiMeta** | Meta 壳（无 LLM） | 同 `wf.wiki_tree`（与 wiki 共锁） |
| **IcenterLlmWiki** / **IcenterMeta** | 壳 / Meta 壳 | `LINEAGE_WF_ICENTER_WIKI` |
| **ComponentScanBuild** | 壳 | `LINEAGE_WF_COMPONENT_TREE` |
| **K8sScanBuild** | 壳 | `LINEAGE_WF_K8S_SCAN` |
| 四 `*WorkflowNodeAdapter` | — | 转发 item/group；基类填 ctx 产品锚点 |
| Ask / architecture_ask | Ask | 裸 create + Switch（平铺；禁 product_bucket） |
| 同构 factory | （预留） | `make_workflow_graph_factory(..., product_root=, lineage_id=)` |
| 锚点 / 记忆写根 | 公共 | `back_end/memory/workflow_product.py` · `product_root.py` · `HostMemoryProfile` |

防漏测：`test_all_graph_shells_pass_product_bucket_anchor` · `test_all_graph_leaves_import_for_workflow`（`back_end/app/test_workflow_usage_identity.py`）。

回归：

```bash
pytest back_end/app/test_workflow_usage_identity.py \
  back_end/memory/test_workflow_product.py \
  back_end/wiki/test_ops_wiki_node_db_calibrator.py::test_ops_wiki_meta_shell_product_bucket_anchor \
  back_end/icenter_wiki/test_icenter_llm_wiki_workflow.py::TestIcenterLlmWikiWorkflow::test_shell_product_bucket_anchor \
  -q
```

---

## 7. 排障

1. 无 `runs/` → 是否走了 for_workflow / factory？Ask 是否误灌？F-0 脏盘？  
2. 无 `items/` → adapter 签名。  
3. totals 偏小 → 是否漏计 `consolidate/`。  
4. 启动即 ValueError「Graph workflow requires product_root…」→ 壳未锚定，或 leaf 半套 / config 缺 lineage。  
5. 面板仍平铺 / 合计 0 → 未跟 `list_graph_products`；或列表认到空壳顶层 META、中间 pipeline 缺 META（`parent_run_id` 断链）。  
6. **多出 `--ops-agent-*` / `*-raw-*` / 裸仓 `memory/.cursor`** → 仍在用 Ask `resolve_lineage_layout` 或页路径作 sess；改为单产品桶 + F-0。  
7. 壳与 leaf 不同 key → 核对双方是否都用 `resolve_ops_memory_product_root` + 同一 `LINEAGE_WF_*`。  
8. 现场异构夹具：  
   [`docs/bug/icenter-hetero-run-tree-and-consolidate-memory-field-2026-12-09.md`](../bug/icenter-hetero-run-tree-and-consolidate-memory-field-2026-12-09.md)

---

## 8. 一句话

> **Ask 平铺；Graph 壳一次锚定、叶 for_workflow（或 ctx 继承）进同一 `--wf-*` 桶；身份走 ctx，桶锚走 product_root+lineage——只开 Switch 不够。**
