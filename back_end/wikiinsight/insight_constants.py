"""
insight_constants.py — 定时任务共享常量。
链路位置：wikiinsight 各类 → 本模块。
"""
from __future__ import annotations

LINEAGE_ID = "wf-wikiinsight-task"
CHANGE_PAGE_LIMIT = 50
HEARTBEAT_INTERVAL_SEC = 30
HEARTBEAT_STALE_SEC = 300
REGISTERED_LOOP_TOOLS = ("Read", "Glob", "Grep", "Write", "Edit", "Bash", "Skill")
