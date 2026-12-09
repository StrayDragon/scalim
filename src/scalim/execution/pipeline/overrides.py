# region imports

import itertools
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import Executor, ThreadPoolExecutor
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Protocol, TypeVar

from ..adaptive.policy import AdaptivePolicy
from ..adaptive.tuning import AdaptiveTuning

if TYPE_CHECKING:
    from ..executor.operators.load_ref.executor import LoadRefOperatorExecutor

# endregion

_T = TypeVar("_T")


class ChunkIterableFn(Protocol):
    """按 `chunk_size` 切分输入的函数(保持元素类型)."""

    def __call__(self, iterable: Iterable[_T], chunk_size: int) -> Iterator[list[_T]]: ...


def chunk_iterable(iterable: Iterable[_T], chunk_size: int) -> Iterator[list[_T]]:
    it = iter(iterable)
    return iter(lambda: list(itertools.islice(it, chunk_size)), [])


@dataclass
class PipelineOverrides:
    chunk_iterable: ChunkIterableFn = chunk_iterable
    """将输入可迭代对象按 `chunk_size` 切分为块的函数."""

    adaptive_executor_cls: Callable[..., Executor] = ThreadPoolExecutor
    """自适应并发默认使用的执行器类型(线程池)."""

    adaptive_min_parallel_tasks: int = 2
    """每层最小并行任务数阈值(小于该值将倾向于串行)."""

    adaptive_tuning: AdaptiveTuning | None = None
    """可选:自适应调优参数(将作为默认值,可能被策略覆盖)."""

    adaptive_policy: AdaptivePolicy | None = None
    """可选:自适应策略(用于定制并行决策/后端选择/任务池分配)."""

    adaptive_loadref_executor_factory: Callable[[], "LoadRefOperatorExecutor"] | None = None
    """可选:为 `LoadRef` 关联加载创建执行器的工厂函数."""

    parallelize_lookup_chunks: bool = False
    """是否允许 `lookup_chunk_size` 分片并行(默认关闭).

    注意:
    - 仅当 `parallel_mode="adaptive"` 时生效;`seq` 永不分片并行.
    - `lookup_chunk_size` 本身**不是**并行开关(它只表示分片大小).
    - 开启后会放大对外部系统(数据库/接口)的瞬时并发;全局在途帽 = 解析后的 `adaptive` `workers` `W`.
    - `loader_call` 回调可能直接发生在分片工作线程上(非主线程回放),订阅方须自行保证线程安全.
    """

    max_chunk_workers: int | None = None
    """可选:单步分片扇出上限(`None` 表示仅受全局在途帽 `W` 与分片数限制)."""

    stage_perf_counter_fn: Callable[[], float] | None = None
    """可选:阶段计时函数(默认使用系统计时)."""

    gc_collect_fn: Callable[[], int] | None = None
    """可选:`GC` 回收函数(用于注入/测试)."""

    sys_module: Any | None = None
    """可选:`sys` 模块注入点(用于测试或兼容性处理)."""

    warnings_module: Any | None = None
    """可选:`warnings` 模块注入点(用于测试或兼容性处理)."""


__all__ = (
    "ChunkIterableFn",
    "PipelineOverrides",
    "chunk_iterable",
)
