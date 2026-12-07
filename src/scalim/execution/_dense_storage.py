"""稠密字段存储的跨模块视图协议.

说明:
- 避免 `write_precompute` 与 `fusion` 依赖 `context` 的私有实现类 `_DenseFieldStorage`;
- 仅声明读写路径实际使用的成员(`values` / `present` / `present_count`).
"""

from typing import Protocol

from ..typedefs import FieldValue


class DenseStorageView(Protocol):
    """稠密字段存储的最小读写视图(`present[i]` 为存在掩码)."""

    values: list[FieldValue]
    present: bytearray
    present_count: int


__all__ = ()
