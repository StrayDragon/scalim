"""`workflow` 输入工件解析辅助.

说明:
- 统一处理 `workflow-managed` 输出与可见性校验.
- 磁盘工件形状在消费侧校验: 非映射/非预期值类型快速失败, 避免下游 `AttributeError`/`TypeError`.
- 运行时需兼容 `Python 3.6`.
"""

from ..sinks.memory import InMemoryCsv
from ..sinks.rows import InMemoryRows
from ..typedefs import RuntimeValue
from .artifacts import WorkflowArtifactsDirectory
from .errors import ScalimWorkflowConfigError
from .resources_base import ScalimWorkflowWriteError
from .resources_csv import WorkflowCsvInput
from .tabular_artifacts import WorkflowTabularInput


def _optional_str_keyed_mapping(
    value: RuntimeValue | None,
    *,
    artifact_id: str,
    error_prefix: str,
) -> dict[str, RuntimeValue]:
    """把磁盘工件窄化为 `str` 键映射(`None` 视为空映射).

    形状不符时快速失败: 工件由写入侧保证形状, 消费侧只做契约校验.
    """

    if value is None:
        return {}
    if not isinstance(value, dict):
        msg = f"{error_prefix!s} artifact {artifact_id!r} must be a mapping, got '{type(value).__name__}'"
        raise ScalimWorkflowWriteError(msg)
    normalized: dict[str, RuntimeValue] = {}
    for key, item in value.items():
        if not isinstance(key, str):
            msg = f"{error_prefix!s} artifact {artifact_id!r} must have string keys, got '{type(key).__name__}'"
            raise ScalimWorkflowWriteError(msg)
        normalized[key] = item
    return normalized


def _get_optional_workflow_artifact(
    *,
    artifacts_dir: WorkflowArtifactsDirectory,
    consumer_node_id: str,
    consumer_decl_order: int,
    input_node_id: str,
    artifact_id: str,
) -> RuntimeValue | None:
    path_prefix = f"workflow.runs.{int(consumer_decl_order)}"
    try:
        return artifacts_dir.get_optional(str(consumer_node_id), str(input_node_id), str(artifact_id))
    except ValueError as exc:
        raise ScalimWorkflowConfigError(str(exc), path=f"{path_prefix}.input_node_id") from exc


def _resolve_workflow_output_binding(
    *,
    artifacts_dir: WorkflowArtifactsDirectory,
    consumer_node_id: str,
    consumer_decl_order: int,
    input_node_id: str,
    input_output_id: str,
    error_prefix: str,
) -> tuple[str, bool, str]:
    outputs_obj = _get_optional_workflow_artifact(
        artifacts_dir=artifacts_dir,
        consumer_node_id=str(consumer_node_id),
        consumer_decl_order=int(consumer_decl_order),
        input_node_id=str(input_node_id),
        artifact_id="outputs",
    )
    if outputs_obj is None:
        msg = f"{error_prefix!s} requires demand outputs mapping: input_node_id={str(input_node_id)!r}"
        raise ScalimWorkflowWriteError(msg)

    outputs = _optional_str_keyed_mapping(outputs_obj, artifact_id="outputs", error_prefix=error_prefix)
    output_id = str(input_output_id)
    output_in_mapping = output_id in outputs
    output_path = str(outputs.get(output_id) or "")
    return output_id, bool(output_in_mapping), output_path


