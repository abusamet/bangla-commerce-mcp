# SPDX-License-Identifier: MIT
"""Command-line entry point: stdio MCP server plus human helpers."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .server import serve
from .tools import list_tools


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. With no flags, serves MCP over stdio."""
    parser = argparse.ArgumentParser(
        prog="bangla-commerce-mcp",
        description=(
            "Model Context Protocol server giving AI agents Bangladesh "
            "commerce tools (Bangla/Banglish order parsing, BD phone "
            "validation, delivery zone, missing-field questions, BDT "
            "formatting). With no flags it serves MCP over stdio."
        ),
    )
    parser.add_argument("--version", action="version",
                        version=f"bangla-commerce-mcp {__version__}")
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="print the MCP tool definitions as JSON and exit",
    )
    args = parser.parse_args(argv)
    if args.list_tools:
        json.dump({"tools": list_tools()}, sys.stdout,
                  ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0
    return serve()


if __name__ == "__main__":
    raise SystemExit(main())
