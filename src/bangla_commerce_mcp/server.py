# SPDX-License-Identifier: MIT
"""Minimal Model Context Protocol server over stdio (JSON-RPC 2.0).

Newline-delimited JSON on stdin/stdout, as MCP stdio transport requires.
Only the tools capability is offered; there are no resources or prompts
endpoints. All diagnostics go to stderr so stdout stays protocol-clean.
"""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from . import __version__
from .tools import call_tool, list_tools

SUPPORTED_PROTOCOL_VERSIONS = ("2024-11-05", "2025-03-26", "2025-06-18")
DEFAULT_PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "bangla-commerce-mcp"


def _result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def handle_message(message: Any) -> dict[str, Any] | None:
    """Handle one decoded JSON-RPC message.

    Returns the response dict, or None for notifications (which must not
    be answered).
    """
    if not isinstance(message, dict):
        return _error(None, -32600, "Invalid Request: expected an object")
    method = message.get("method")
    request_id = message.get("id")
    is_notification = "id" not in message
    if not isinstance(method, str):
        if is_notification:
            return None
        return _error(request_id, -32600, "Invalid Request: missing method")
    if is_notification or method.startswith("notifications/"):
        return None

    params = message.get("params") or {}
    if not isinstance(params, dict):
        return _error(request_id, -32602, "Invalid params: expected an object")

    if method == "initialize":
        requested = params.get("protocolVersion")
        negotiated = (
            requested if requested in SUPPORTED_PROTOCOL_VERSIONS
            else DEFAULT_PROTOCOL_VERSION
        )
        return _result(request_id, {
            "protocolVersion": negotiated,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": __version__},
        })
    if method == "ping":
        return _result(request_id, {})
    if method == "tools/list":
        return _result(request_id, {"tools": list_tools()})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not name:
            return _error(request_id, -32602,
                          "Invalid params: 'name' must be a non-empty string")
        if not isinstance(arguments, dict):
            return _error(request_id, -32602,
                          "Invalid params: 'arguments' must be an object")
        try:
            return _result(request_id, call_tool(name, arguments))
        except KeyError:
            return _error(request_id, -32602, f"Unknown tool: {name}")
    return _error(request_id, -32601, f"Method not found: {method}")


def serve(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run the stdio server loop until stdin closes."""
    source = stdin if stdin is not None else sys.stdin
    sink = stdout if stdout is not None else sys.stdout
    for line in source:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response: dict[str, Any] | None = _error(
                None, -32700, "Parse error: invalid JSON"
            )
        else:
            response = handle_message(message)
        if response is not None:
            sink.write(json.dumps(response, ensure_ascii=False) + "\n")
            sink.flush()
    return 0
