"""Minimal Model Context Protocol server over JSON-RPC on stdio."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

Handler = Callable[[dict[str, Any]], Any]


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Handler


@dataclass
class McpServer:
    name: str
    version: str
    tools: dict[str, Tool] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)

    def register(
        self, name: str, description: str, input_schema: dict[str, Any], handler: Handler
    ) -> None:
        self.tools[name] = Tool(name, description, input_schema, handler)
        self.order.append(name)

    def handle(self, req: dict[str, Any]) -> dict[str, Any]:
        rid = req.get("id")
        method = req.get("method")
        if method == "initialize":
            return _ok(
                rid,
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": self.name, "version": self.version},
                },
            )
        if method == "tools/list":
            return _ok(
                rid,
                {
                    "tools": [
                        {
                            "name": t.name,
                            "description": t.description,
                            "inputSchema": t.input_schema,
                        }
                        for t in (self.tools[n] for n in self.order)
                    ]
                },
            )
        if method == "tools/call":
            params = req.get("params") or {}
            name = params.get("name")
            tool = self.tools.get(str(name))
            if tool is None:
                return _err(rid, -32602, f"unknown tool: {name}")
            try:
                result = tool.handler(params.get("arguments") or {})
            except Exception as exc:
                return _err(rid, -32603, f"{type(exc).__name__}: {exc}")
            return _ok(rid, {"content": [{"type": "text", "text": json.dumps(result)}]})
        return _err(rid, -32601, f"method not found: {method}")

    def serve(self, stdin: Any = sys.stdin, stdout: Any = sys.stdout) -> None:
        for raw in stdin:
            line = raw.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                stdout.write(json.dumps(_err(None, -32700, f"parse error: {exc}")) + "\n")
                stdout.flush()
                continue
            stdout.write(json.dumps(self.handle(req)) + "\n")
            stdout.flush()


def _ok(rid: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}
