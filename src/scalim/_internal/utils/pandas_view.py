"""可选依赖 `pandas` 的最小类型视图.

说明:
- 动态导入(`importlib`)只能拿到 `ModuleType`, 其成员在类型层为 `Any`;
- 本模块是 `pandas` 动态边界的**唯一** `cast` 收敛点, 业务代码只消费结构化视图.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING, Protocol, cast

from .importlibx import require_optional_dependency

if TYPE_CHECKING:
    import pandas as pd


class PandasModuleView(Protocol):
    """`scalim` 实际使用的 `pandas` 模块成员子集."""

    DataFrame: Callable[..., "pd.DataFrame"]


def load_pandas_module(*, context: str) -> PandasModuleView:
    """导入 `pandas` 并返回结构化视图; 缺失时抛出统一的 `ImportError`."""

    return cast("PandasModuleView", require_optional_dependency("pandas", context=context))


__all__ = ()
