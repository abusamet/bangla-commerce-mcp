# SPDX-License-Identifier: MIT
"""Protocol-level tests for the MCP stdio server."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bangla_commerce_mcp.server import handle_message  # noqa: E402


def rpc(method: str, params: dict | None = None, request_id: int = 1) -> dict:
    message: dict = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


class TestProtocol(unittest.TestCase):
    def test_initialize_echoes_supported_version(self) -> None:
        response = handle_message(rpc("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0"},
        }))
        assert response is not None
        result = response["result"]
        self.assertEqual(result["protocolVersion"], "2024-11-05")
        self.assertEqual(result["capabilities"], {"tools": {}})
        self.assertEqual(result["serverInfo"]["name"], "bangla-commerce-mcp")
        self.assertTrue(result["serverInfo"]["version"])

    def test_initialize_unknown_version_negotiates_default(self) -> None:
        response = handle_message(rpc("initialize",
                                      {"protocolVersion": "1999-01-01"}))
        assert response is not None
        self.assertEqual(response["result"]["protocolVersion"], "2024-11-05")

    def test_initialized_notification_gets_no_response(self) -> None:
        self.assertIsNone(handle_message(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        ))

    def test_ping(self) -> None:
        response = handle_message(rpc("ping"))
        assert response is not None
        self.assertEqual(response["result"], {})

    def test_tools_list_has_five_tools_with_schemas(self) -> None:
        response = handle_message(rpc("tools/list"))
        assert response is not None
        tools = response["result"]["tools"]
        self.assertEqual(
            [tool["name"] for tool in tools],
            ["parse_order_message", "validate_bd_phone", "delivery_zone",
             "missing_order_fields", "format_bdt"],
        )
        for tool in tools:
            self.assertTrue(tool["description"])
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertTrue(tool["inputSchema"]["required"])

    def test_unknown_method_is_minus_32601(self) -> None:
        response = handle_message(rpc("resources/list"))
        assert response is not None
        self.assertEqual(response["error"]["code"], -32601)

    def test_tools_call_missing_name_is_minus_32602(self) -> None:
        response = handle_message(rpc("tools/call", {"arguments": {}}))
        assert response is not None
        self.assertEqual(response["error"]["code"], -32602)

    def test_tools_call_unknown_tool_is_minus_32602(self) -> None:
        response = handle_message(rpc("tools/call", {
            "name": "nope", "arguments": {},
        }))
        assert response is not None
        self.assertEqual(response["error"]["code"], -32602)

    def test_tools_call_bad_arguments_is_tool_error(self) -> None:
        response = handle_message(rpc("tools/call", {
            "name": "parse_order_message", "arguments": {"text": ""},
        }))
        assert response is not None
        self.assertTrue(response["result"]["isError"])

    def test_tools_call_returns_text_and_structured_content(self) -> None:
        response = handle_message(rpc("tools/call", {
            "name": "format_bdt", "arguments": {"amount": 120000},
        }))
        assert response is not None
        result = response["result"]
        self.assertFalse(result["isError"])
        self.assertEqual(result["structuredContent"]["formatted"], "৳1,20,000")
        parsed_text = json.loads(result["content"][0]["text"])
        self.assertEqual(parsed_text["in_words"], "1.2 lakh taka")


class TestStdioRoundTrip(unittest.TestCase):
    def test_subprocess_stdio_round_trip(self) -> None:
        src = Path(__file__).resolve().parents[1] / "src"
        env = {**os.environ, "PYTHONPATH": str(src)}
        requests = [
            rpc("initialize", {"protocolVersion": "2024-11-05",
                               "capabilities": {},
                               "clientInfo": {"name": "t", "version": "0"}}),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            rpc("tools/call", {
                "name": "validate_bd_phone",
                "arguments": {"phone": "০১৭১২৩৪৫৬৭৮"},
            }, request_id=2),
            rpc("ping", request_id=3),
        ]
        proc = subprocess.run(
            [sys.executable, "-m", "bangla_commerce_mcp"],
            input="\n".join(json.dumps(r) for r in requests) + "\n",
            capture_output=True, text=True, env=env, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        lines = [json.loads(line) for line in proc.stdout.splitlines()]
        # Notification produced no line: 4 requests -> 3 responses.
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["result"]["serverInfo"]["name"],
                         "bangla-commerce-mcp")
        phone = lines[1]["result"]["structuredContent"]
        self.assertTrue(phone["valid"])
        self.assertEqual(phone["normalized"], "+8801712345678")
        self.assertEqual(lines[2]["result"], {})

    def test_subprocess_parse_error_line(self) -> None:
        src = Path(__file__).resolve().parents[1] / "src"
        env = {**os.environ, "PYTHONPATH": str(src)}
        proc = subprocess.run(
            [sys.executable, "-m", "bangla_commerce_mcp"],
            input="this is not json\n",
            capture_output=True, text=True, env=env, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        response = json.loads(proc.stdout.strip())
        self.assertEqual(response["error"]["code"], -32700)
        self.assertIsNone(response["id"])


if __name__ == "__main__":
    unittest.main()
