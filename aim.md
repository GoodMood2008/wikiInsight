# Bug5 · 从本工程拆出 wikiinsight 骨架：拷贝清单与新工程架构

> 背景：从 new_agents 拷出一份可编译镜像、可发布的骨架，另开一个工程做 wikiinsight。
> 目标系统：首页以卡片组织，第 1 张帮助手册、第 2 张配置管理、中间是任务卡片、最后一张是加号；
> 每个任务配置若干 iCenter 地址、任务描述、定时时间，定时取周期内变化的页面，编译 Wiki，输出一份报告。
> 日期：2026-12-29
> 状态：**只做了分析，没有动任何文件，也没有开始拷贝。**
> 口径：本工程各目录的行数与体积取自本机快照；"有没有"以当前代码为准。

---

## 一、拷贝清单

原则：只拷平台层，不拷业务扫描器。平台层指进程与接口框架、工作流引擎、任务注册与流式输出、模型运行时、权限与策略、Agent 加载器、Skill 运行环境、镜像与发布脚本。

### 1.1 根目录与发布

| 拷 | 不拷 |
|---|---|
| `Dockerfile`、`docker-compose.yml`、`.dockerignore`、`.gitignore`、`.gitattributes`、`.editorconfig`、`.env.example`、`pip.conf`、`pytest.ini` | `start_docker_composer.sh.zip`、`模型异常退出讨论.md`、`bug*.md`、`.coverage` |
| `make_docker.sh`、`start_docker.sh`、`start_docker_composer.sh`、`stop_docker_composer.sh`、`rotate_logs.sh`、`start.sh` | `data_gym/`：代码扫描用的缓存 |
| `scripts/` 下的 `start_backend.sh`、`start_frontend.sh`、`start_mcp_server.sh`、`stop_mcp_server.sh` | `scripts/` 下其余一次性脚本 |
| `rg`：镜像里用的 ripgrep 二进制 | `workspace/`、`.ops_agent*`、`.agent_tool_output`、`.cursor`、`.icenter_wiki_tmp` |

拷之前要处理的两处：

- **`Dockerfile` 里写死了一个制品库密钥**（`ARTIFACTORY_API_KEY` 的默认值）。应改成构建时传入，不把密钥带进新工程。
- **`docker-compose.yml` 挂了 gerrit 代码树和 SSH 私钥**。wikiinsight 用不到，去掉，换成任务数据目录。

### 1.2 后端

本工程后端各模块的规模，用来判断拆出去的工作量：

| 模块 | 非测试行数 | 处理 | 说明 |
|---|---:|---|---|
| `icenter_wiki/` | 11546 | **拷，复用的主体** | 页面元信息库、下载器、页面队列、卡片规划、leaf 节点、循环护栏、文档工具 |
| `app/` | 10624 | 拷，再删 | 平台核心。删 `architecture_ask/`、`icenter/`；路由删 `repos`、`graph`、`wiki`、`component_tree`、`architecture_ask` |
| `extractor/` | 10145 | 不拷 | 代码扫描的抽取器 |
| `wiki/` | 7273 | 不拷 | 代码库 Wiki |
| `component_tree/` | 6000 | 不拷 | 组件树扫描 |
| `agent_tools/` | 5423 | 不拷 | 代码扫描用的工具 |
| `codebase_scan/` | 5088 | 只拆一块 | 其中的用户资源配置（Agent、Skill、循环规则的增删改查）拿出来做新工程的配置管理，其余不拷 |
| `database/` | 3902 | 拷，再删 | 只留平台用到的库表 |
| `mcp/` | 2276 | 拷一半 | 只留传输层基类；接口查询、组件、iCenter Wiki 三个 MCP 服务不拷 |
| `model/` | 2125 | 拷 | 模型运行时 |
| `services/` | 1790 | 不拷 | 代码库初始化相关 |
| `config/` | 1011 | 拷，再删 | 只留模型端点、MCP 客户端、iCenter 相关配置；仓库清单类的不拷 |
| `tools/` | 870 | 拷 | 文件、日志工具 |
| `types/` | 823 | 拷，再删 | 只留平台用到的模型 |
| `agent_prompts/` | 285 | 拷 | |
| `memory/` | 277 | 拷 | |
| `policy/`（在 `app/` 下） | | 拷 | 工具策略 |
| `feature_tree/`、`k8s_scan/` | 0 | 不拷 | 空目录 |

### 1.3 前端

源码只有 1.7MB；`node_modules` 和 `.next` 各 1.1G，不拷，装依赖后重新生成。

| 拷 | 不拷 |
|---|---|
| 应用外壳：`layout.tsx`、首页 `page.tsx`、`api/`、`lib/`、`hooks/`、`contexts/`、`utils/`、`i18n`、样式 | `repos/`、`wiki/`、`[owner]/[repo]/`、`architecture-ask/`、`ops-agent/` 这些业务页面 |
| `components/workflow/`：进度视图、流式订阅、摘要条、快照恢复 | |
| `icenter/`、`codebase-scan/` 下的 building 页，作为任务详情页的样板 | |
| 使用手册页，改造成第一张卡片 | |

