"""可选依赖 `psutil` 的最小类型视图.

说明:
- 动态导入(`importlib`)只能拿到 `ModuleType`, 其成员在类型层为 `Any`;
- 本模块是 `psutil` 动态边界的**唯一** `cast` 收敛点, 观察者只消费结构化视图.
"""

from typing import Protocol, cast

from .importlibx import import_module


class PsutilMemoryInfoView(Protocol):
    """`psutil` 内存信息视图(`rss` 为字节数)."""

    rss: int


class PsutilProcessView(Protocol):
    """`scalim` 实际使用的 `psutil.Process` 成员子集."""

    def memory_info(self) -> PsutilMemoryInfoView: ...

    def cpu_percent(self, interval: float | None = None) -> float: ...


def load_psutil_process() -> PsutilProcessView:
    """导入 `psutil` 并返回当前进程视图; 缺失时抛出 `ImportError`."""

    psutil_mod = import_module("psutil")
    return cast("PsutilProcessView", psutil_mod.Process())


__all__ = ()
