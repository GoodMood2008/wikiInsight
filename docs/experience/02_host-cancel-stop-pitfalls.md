# 宿主 Cancel / Stop 踩坑（自 stream_ui Simple 传递）

**日期：** 2026-07-20（落地核对：2026-07-21）  
**来源仓：** `langchain_agentx_stream_ui`  
**本仓落地清单：** [Release 波及](../release/2026-07-20-Stop取消宿主契约波及.md)  
**本仓实施计划：** [host-cancel-stop-hardening（已完成）](../exec-plan/completed/host-cancel-stop-hardening-2026-07-21.html)  
**上游全文：** stream_ui `docs/experience/host-cancel-stop-pitfalls_2026-07-20.md`

---

## TL;DR

1. **stream_ui 不负责停执行** — Stop = 本仓 DELETE + SDK `cancel_tree`（+ cancel L0）。
2. **Ask / Workflow 均走 cancel_tree** — 共用 `HostRunCancelHelper`；Stop 后强制终态并清锁（D-NEXT-1）。
3. **不要加 killAll** — 杀的是 C3 后台 Agent 全局表，不是 OS 进程；本仓未用后台 Agent。
4. **stream_ui ≥0.6.8** — Workflow 取消后容器收口、「已取消」banner。
5. **Ask UI** — `TurnStatus=canceled` 文案「已取消」；勿把 canceled 当成 done。

---

## 本仓对照（2026-07-21 落地后）

| 坑 | Simple 已修 | new_agent |
|----|-------------|-----------|
| 只 cancel ingest | Ask+Wf 都 cancel_tree | **Ask ✅ · Wf ✅**（`HostRunCancelHelper`） |
| 只 cancel ingest ctx（不停 L0） | Wf：`cancel_tree(L0)` → `outcome.cancel()` → ingest | **Wf ✅**（`WorkflowL0RunContextCapture` + `_handle`） |
| killAll | 已移除 | 未使用 ✅ |
| 树上假活 / 无 banner | FE 0.6.8 | FE/BE **0.6.8** ✅ |
| stopSignal 跨 turn | 已修 | 无此模式 ✅ |
| canceled→「已完成」 | Ask 有「已取消」 | `turnStatus.ts` / TurnDisplay ✅ |
| Stop 后下一轮 409 | 有界 join + 清锁 | Ask session 锁 · Wf conflict 锁 ✅ |

---

## 多 Workflow 说明

wiki building、feature building、meta 等共用 `WorkflowTaskRegistry.cancel`（现委托 `HostRunCancelHelper`），**修 registry / 升 backend 一次，多场景受益**。  
Ask **不走**该 registry，走 `BusinessRepoAskRunService.cancel_ask_run`（同 Helper）。

---

## 反模式

| 不要 | 要 |
|------|-----|
| 只 cancel ingest / 只 cancel 宿主 ctx | cancel_tree(**L0**) → cancel **handle.outcome** → cancel ingest |
| 默认 killAll | 保持不调用 |
| 伪造 workflow-end 清 Running | bump FE；解锁读 authority |
| canceled 显示已完成 | TurnStatus=`canceled` |
| Stop 成功但锁未释 | 有界 join 的 finally / 强制终态（D-NEXT-1） |