### 1.4 Skill 与 Agent

| 路径 | 处理 | 说明 |
|---|---|---|
| `.langchain_agentx/skills/studio-space-manager` | 拷 | 取周期内变化的页面靠它 |
| `.langchain_agentx/skills/llm-wiki`、`icenter_wiki_doc_tools` | 拷 | 编译 Wiki 靠它们 |
| `ops-wiki-*`、`component_scan_*`、`icenter-wiki-g-reconcile`、`icenter-wiki-scene-linker` | 不拷 | |
| `.langchain_agentx/agents/` 下四个代理定义 | 不拷 | 全是代码扫描和架构问答用的 |
| `.claude/skills/` 下 `git-commit`、`quality-check`、`unit-test`、`skill-creator` | 拷 | 开发流程用 |
| `.claude/skills/api-definition-query` | 不拷 | 依赖的接口查询服务新工程里没有 |

### 1.5 文档骨架

- `CLAUDE.md` 重写。
- `docs/` 下各子目录的 `README.md` 和索引表结构保留，内容清空。
- `tests/`、`back_end/conftest.py` 保留。

### 1.6 拷贝的做法

按白名单拷，不整仓拷再删。

1. 用 `rsync` 的 include 与 exclude 按上面的清单拷。
2. 后端做一次导入检查：`python -c "import back_end.app.main"`，逐个删掉引用不到的路由和模块，直到导入通过。
3. 前端跑 `npm run build`，删掉断链的页面和组件。
4. `docker build` 后启动，确认健康检查和首页能打开。

四步都过，骨架才算成立。每一步的检查点就是这一步的命令本身。

---

## 二、wikiinsight 架构

### 2.1 一次运行做四件事

```
发现变化 → 下载 → 编译 → 出报告
```

| 步骤 | 做什么 | 复用什么 |
|---|---|---|
| 发现变化 | 对任务配置的每个 iCenter 地址，取上一轮到现在这个周期内新增或变更的页面 | `studio-space-manager` 的空间最新页面、子页面列表、时间范围过滤 |
| 下载 | 把变化页面的正文转成 Markdown，落到任务自己的目录 | iCenter Wiki 的下载器 |
| 编译 | 每页一个 agent loop，产出一张变更卡 | leaf 节点、循环护栏、`llm-wiki` |
| 出报告 | 汇总所有变更卡，结合任务描述里的关注点，产出一份报告 | 新写 |

和现有 iCenter Wiki 最大的不同在编译：**输入除了新正文，还有上一轮编出来的卡片**。模型对比前后两版，才能写出新增了哪些功能点、改了哪些流程，而不是把页面重新概述一遍。

`studio-space-manager` 里和"周期内变化"直接相关的脚本：

| 脚本 | 能力 |
|---|---|
| `space_latest_pages.py` | 指定空间的最新更新页面列表，分页 |
| `space_edited_pages.py` | 当前用户编辑过的页面，支持按日期、时段、区间筛选 |
| `date_filter_utils.py` | 时间范围解析与日期过滤 |
| `get_page_children.py` | 子页面列表，可递归取全部后代 |
| `space_page_tomd.py` | 页面转 Markdown |

### 2.2 数据放哪

每个任务一个目录：

```
.ops_agent/wikiinsight/tasks/<任务号>/
├── raw/        每轮下载的页面原文，按轮次分目录
├── wiki/       编译出来的变更卡
├── reports/    每轮一份报告
└── state.yml   上一轮跑完的时间，用来定周期
```

页面元信息库沿用 iCenter Wiki 的表，加三个字段：所属任务、第一次出现的时间、最后一次变化的时间。

### 2.3 报告的结构

| 部分 | 内容 | 怎么产生 |
|---|---|---|
| 周期与范围 | 起止时间、覆盖了哪些地址 | 确定 |
| 变化概览 | 每个变化页面的标题、变化类型、编辑人、时间 | 确定 |
| 分业务的变化摘要 | 按业务分组的变更卡要点 | 确定 |
| 值得关注点 | 对照任务描述里写的关注点，挑出相关的变化 | 模型 |
| 未覆盖与失败 | 超出本轮上限留到下轮的、下载或编译失败的 | 确定 |

报告同时产出 Markdown 和 JSON，Markdown 给人看，JSON 给后续推送或别的系统用。

### 2.4 代码怎么组织

新建 `back_end/wikiinsight/`，按 iCenter Wiki 的写法放：

