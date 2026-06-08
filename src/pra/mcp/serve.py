"""Entry point: serve the rebalancing-advisor MCP tools over stdio."""

from __future__ import annotations

from pra.mcp.tools import build_server


def main() -> None:
    build_server().serve()


if __name__ == "__main__":
    main()
