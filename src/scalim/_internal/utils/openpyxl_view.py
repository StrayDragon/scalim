"""可选依赖 `openpyxl` 的最小类型视图.

说明:
- 动态导入(`importlib`)只能拿到 `ModuleType`, 其成员在类型层为 `Any`;
- 本模块是 `openpyxl` 动态边界的**唯一** `cast` 收敛点.
"""

from typing import TYPE_CHECKING, Protocol, cast

from .importlibx import require_optional_dependency

if TYPE_CHECKING:
    from openpyxl import Workbook


class OpenpyxlModuleView(Protocol):
    """`scalim` 实际使用的 `openpyxl` 模块成员子集."""

    Workbook: type["Workbook"]


class OpenpyxlExceptionsView(Protocol):
    """`openpyxl.utils.exceptions` 中被 `scalim` 捕获的异常类子集."""

    CellCoordinatesException: type[BaseException]
    IllegalCharacterError: type[BaseException]
    InvalidFileException: type[BaseException]
    NamedRangeException: type[BaseException]
    ReadOnlyWorkbookException: type[BaseException]
    SheetTitleException: type[BaseException]
    WorkbookAlreadySaved: type[BaseException]


def load_openpyxl_module(*, context: str) -> OpenpyxlModuleView:
    """导入 `openpyxl` 并返回结构化视图; 缺失时抛出统一的 `ImportError`."""

    return cast("OpenpyxlModuleView", require_optional_dependency("openpyxl", context=context))


def load_openpyxl_exceptions(*, context: str) -> OpenpyxlExceptionsView:
    """导入 `openpyxl.utils.exceptions` 并返回异常类视图; 缺失时抛出统一的 `ImportError`."""

    return cast(
        "OpenpyxlExceptionsView",
        require_optional_dependency("openpyxl.utils.exceptions", context=context, install_name="openpyxl"),
    )


__all__ = ()
