"""
test_window_clock.py — 左闭右开窗口与推进起点。
"""
from __future__ import annotations

import pytest

from back_end.wikiinsight.window_clock import WindowClock, WindowClockError


class TestWindowClock:
    def test_left_closed_right_open(self) -> None:
        clock = WindowClock()
        window = clock.open_window(
            "2026-12-01T00:00:00+00:00",
            "2026-12-02T00:00:00+00:00",
        )
        assert clock.in_window("2026-12-01T00:00:00+00:00", window) is True
        assert clock.in_window("2026-12-01T12:00:00+00:00", window) is True
        assert clock.in_window("2026-12-02T00:00:00+00:00", window) is False
        assert clock.in_window("2026-11-30T23:59:59+00:00", window) is False

    def test_advance_uses_run_started_at(self) -> None:
        clock = WindowClock()
        assert clock.advance("2026-12-02T08:09:10+00:00").startswith("2026-12-02T08:09:10")

    def test_invalid_time(self) -> None:
        with pytest.raises(WindowClockError):
            WindowClock().parse("not-a-time")
