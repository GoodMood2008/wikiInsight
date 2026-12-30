"""
InsightLoopLoader — 构造内层 headless loop：allow_tools、hook、计费、产品桶锚定。
链路位置：WikiCompiler / ThemeReport → 本类 → create_loop_agent_for_workflow。
当前范围：注册 Read/Glob/Grep/Write/Edit/Bash/Skill；不注册 AskUser。默认不 fork。
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from langchain_agentx.loop.config.loop_config import (
    AgentLoopConfig,
    AgentStateConfig,
    LoopServices,
    PromptConfig,
    SkillDiscoveryConfig,
)
from langchain_agentx.loop.hook.registry import HookRegistry
from langchain_agentx.tool_runtime.loader import ToolRuntimeLoader
from langchain_agentx.tool_runtime.path_safety import PathSafetyConfig
from langchain_agentx.tool_runtime.policy import DefaultPolicyEngine, ToolPolicyConfig
from langchain_agentx.tool_runtime.state_bridge import ToolStateBridge
from langchain_agentx.tools.bash import BashRuntimeTool
from langchain_agentx.tools.edit.tool import EditRuntimeTool
from langchain_agentx.tools.glob import GlobRuntimeTool
from langchain_agentx.tools.grep import GrepRuntimeTool
from langchain_agentx.tools.read import ReadRuntimeTool
from langchain_agentx.tools.ripgrep_plugin_exclusions import PluginCacheGlobExclusions
from langchain_agentx.tools.skill import SkillRuntimeTool
from langchain_agentx.tools.skill.repository_factory import build_skill_repository
from langchain_agentx.tools.skill.source_paths import SkillDiscoveryLayout
from langchain_agentx.tools.write import WriteRuntimeTool
from langchain_agentx.workspace.capabilities import RuntimeCapabilities
from langchain_agentx.workspace.config import ResolvedAgentStateConfig
from langchain_agentx.workflow.execution import WorkflowNodeContext
from langchain_agentx.workflow.runtime import create_loop_agent_for_workflow

from back_end.wikiinsight.insight_constants import LINEAGE_ID, REGISTERED_LOOP_TOOLS
from back_end.wikiinsight.insight_loop_guard import InsightLoopGuard
from back_end.wikiinsight.usage_audit_switch import UsageAuditSwitch

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DENY_GLOBS = ("**/.git/**", "**/.env", "**/*credentials*", "**/*.pem")


class InsightLoopAnchorError(ValueError):
    """缺少 product_root 或 lineage。"""


class InsightLoopLoader:
    """每个 leaf 一套 loader，工具实例不跨任务复用。"""

    def __init__(self, repo_root: Optional[Path] = None) -> None:
        self._repo_root = Path(repo_root or _REPO_ROOT).resolve()

    def require_anchor(self, product_root: Optional[str], lineage_id: Optional[str]) -> Tuple[str, str]:
        root = str(product_root or "").strip()
        lineage = str(lineage_id or "").strip()
        if not root or not lineage:
            raise InsightLoopAnchorError("缺少 product_root 或 lineage_id")
        return root, lineage

    def _writable_for_node(self, node_name: str) -> bool:
        return str(node_name or "compile") != "report"

    def build_loader(self, task_dir: Path | str, *, writable: bool = True) -> ToolRuntimeLoader:
        task_root = Path(task_dir).resolve()
        task_root.mkdir(parents=True, exist_ok=True)
        skill_root = self._repo_root / ".langchain_agentx" / "skills"
        skill_root.mkdir(parents=True, exist_ok=True)
        policy = ToolPolicyConfig(
            read_roots=[str(task_root), str(skill_root), str(self._repo_root / ".langchain_agentx")],
            write_roots=[str(task_root)] if writable else [],
            deny_globs=list(_DENY_GLOBS),
            read_deny_globs=list(_DENY_GLOBS),
            ask_globs=[],
            always_ask_tools=frozenset(),
            cli_allow_tools=frozenset(REGISTERED_LOOP_TOOLS),
            read_only_mode=not writable,
            enable_builtin_deny=True,
            enable_path_safety=True,
            auto_mode=True,
            path_safety=PathSafetyConfig.from_workspace(
                workspace_root=str(task_root),
                agent_home_segment=".langchain_agentx",
            ),
        )
        loader = ToolRuntimeLoader(
            policy_config=policy,
            policy_engine=DefaultPolicyEngine(policy),
            headless=True,
        )
        bridge = ToolStateBridge(initial_cwd=str(task_root))
        plugin_ex = PluginCacheGlobExclusions(
            cache_root=str((task_root / ".langchain_agentx" / "plugins").resolve()),
        )
        loader.register(ReadRuntimeTool(state_bridge=bridge))
        loader.register(BashRuntimeTool(state_bridge=bridge))
        loader.register(GrepRuntimeTool(workspace_root=str(task_root), plugin_cache_glob_exclusions=plugin_ex))
        loader.register(
            GlobRuntimeTool(
                workspace_root=str(task_root),
                plugin_cache_glob_exclusions=plugin_ex,
                state_bridge=bridge,
            )
        )
        loader.register(WriteRuntimeTool(state_bridge=bridge))
        loader.register(EditRuntimeTool(state_bridge=bridge))
        discovery = SkillDiscoveryLayout(
            global_skills_dir=skill_root,
            include_managed=False,
            include_user_home=False,
        )
        cfg = ResolvedAgentStateConfig(
            workspace_root=task_root,
            agent_home_segment=".langchain_agentx",
            session_cwd=task_root,
        )
        repo = build_skill_repository(cfg, discovery=discovery)
        loader.register(
            SkillRuntimeTool(
                workspace_root=str(task_root),
                agent_home_segment=".langchain_agentx",
                repository=repo,
            )
        )
        self.assert_no_ask_user(loader)
        return loader

    def build_config(
        self,
        *,
        task_dir: Path | str,
        system_prompt: str,
        session_id: str,
        writable: bool = True,
    ) -> AgentLoopConfig:
        task_root = str(Path(task_dir).resolve())
        skill_root = str((self._repo_root / ".langchain_agentx" / "skills").resolve())
        cfg = AgentLoopConfig(
            session_id=session_id,
            prompt=PromptConfig(system=system_prompt, dynamic_sections=()),
            workspace=AgentStateConfig(
                workspace_root=task_root,
                runtime_cwd=task_root,
                session_cwd=task_root,
                read_roots=(task_root, skill_root),
                write_roots=(task_root,) if writable else (),
                skill_discovery=SkillDiscoveryConfig(
                    project_skills_dir=skill_root,
                    global_skills_dir=skill_root,
                    include_managed=False,
                    include_user_home=False,
                ),
            ),
            headless=True,
            permission_mode="auto",
        )
        return UsageAuditSwitch.apply(cfg)

    def build_hooks(
        self,
        task_dir: Path | str,
        *,
        writable: bool = True,
    ) -> tuple[HookRegistry, InsightLoopGuard]:
        registry = HookRegistry()
        guard = InsightLoopGuard(task_dir, allow_writes=writable)
        guard.attach(registry)
        return registry, guard

    def build_services(
        self,
        task_dir: Path | str,
        *,
        writable: bool = True,
    ) -> tuple[LoopServices, InsightLoopGuard, ToolRuntimeLoader]:
        loader = self.build_loader(task_dir, writable=writable)
        hooks, guard = self.build_hooks(task_dir, writable=writable)
        capabilities = RuntimeCapabilities.build(
            resource_root=self._repo_root,
            agent_home_segment=".langchain_agentx",
        )
        services = LoopServices(loader=loader, hooks=hooks, capabilities=capabilities)
        return services, guard, loader

    def create_agent(
        self,
        model,
        *,
        task_dir: Path | str,
        system_prompt: str,
        session_id: str,
        task_key: str,
        product_root: Optional[str] = None,
        lineage_id: Optional[str] = None,
        node_name: str = "compile",
    ):
        root, lineage = self.require_anchor(product_root or str(task_dir), lineage_id or LINEAGE_ID)
        writable = self._writable_for_node(node_name)
        config = self.build_config(
            task_dir=task_dir,
            system_prompt=system_prompt,
            session_id=session_id,
            writable=writable,
        )
        services, guard, _loader = self.build_services(task_dir, writable=writable)
        context = WorkflowNodeContext.bound_to_owner(
            owner_workflow_id=f"wikiinsight-{Path(task_dir).name}",
            task_key=task_key,
            node_name=node_name,
            product_root=root,
            memory_lineage_id=lineage,
        )
        agent = create_loop_agent_for_workflow(
            model,
            config=config,
            context=context,
            services=services,
            product_root=root,
            lineage_id=lineage,
        )
        return agent, guard

    def list_tool_names(self, loader: ToolRuntimeLoader) -> list[str]:
        names: list[str] = []
        for tool in loader.registry.list():
            name = getattr(tool, "name", None)
            if name:
                names.append(str(name))
        return names

    def assert_no_ask_user(self, loader: ToolRuntimeLoader) -> None:
        for name in self.list_tool_names(loader):
            compact = name.lower().replace("_", "")
            if "askuser" in compact:
                raise AssertionError(f"AskUser must not be registered: {name}")

    def hook_events(self, registry: HookRegistry) -> set[str]:
        events: set[str] = set()
        snapshot = registry.build_snapshot() if hasattr(registry, "build_snapshot") else None
        specs = getattr(registry, "_specs", [])
        for spec in specs:
            event = getattr(spec, "event", None)
            if event is not None:
                events.add(str(getattr(event, "value", event)))
        if snapshot is not None:
            for item in getattr(snapshot, "hooks", []) or []:
                event = getattr(item, "event", None)
                if event is not None:
                    events.add(str(getattr(event, "value", event)))
        return events