def resolve_workflow_input_csv(
    *,
    artifacts_dir: WorkflowArtifactsDirectory,
    consumer_node_id: str,
    consumer_decl_order: int,
    input_node_id: str,
    input_output_id: str,
    error_prefix: str,
) -> WorkflowCsvInput:
    output_id, output_in_mapping, output_path = _resolve_workflow_output_binding(
        artifacts_dir=artifacts_dir,
        consumer_node_id=str(consumer_node_id),
        consumer_decl_order=int(consumer_decl_order),
        input_node_id=str(input_node_id),
        input_output_id=str(input_output_id),
        error_prefix=str(error_prefix),
    )

    mem_map_obj = _get_optional_workflow_artifact(
        artifacts_dir=artifacts_dir,
        consumer_node_id=str(consumer_node_id),
        consumer_decl_order=int(consumer_decl_order),
        input_node_id=str(input_node_id),
        artifact_id="in_memory_csv_outputs",
    )
    mem_map = _optional_str_keyed_mapping(mem_map_obj, artifact_id="in_memory_csv_outputs", error_prefix=error_prefix)
    csv_artifact = mem_map.get(output_id)
    if isinstance(csv_artifact, (str, InMemoryCsv)):
        return csv_artifact

    if output_path:
        if not str(output_path).lower().endswith(".csv"):
            msg = f"workflow writes currently only supports CSV outputs: output_path={str(output_path)!r}"
            raise ScalimWorkflowWriteError(msg)
        return output_path
    if output_in_mapping:
        msg = f"Missing workflow-managed in-memory CSV artifact: input_node_id={str(input_node_id)!r}, output_id={output_id!r}"
        raise ScalimWorkflowWriteError(msg)
    msg = f"Unknown demand output id: input_node_id={str(input_node_id)!r}, output_id={output_id!r}"
    raise ScalimWorkflowWriteError(msg)


def resolve_workflow_input_tabular(
    *,
    artifacts_dir: WorkflowArtifactsDirectory,
    consumer_node_id: str,
    consumer_decl_order: int,
    input_node_id: str,
    input_output_id: str,
    error_prefix: str,
) -> WorkflowTabularInput:
    output_id, output_in_mapping, output_path = _resolve_workflow_output_binding(
        artifacts_dir=artifacts_dir,
        consumer_node_id=str(consumer_node_id),
        consumer_decl_order=int(consumer_decl_order),
        input_node_id=str(input_node_id),
        input_output_id=str(input_output_id),
        error_prefix=str(error_prefix),
    )

    rows_map_obj = _get_optional_workflow_artifact(
        artifacts_dir=artifacts_dir,
        consumer_node_id=str(consumer_node_id),
        consumer_decl_order=int(consumer_decl_order),
        input_node_id=str(input_node_id),
        artifact_id="in_memory_rows_outputs",
    )
    rows_map = _optional_str_keyed_mapping(rows_map_obj, artifact_id="in_memory_rows_outputs", error_prefix=error_prefix)
    rows_artifact = rows_map.get(output_id)
    if isinstance(rows_artifact, (str, InMemoryCsv, InMemoryRows)):
        return rows_artifact

    try:
        return resolve_workflow_input_csv(
            artifacts_dir=artifacts_dir,
            consumer_node_id=str(consumer_node_id),
            consumer_decl_order=int(consumer_decl_order),
            input_node_id=str(input_node_id),
            input_output_id=str(input_output_id),
            error_prefix=str(error_prefix),
        )
    except ScalimWorkflowWriteError:
        if output_in_mapping and not output_path:
            msg = f"Missing workflow-managed tabular artifact: input_node_id={str(input_node_id)!r}, output_id={output_id!r}"
            raise ScalimWorkflowWriteError(msg) from None
        raise


def resolve_workflow_output_export_header(
    *,
    artifacts_dir: WorkflowArtifactsDirectory,
    consumer_node_id: str,
    consumer_decl_order: int,
    input_node_id: str,
    input_output_id: str,
) -> tuple[str, ...] | None:
    path_prefix = f"workflow.runs.{int(consumer_decl_order)}"
    try:
        headers_obj = artifacts_dir.get_optional(str(consumer_node_id), str(input_node_id), "in_memory_csv_export_headers")
    except ValueError as exc:
        raise ScalimWorkflowConfigError(str(exc), path=f"{path_prefix}.input_node_id") from exc

    headers_map = _optional_str_keyed_mapping(headers_obj, artifact_id="in_memory_csv_export_headers", error_prefix=path_prefix)
    header = headers_map.get(str(input_output_id))
    if not isinstance(header, (tuple, list)):
        return None
    return tuple(str(x) for x in header)


__all__ = (
    "resolve_workflow_input_csv",
    "resolve_workflow_input_tabular",
    "resolve_workflow_output_export_header",
)
