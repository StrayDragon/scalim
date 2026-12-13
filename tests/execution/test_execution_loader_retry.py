"""Loader retry 生命周期测试.

`@llmanspec:req:r1120`
"""

from typing import List, Optional, Set

import pytest

from scalim.events import Event, EventType
from scalim.execution.loader_retry import (
    CALLSITE_LOAD,
    LoaderRetryPolicies,
    LoaderRetryPolicy,
    call_with_loader_retry,
)
from scalim.execution.runtime_bindings import RuntimeBindings
from scalim.execution import ExecutionRequest, ExportLayout, OutputSpec, run_ir
from scalim.ob.observer import Observer
from scalim.sinks.memory import InMemoryRowDataSink
from scalim.spec.ir import DemandIr
from scalim.spec.ir import FieldIr
from scalim.spec.ir import MainSourceIr, RuntimeHandleIdIr


class _CaptureObserver(Observer):
    def __init__(self) -> None:
        self.event_types: Optional[Set[str]] = {EventType.LOADER_RETRY, EventType.ERROR}
        self.events: List[Event] = []

    def on_event(self, event: Event) -> None:
        self.events.append(event)


class _TransientError(RuntimeError):
    pass


class _CaptureInstrumentation:
    def __init__(self) -> None:
        self.events: list[str] = []

    def wants(self, _event_type: str) -> bool:
        return True

    def emit_loader_retry(self, **_kwargs: object) -> None:
        self.events.append("retry")

    def emit_error(self, _exc: Exception, _context: dict[str, object]) -> None:
        self.events.append("error")


def test_run_ir_retries_main_source_and_emits_loader_retry_event() -> None:
    calls = {"n": 0}

    def _loader() -> List[dict]:
        calls["n"] += 1
        if calls["n"] == 1:
            raise _TransientError("flaky")
        return [{"order_id": 1}]

    def _should_retry(exc: Exception, _ctx) -> bool:  # type: ignore[no-untyped-def]
        return isinstance(exc, _TransientError)

    main_source = MainSourceIr(source_id="orders", loader_ref=RuntimeHandleIdIr(handle_id="orders.loader"))
    demand_ir = DemandIr.from_irs(
        sources=[],
        fields=[FieldIr(field_id="order_id", name="Order ID", source_id=main_source.source_id)],
        main_source=main_source,
    )

    observer = _CaptureObserver()
    sink = InMemoryRowDataSink()
    policy = LoaderRetryPolicy(
        enabled=True,
        should_retry=_should_retry,
        max_attempts=3,
        max_elapsed_seconds=10.0,
        backoff="fixed",
        base_delay_seconds=0.0,
        max_delay_seconds=0.0,
        jitter=False,
    )
    request = ExecutionRequest(
        export_layout=ExportLayout(field_ids=("order_id",), header_names=None),
        output=OutputSpec(path=None),
        sink=sink,
        components=[observer],
        loader_retry=LoaderRetryPolicies(default=policy),
        runtime_bindings=RuntimeBindings(main_source_loaders={"orders": _loader}),
    )

    result = run_ir(demand_ir, request)

    assert result.total_rows == 1
    assert sink.get_data() == [{"order_id": 1}]
    assert calls["n"] == 2

    retry_events = [e for e in observer.events if e.event_type == EventType.LOADER_RETRY]
    error_events = [e for e in observer.events if e.event_type == EventType.ERROR]
    assert len(retry_events) == 1
    assert error_events == []
    assert retry_events[0].payload.callsite == "main_source"
    assert retry_events[0].payload.attempt_num == 1


