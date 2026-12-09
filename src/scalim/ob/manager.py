# region imports

import logging
import threading
from collections import deque
from typing import Any

from .._internal.utils.loader_result import LoaderResultPolicy, LoaderResultPolicyValue, parse_loader_result_policy
from ..events import Event, EventType, generate_run_id
from ._internal.common import (
    DEFAULT_MAX_RECORDED_EVENTS,
    CaptureOverflowPolicy,
    CaptureOverflowPolicyValue,
    ObserverManagerMode,
    ObserverManagerModeValue,
    ScalimObserverCaptureOverflowError,
    parse_capture_overflow_policy,
    parse_observer_manager_mode,
)
from ._internal.common import (
    OBSERVER_CLOSE_RAISED_EXCEPTION_WARNING as _OBSERVER_CLOSE_RAISED_EXCEPTION_WARNING,
)
from ._internal.common import (
    OBSERVER_RAISED_EXCEPTION_WARNING as _OBSERVER_RAISED_EXCEPTION_WARNING,
)
from ._internal.manager_capture import ObserverManagerCaptureMixin
from ._internal.manager_emit import ObserverManagerEmitMixin
from ._internal.manager_registry import ObserverManagerRegistryMixin
from ._internal.manager_state import ObserverManagerStateMixin
from .observer import Observer

# endregion

_logger = logging.getLogger(__name__)

OBSERVER_RAISED_EXCEPTION_WARNING = _OBSERVER_RAISED_EXCEPTION_WARNING
OBSERVER_CLOSE_RAISED_EXCEPTION_WARNING = _OBSERVER_CLOSE_RAISED_EXCEPTION_WARNING


class ObserverManager(
    ObserverManagerRegistryMixin,
    ObserverManagerStateMixin,
    ObserverManagerCaptureMixin,
    ObserverManagerEmitMixin,
):
    """`Observer` 管理器:注册观察者并分发事件.

    注意:请通过 `register`/`unregister`/`clear` 管理观察者;直接修改 `observers` 列表可能导致订阅缓存不同步.
    """

    observers: list[Observer] | None
    _has_observers: bool
    _supports_all: bool
    _supported_event_types: set[EventType] | None
    _observers_by_event_type: dict[EventType, tuple[Observer, ...]] | None
    _observers_for_unknown_event_type: tuple[Observer, ...]
    _capture_event_types: set[EventType] | None
    _capture_unknown_event_types: bool
    debug_mode: bool
    fallback_logger_enabled: bool
    loader_result_policy: LoaderResultPolicyValue
    loader_result_sample_size: int
    run_id: str
    _event_meta_defaults: dict[str, Any] | None
    mode: ObserverManagerModeValue
    max_recorded_events: int | None
    capture_overflow_policy: CaptureOverflowPolicyValue
    _lock: "threading.RLock"
    _diagnostic_warning_emitted: bool
    _seq: int
    _recorded_events: deque[Event] | None

    def __init__(
        self,
        observers: list[Observer] | None = None,
        *,
        enable_debugging: bool = False,
        fallback_logger_enabled: bool = False,
        loader_result_policy: LoaderResultPolicy = LoaderResultPolicy.FULL,
        loader_result_sample_size: int = 5,
        run_id: str | None = None,
        event_meta_defaults: dict[str, Any] | None = None,
        mode: ObserverManagerMode = ObserverManagerMode.PROCESS,
        max_recorded_events: int | None = DEFAULT_MAX_RECORDED_EVENTS,
        capture_overflow_policy: CaptureOverflowPolicy = CaptureOverflowPolicy.RAISE,
    ) -> None:
        self.observers = list(observers or [])
        self._has_observers = False
        self._supports_all = False
        self._supported_event_types = set()
        self._observers_by_event_type = {}
        self._observers_for_unknown_event_type = ()
        self._capture_event_types = None
        self._capture_unknown_event_types = False
        self.debug_mode = enable_debugging
        self.fallback_logger_enabled = fallback_logger_enabled
        self.loader_result_policy = self._normalize_loader_result_policy(loader_result_policy)
        self.loader_result_sample_size = max(1, loader_result_sample_size)
        self.run_id = run_id or generate_run_id()
        self._event_meta_defaults = dict(event_meta_defaults) if event_meta_defaults else None
        self.mode = self._normalize_mode(mode)
        self.max_recorded_events = self._normalize_max_recorded_events(max_recorded_events)
        self.capture_overflow_policy = self._normalize_capture_overflow_policy(capture_overflow_policy)
        self._lock = threading.RLock()
        self._diagnostic_warning_emitted = False
        self._seq = 0
        self._recorded_events = deque()
        self._rebuild_subscription_cache()

    def create_capture_manager(self) -> "ObserverManager":
        """派生一个仅捕获事件的 `ObserverManager`(不继承观察者注册)."""
        loader_result_policy_value = parse_loader_result_policy(self.loader_result_policy)
        capture_overflow_policy_value = parse_capture_overflow_policy(self.capture_overflow_policy)
        mode_value = parse_observer_manager_mode("capture")
        capture = type(self)(
            observers=None,
            enable_debugging=self.debug_mode,
            fallback_logger_enabled=self.fallback_logger_enabled,
            loader_result_policy=LoaderResultPolicy(loader_result_policy_value),
            loader_result_sample_size=self.loader_result_sample_size,
            run_id=self.run_id,
            event_meta_defaults=self._event_meta_defaults,
            mode=ObserverManagerMode(mode_value),
            max_recorded_events=self.max_recorded_events,
            capture_overflow_policy=CaptureOverflowPolicy(capture_overflow_policy_value),
        )
        capture._capture_event_types = set(self._supported_event_types or ())  # noqa: SLF001
        capture._capture_unknown_event_types = bool(self._observers_for_unknown_event_type)  # noqa: SLF001
        return capture


__all__ = (
    "ObserverManager",
    "ScalimObserverCaptureOverflowError",
)
