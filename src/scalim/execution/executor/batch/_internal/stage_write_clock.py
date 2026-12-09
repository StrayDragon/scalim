"""`write` 阶段墙钟累加器(不依赖 `runtime`, 供 `stage_spans` 与 `runtime` 共用)."""

from collections.abc import Callable, Generator
from contextlib import contextmanager


class StageWriteClock:
    """累计 `sink` `write` 耗时;跟踪 `loader`/`compute` 窗口内的嵌套 `write`.

    调用方 `MUST` 将外层 `stage` 墙钟记为 `max(0, wall - exit_stage())`,
    以免嵌套 `write` 被双重计入 `loader`/`compute`.
    """

    enabled: bool
    stage_durations: dict[str, float]
    _perf_counter: Callable[[], float]
    _active_stages: list[tuple[str, float]]

    def __init__(
        self,
        *,
        enabled: bool,
        stage_durations: dict[str, float],
        perf_counter: Callable[[], float],
    ) -> None:
        self.enabled = bool(enabled)
        self.stage_durations = stage_durations
        self._perf_counter = perf_counter
        # (`stage_name`, `nested_write_s_during_window`)
        self._active_stages = []

    def enter_stage(self, stage: str) -> None:
        if not self.enabled:
            return
        self._active_stages.append((str(stage), 0.0))

    def exit_stage(self, stage: str) -> float:
        """弹出 `stage` 窗口,返回该窗口内归因的嵌套 `write` 秒数."""
        if not self.enabled:
            return 0.0
        stage_s = str(stage)
        if self._active_stages and self._active_stages[-1][0] == stage_s:
            _name, nested = self._active_stages.pop()
            return float(nested)
        for idx in range(len(self._active_stages) - 1, -1, -1):
            if self._active_stages[idx][0] == stage_s:
                _name, nested = self._active_stages.pop(idx)
                return float(nested)
        return 0.0

    @contextmanager
    def time_write(self) -> Generator[None, None, None]:
        if not self.enabled:
            yield
            return
        start = self._perf_counter()
        try:
            yield
        finally:
            duration = max(0.0, self._perf_counter() - start)
            if duration > 0.0:
                self.stage_durations["write"] = float(self.stage_durations.get("write", 0.0)) + duration
                if self._active_stages:
                    name, nested = self._active_stages[-1]
                    if name in ("loader", "compute"):
                        self._active_stages[-1] = (name, float(nested) + duration)


__all__ = ()