| 类 | 职责 |
|---|---|
| 任务存储 | 任务的增删改查：名称、地址列表、描述、定时配置 |
| 变化发现 | 给地址和周期，返回变化的页面清单 |
| 编译节点 | 一页一个 leaf，产出变更卡 |
| 报告生成 | 聚合变更卡，产出报告 |
| 工作流外壳 | 串起四个阶段；变化页多时并行编译 |
| 服务与调度 | 接口的业务逻辑；定时触发 |

接口放 `routers/wikiinsight.py`。任务类型注册进现有的任务注册表，进度展示复用 building 页。

### 2.5 首页卡片

卡片顺序由后端的首页卡片接口固定返回，前端不自己插位置。

| 位置 | 卡片 | 说明 |
|---|---|---|
| 第 1 张 | 帮助手册 | 固定 |
| 第 2 张 | 配置管理 | Agent 和 Skill 的增删查，从代码扫描的用户配置里拆出来 |
| 中间 | 各个任务 | 每个一张：名称、上次运行时间、状态、最新报告入口 |
| 最后 | 加号 | 固定在末尾 |

点加号弹出新建表单：名称、iCenter 地址（可多个）、任务描述、定时时间。保存后后端建任务，前端刷新卡片列表。

任务卡片点进去是详情页：基本配置、修改、手动运行、停止、历次运行记录、报告列表。

### 2.6 动手前要先定的四件事

- **定时任务现在工程里没有。** 我查过，没有任何调度器。需要加一个依赖，在进程内起调度，到点触发一次运行。同一任务上一轮没跑完时不重复触发。
- **周期内变化怎么判才准。** 两条路：用空间的最新更新列表按时间筛，便宜但可能漏；对子树逐页比对元信息的更新时间，准但慢。建议每个任务可以选，默认按子树比对。
- **一轮最多处理多少页。** 变化页可能很多，要像 iCenter Wiki 那样设上限，超出的留到下一轮，并在报告里写明。
- **报告推给谁。** 第一版只在页面里看，邮件或消息推送以后再加。

---

## 三、明确不做的事

- **不改本工程。** 骨架是拷出去再改，本工程的代码不动。
- **不在骨架阶段做新功能。** 拷贝的四步通过之前，不开始写 wikiinsight 的业务代码。
- **不把代码扫描的业务模块带进新工程**，配置管理那一块除外。
- **第一版不做报告推送。**

---

## 四、验收标准

骨架部分：

1. 新工程按白名单拷出，不含第一节点名"不拷"的任何目录。
2. 后端导入检查通过：`python -c "import back_end.app.main"`。
3. 前端 `npm run build` 通过。
4. `docker build` 成功；容器启动后健康检查返回正常，首页能打开。
5. 新工程的仓库里搜不到那把制品库密钥。

wikiinsight 部分（骨架通过后另行排期）：

6. 首页卡片顺序符合 2.5 节，加号始终在最后。
7. 新建一个任务，配置一个 iCenter 地址，手动运行一次，产出一份报告，报告包含 2.3 节的五个部分。
8. 同一地址连续运行两次，第二次能正确识别周期，不重复处理第一轮已经处理过的页面。
9. 到定时时自动运行一次。

---

## 五、实施步骤

1. 白名单拷贝。verify: 第四节第 1 条。
2. 后端删到导入通过。verify: 第 2 条。
3. 前端删到构建通过。verify: 第 3 条。
4. 镜像构建与启动；改掉密钥和挂载。verify: 第 4、5 条。
5. 骨架通过后，为 wikiinsight 另出一份执行计划，再开始第 6 到 9 条。

---

## 六、待确认

- 新工程的名称、仓库地址、镜像名和端口。现在的 9100、3002、15000 是否沿用。
- iCenter 地址的形态：给的是空间地址，还是某个页面地址加它的子树。两种在"发现变化"里的处理不同。
- "任务描述"怎么用。是只用来筛"值得关注点"，还是也用来决定哪些页面不处理。
- 配置管理里 Agent 和 Skill 的管理范围，是否和代码扫描完全一致。
- 调度器的选型。

---

## 七、文件改动清单（新工程，尚未创建）

| 位置 | 内容 |
|---|---|
| 根目录 | 按第一节拷入的发布脚本与配置；`Dockerfile` 去掉写死的密钥；`docker-compose.yml` 换挂载 |
| `back_end/app/routers/` | 删业务路由；新增 `wikiinsight.py`；首页卡片接口改为固定顺序 |
| `back_end/wikiinsight/` | 新增：任务存储、变化发现、编译节点、报告生成、工作流外壳、服务与调度 |
| `back_end/icenter_wiki/` | 拷入后保留通用的部分 |
| `front_end/src/app/page.tsx` | 首页卡片：帮助手册、配置管理、任务、加号 |
| `front_end/src/app/wikiinsight/` | 新增：任务详情页与 building 页 |
| `.langchain_agentx/skills/` | 只留 `studio-space-manager`、`llm-wiki`、`icenter_wiki_doc_tools` |
