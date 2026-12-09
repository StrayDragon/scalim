"""`workflow` 输入工件形状校验回归测试.

历史实现用 `cast` 把磁盘工件的 `RuntimeValue | None` 直接断言为映射类型,
形状不符时会在下游 `in`/`.get()` 处抛 `AttributeError`. 现在消费侧做显式契约校验.
"""

import pytest

from scalim.workflow import execute as workflow_execute_mod
from scalim.workflow import input_artifacts as ia_mod
from scalim.workflow.resources_base import ScalimWorkflowWriteError


def test_optional_str_keyed_mapping_none_returns_empty() -> None:
    assert ia_mod._optional_str_keyed_mapping(None, artifact_id="x", error_prefix="p") == {}  # noqa: SLF001


def test_optional_str_keyed_mapping_rejects_non_mapping() -> None:
    with pytest.raises(ScalimWorkflowWriteError, match="artifact 'x' must be a mapping, got 'list'"):
        ia_mod._optional_str_keyed_mapping(["bad"], artifact_id="x", error_prefix="p")  # noqa: SLF001


def test_optional_str_keyed_mapping_rejects_non_str_keys() -> None:
    with pytest.raises(ScalimWorkflowWriteError, match="artifact 'x' must have string keys, got 'int'"):
        ia_mod._optional_str_keyed_mapping({1: "v"}, artifact_id="x", error_prefix="p")  # noqa: SLF001


def test_optional_str_keyed_mapping_normalizes_valid_mapping() -> None:
    assert ia_mod._optional_str_keyed_mapping({"a": 1}, artifact_id="x", error_prefix="p") == {"a": 1}  # noqa: SLF001


def test_resolve_workflow_input_csv_rejects_malformed_memory_map() -> None:
    from scalim.spec.ir._workflow import WorkflowArtifactsIr, WorkflowIr, WorkflowOptionsIr

    workflow_ir = WorkflowIr(
        nodes=(),
        edges=(),
        options=WorkflowOptionsIr(max_concurrency=1, failure_policy="all_fail"),
        resources=(),
        artifacts=WorkflowArtifactsIr(slots_by_node_id={}),
    )
    artifacts_dir = workflow_execute_mod.WorkflowArtifactsDirectory(workflow_ir)
    artifacts_dir.publish("a", "outputs", {"detail": "./out.csv"})
    artifacts_dir.publish("a", "in_memory_csv_outputs", ["not-a-mapping"])

    with pytest.raises(ScalimWorkflowWriteError, match="in_memory_csv_outputs' must be a mapping"):
        _ = workflow_execute_mod._resolve_workflow_input_csv(
            artifacts_dir=artifacts_dir,
            consumer_node_id="a",
            consumer_decl_order=0,
            input_node_id="a",
            input_output_id="detail",
            error_prefix="write node",
        )


def test_resolve_workflow_output_export_header_ignores_malformed_header() -> None:
    from scalim.spec.ir._workflow import WorkflowArtifactsIr, WorkflowIr, WorkflowOptionsIr

    workflow_ir = WorkflowIr(
        nodes=(),
        edges=(),
        options=WorkflowOptionsIr(max_concurrency=1, failure_policy="all_fail"),
        resources=(),
        artifacts=WorkflowArtifactsIr(slots_by_node_id={}),
    )
    artifacts_dir = workflow_execute_mod.WorkflowArtifactsDirectory(workflow_ir)
    artifacts_dir.publish("a", "in_memory_csv_export_headers", {"detail": "not-a-tuple"})

    assert (
        workflow_execute_mod._resolve_workflow_output_export_header(
            artifacts_dir=artifacts_dir,
            consumer_node_id="a",
            consumer_decl_order=0,
            input_node_id="a",
            input_output_id="detail",
        )
        is None
    )


__all__ = ()
