"""
WindowClock — 计算窗口 [window_start, run_started_at)，成功后推进起点。
链路位置：TaskRunner / OpenWindowNode → 本类。
当前范围：打开窗口、判断更新时间是否落入窗口、推进起点。不读页面内容。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


class WindowClockError(ValueError):
    """窗口时间无法解析。"""


@dataclass(frozen=True)
class TimeWindow:
    start: datetime
    end: datetime

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment < self.end


class WindowClock:
    """左闭右开窗口。"""

    def parse(self, value: str) -> datetime:
        text = (value or "").strip()
        if not text:
            raise WindowClockError("时间为空")
        text = text.replace("Z", "+00:00")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(text, fmt)
                return dt.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        try:
            dt = datetime.fromisoformat(text)
        except ValueError as exc:
            raise WindowClockError(f"无法解析时间: {value}") from exc
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)

    def open_window(self, window_start: str, run_started_at: str) -> TimeWindow:
        start = self.parse(window_start)
        end = self.parse(run_started_at)
        if end < start:
            raise WindowClockError("run_started_at 早于 window_start")
        return TimeWindow(start=start, end=end)

    def in_window(self, update_at: Optional[str], window: TimeWindow) -> bool:
        if not update_at:
            return False
        try:
            moment = self.parse(str(update_at))
        except WindowClockError:
            return False
        return window.contains(moment)

    def advance(self, run_started_at: str) -> str:
        return self.parse(run_started_at).replace(microsecond=0).isoformat()
