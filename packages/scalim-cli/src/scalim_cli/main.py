import argparse
from typing import cast

from . import log as log_cmd
from . import yaml_dsl


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="scalim-cli", description="Scalim CLI")

    def _show_help(_args: argparse.Namespace) -> int:
        parser.print_help()
        return 2

    parser.set_defaults(func=_show_help)
    subparsers = parser.add_subparsers(dest="command")
    yaml_dsl.register(subparsers)
    log_cmd.register(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help()
        return 2
    return cast("int", func(args))  # pragma: allow-cast argparse dispatch boundary


if __name__ == "__main__":
    raise SystemExit(main())

__all__ = ()
