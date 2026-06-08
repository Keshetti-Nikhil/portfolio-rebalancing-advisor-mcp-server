from pra.mcp.tools import build_server


def test_initialize() -> None:
    r = build_server().handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert r["result"]["protocolVersion"] == "2024-11-05"


def test_tools_list_has_five_tools() -> None:
    r = build_server().handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [t["name"] for t in r["result"]["tools"]]
    assert names == [
        "get_portfolio",
        "compute_drift",
        "propose_rebalance",
        "tax_impact",
        "risk_metrics",
    ]


def test_propose_rebalance_call() -> None:
    r = build_server().handle(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "propose_rebalance", "arguments": {"strategy": "threshold"}},
        }
    )
    import json

    payload = json.loads(r["result"]["content"][0]["text"])
    assert payload["action"] in ("hold", "rebalance")


def test_unknown_tool_errors() -> None:
    r = build_server().handle(
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "nope"}}
    )
    assert r["error"]["code"] == -32602


def test_unknown_method_errors() -> None:
    r = build_server().handle({"jsonrpc": "2.0", "id": 5, "method": "frob"})
    assert r["error"]["code"] == -32601