def test_run_ir_retry_give_up_emits_single_error_event() -> None:
    calls = {"n": 0}

    def _loader() -> List[dict]:
        calls["n"] += 1
        raise _TransientError("flaky")

    def _should_retry(exc: Exception, _ctx) -> bool:  # type: ignore[no-untyped-def]
        return isinstance(exc, _TransientError)

    main_source = MainSourceIr(source_id="orders", loader_ref=RuntimeHandleIdIr(handle_id="orders.loader"))
    demand_ir = DemandIr.from_irs(
        sources=[],
        fields=[FieldIr(field_id="order_id", name="Order ID", source_id=main_source.source_id)],
        main_source=main_source,
    )

    observer = _CaptureObserver()
    sink = InMemoryRowDataSink()
    policy = LoaderRetryPolicy(
        enabled=True,
        should_retry=_should_retry,
        max_attempts=2,
        max_elapsed_seconds=10.0,
        backoff="fixed",
        base_delay_seconds=0.0,
        max_delay_seconds=0.0,
        jitter=False,
    )
    request = ExecutionRequest(
        export_layout=ExportLayout(field_ids=("order_id",), header_names=None),
        output=OutputSpec(path=None),
        sink=sink,
        components=[observer],
        loader_retry=LoaderRetryPolicies(default=policy),
        runtime_bindings=RuntimeBindings(main_source_loaders={"orders": _loader}),
    )

    with pytest.raises(_TransientError, match="flaky"):
        _ = run_ir(demand_ir, request)

    assert calls["n"] == 2
    retry_events = [e for e in observer.events if e.event_type == EventType.LOADER_RETRY]
    error_events = [e for e in observer.events if e.event_type == EventType.ERROR]

    assert len(retry_events) == 1
    assert len(error_events) == 1
    assert error_events[0].payload.context["attempt_num"] == 2
    assert error_events[0].payload.context["retry_reason"] == "max_attempts_exceeded"


def test_disabled_retry_is_direct_passthrough() -> None:
    """直通边：禁用重试时不重试，异常直接传播."""
    calls: list[int] = []
    instrumentation = _CaptureInstrumentation()

    def _call() -> list[dict]:
        calls.append(1)
        raise _TransientError("boom")

    with pytest.raises(_TransientError, match="boom"):
        call_with_loader_retry(
            call=_call,
            instrumentation=instrumentation,
            policy=LoaderRetryPolicy.disabled(),
            loader_name="orders",
            callsite=CALLSITE_LOAD,
        )
    assert calls == [1]
    assert instrumentation.events == []


def test_invalid_retry_policy_fails_before_loader_call() -> None:
    """配置错误边：策略构造期 fail-fast，早于 call_with_loader_retry；loader 不得被调用."""
    calls: list[int] = []

    def _call() -> list[dict]:
        calls.append(1)
        return []

    # 策略在参数求值时构造并 fail-fast，call_with_loader_retry 不会被进入.
    with pytest.raises(ValueError, match="enabled=true requires should_retry"):
        call_with_loader_retry(
            call=_call,
            instrumentation=None,
            policy=LoaderRetryPolicy(enabled=True),
            loader_name="orders",
            callsite=CALLSITE_LOAD,
        )
    assert calls == []


def test_generator_iteration_error_is_not_retried() -> None:
    """流式返回边：generator 迭代异常直接传播，不重新调用 loader."""
    calls: list[int] = []

    def _loader() -> object:
        calls.append(1)

        def _gen():
            yield {"order_id": 1}
            raise _TransientError("stream")

        return _gen()

    def _should_retry(_exc: Exception, _ctx) -> bool:  # type: ignore[no-untyped-def]
        return True

    policy = LoaderRetryPolicy(
        enabled=True,
        should_retry=_should_retry,
        max_attempts=3,
        max_elapsed_seconds=10.0,
        backoff="fixed",
        base_delay_seconds=0.0,
        max_delay_seconds=0.0,
        jitter=False,
    )
    result = call_with_loader_retry(
        call=_loader,
        instrumentation=None,
        policy=policy,
        loader_name="orders",
        callsite=CALLSITE_LOAD,
    )
    with pytest.raises(_TransientError, match="stream"):
        _ = list(result)  # type: ignore[arg-type]
    assert calls == [1]
