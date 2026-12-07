from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from typing import Any, cast

from scalim_cli import yaml_dsl as yaml_dsl_cli

from scalim import _project_constants


class CliDocsError(RuntimeError):
    pass


_CLI_DOCS_HELP_WIDTH = 100
_CLI_DOCS_HELP_MAX_POSITION = 28


TokenPath = tuple[str, ...]


class StableCliHelpFormatter(argparse.HelpFormatter):
    def __init__(self, prog: str) -> None:
        super().__init__(prog, width=_CLI_DOCS_HELP_WIDTH, max_help_position=_CLI_DOCS_HELP_MAX_POSITION)

    def _format_action_invocation(self, action: argparse.Action) -> str:
        # 固定 `Python <=3.12` 的选项渲染风格(`--long METAVAR, -s METAVAR`),
        # 避免 `3.13+` 的 `--long, -s METAVAR` 让受控产物随解释器版本漂移.
        if not action.option_strings:
            return super()._format_action_invocation(action)
        if action.nargs == 0:
            return ", ".join(action.option_strings)
        default = self._get_default_metavar_for_optional(action)
        args_string = self._format_args(action, default)
        return ", ".join(f"{option_string} {args_string}" for option_string in action.option_strings)


@dataclass
class CommandRecording:
    parsers: dict[TokenPath, argparse.ArgumentParser] = field(default_factory=dict)
    helps: dict[TokenPath, str] = field(default_factory=dict)


class RecordingSubparsers:
    def __init__(self, action: Any, *, recording: CommandRecording, prefix: TokenPath) -> None:
        self.action = action
        self.recording = recording
        self.prefix = prefix

    def add_parser(self, name: str, *args: Any, **kwargs: Any) -> argparse.ArgumentParser:
        parser = cast("argparse.ArgumentParser", self.action.add_parser(name, *args, **kwargs))  # pragma: allow-cast wrapper boundary
        token_path: TokenPath = (*self.prefix, name)

        # Ensure nested `add_subparsers()` calls continue recording.
        if isinstance(parser, RecordingArgumentParser):
            parser.recording = self.recording
            parser.recording_prefix = token_path

        help_text = str(kwargs.get("help") or "")
        if help_text:
            self.recording.helps[token_path] = help_text
        self.recording.parsers[token_path] = parser
        return parser


class RecordingArgumentParser(argparse.ArgumentParser):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("formatter_class", StableCliHelpFormatter)
        super().__init__(*args, **kwargs)
        self.recording = CommandRecording()
        self.recording_prefix: TokenPath = ()

    def add_subparsers(self, **kwargs: Any) -> RecordingSubparsers:  # ty: ignore[incompatible-method-override]  # 记录型 wrapper: 故意返回 RecordingSubparsers
        # Ensure all child parsers are also RecordingArgumentParser.
        if "parser_class" not in kwargs:
            kwargs["parser_class"] = RecordingArgumentParser
        action = super().add_subparsers(**kwargs)
        return RecordingSubparsers(action, recording=self.recording, prefix=self.recording_prefix)


def build_yaml_dsl_command_docs() -> list[dict[str, Any]]:
    root_parser = RecordingArgumentParser(prog=_project_constants.CLI_NAME, description="Scalim CLI")
    root_subparsers = root_parser.add_subparsers(dest="command")
    yaml_dsl_cli.register(root_subparsers)

    command_tokens = [
        ("yaml-dsl", "validate"),
        ("yaml-dsl", "schema", "validate"),
        ("yaml-dsl", "schema", "show"),
        ("yaml-dsl", "schema", "path"),
        ("yaml-dsl", "upsert-lsp-comment"),
    ]
    docs = []
    for tokens in command_tokens:
        parser = root_parser.recording.parsers.get(tokens)
        if parser is None:
            message = "CLI 解析器中缺少子命令: {}".format(" ".join(tokens))
            raise CliDocsError(message)
        help_text = root_parser.recording.helps.get(tokens, "") or ""
        docs.append(
            {
                "tokens": tokens,
                "help": help_text or parser.description or "",
                "usage": parser.format_usage().strip().replace("usage: ", "", 1),
                "help_full": parser.format_help().rstrip(),
            }
        )
    return docs
