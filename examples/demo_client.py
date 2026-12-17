# SPDX-License-Identifier: MIT
"""Demo MCP client: spawns the server and calls its tools over stdio.

Run from the repository root:

    python examples/demo_client.py

Works installed (console script on PATH) or straight from a clone — if the
package is not importable it falls back to the local ``src/`` layout.
Sample data below is fictional.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def server_command() -> tuple[list[str], dict[str, str]]:
    """Return the command/env to launch the server from here."""
    env = dict(os.environ)
    src = Path(__file__).resolve().parents[1] / "src"
    if src.is_dir():
        env["PYTHONPATH"] = str(src) + os.pathsep + env.get("PYTHONPATH", "")
    return [sys.executable, "-m", "bangla_commerce_mcp"], env


def main() -> int:
    command, env = server_command()
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "demo-client", "version": "0.1.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "parse_order_message",
            "arguments": {"text": (
                "Apu amar nam Rahim Uddin, 2 ta lal panjabi size XL nibo, "
                "cash on delivery, thikana: house 5 road 2 Mirpur 10, "
                "phone 01712345678, dam 850 tk"
            )}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "missing_order_fields",
            "arguments": {"text": "apu 1 ta golapi saree nibo"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {
            "name": "format_bdt",
            "arguments": {"amount": 120000, "bangla_digits": True}}},
    ]
    proc = subprocess.run(
        command,
        input="\n".join(json.dumps(r, ensure_ascii=False) for r in requests),
        capture_output=True, text=True, env=env, timeout=30,
    )
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        return proc.returncode
    for line in proc.stdout.splitlines():
        response = json.loads(line)
        print(json.dumps(response, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
