from .....events import EventType
from .....planning.operators import OperatorType
from ...runtime.runtime import ExecutionRuntime
from .stage_write_clock import StageWriteClock


def init_stage_span_tracking(
    runtime: ExecutionRuntime,
) -> tuple[bool, dict[str, float], dict[str, str]]:
    wants_stage_spans = runtime.instrumentation.wants(EventType.STAGE_SPAN)
    if not wants_stage_spans:
        return False, {}, {}

    stage_durations = {"loader": 0.0, "compute": 0.0, "write": 0.0}
    stage_map: dict[str, str] = {
        OperatorType.LOAD.value: "loader",
        OperatorType.LOAD_REF.value: "loader",
        OperatorType.COMPUTE.value: "compute",
        OperatorType.WRITE_COLUMN.value: "write",
        OperatorType.WRITE_ROW.value: "write",
        OperatorType.RELEASE.value: "write",
    }
    return wants_stage_spans, stage_durations, stage_map


def attach_write_clock(runtime: ExecutionRuntime, clock: StageWriteClock | None) -> None:
    runtime.write_stage_clock = clock


def get_write_clock(runtime: ExecutionRuntime) -> StageWriteClock | None:
    # 测试桩/适配器可能不携带该属性: 取不到即视为未启用(等价于 `None`).
    clock = getattr(runtime, "write_stage_clock", None)  # pragma: allow-dynattr optional-interface: duck-typed runtime 测试桩
    return clock if isinstance(clock, StageWriteClock) else None


__all__ = ()
