"""Rebalancing-advisor tools wired onto an MCP server, over a fixture portfolio."""

from __future__ import annotations

from typing import Any

import numpy as np

from pra.mcp.server import McpServer
from pra.models.portfolio import _desired_weights
from pra.types import Strategy

# a small fixture portfolio: equal-weight target, drifted current holdings
_TARGET = np.array([0.20, 0.20, 0.20, 0.20, 0.20])
_HOLDINGS = np.array([0.31, 0.24, 0.18, 0.15, 0.12])  # drifted, sums to 1
_BASIS = np.array([0.20, 0.20, 0.20, 0.20, 0.20])  # cost basis (bought at target)
_NAMES = ["equities", "bonds", "reits", "commodities", "cash"]


def build_server(band: float = 0.04, tax_rate: float = 0.20) -> McpServer:
    srv = McpServer("portfolio-rebalancing-advisor", "0.5.0")

    srv.register(
        "get_portfolio",
        "Return the fixture portfolio: holdings, target, basis.",
        {"type": "object", "properties": {}},
        lambda _a: {
            "assets": _NAMES,
            "holdings": _HOLDINGS.tolist(),
            "target": _TARGET.tolist(),
            "basis": _BASIS.tolist(),
        },
    )

    srv.register(
        "compute_drift",
        "Per-asset deviation from target and the max drift.",
        {"type": "object", "properties": {}},
        lambda _a: {
            "drift": (_HOLDINGS - _TARGET).tolist(),
            "max_drift": float(np.max(np.abs(_HOLDINGS - _TARGET))),
            "breached_band": bool(np.max(np.abs(_HOLDINGS - _TARGET)) > band),
        },
    )

    def _propose(args: dict[str, Any]) -> dict[str, Any]:
        strat = Strategy(str(args.get("strategy", Strategy.THRESHOLD.value)))
        wd = _desired_weights(strat, _HOLDINGS, _TARGET, band)
        if wd is None:
            return {"action": "hold", "trades": [0.0] * len(_NAMES)}
        trades = (wd - _HOLDINGS).tolist()
        return {"action": "rebalance", "desired_weights": wd.tolist(), "trades": trades}

    srv.register(
        "propose_rebalance",
        "Propose trades to rebalance under a chosen strategy.",
        {
            "type": "object",
            "properties": {"strategy": {"type": "string", "enum": [s.value for s in Strategy]}},
            "required": ["strategy"],
        },
        _propose,
    )

    def _tax(args: dict[str, Any]) -> dict[str, Any]:
        wd = _desired_weights(Strategy.THRESHOLD, _HOLDINGS, _TARGET, band)
        if wd is None:
            return {"estimated_tax": 0.0}
        trades = wd - _HOLDINGS
        tax = 0.0
        for i, tr in enumerate(trades):
            if tr < 0 and _HOLDINGS[i] > 0:
                gain = (-tr) * (1.0 - _BASIS[i] / _HOLDINGS[i])
                tax += tax_rate * max(0.0, gain)
        return {"estimated_tax": float(tax), "tax_rate": tax_rate}

    srv.register(
        "tax_impact",
        "Estimate the realised-gains tax of a full rebalance.",
        {"type": "object", "properties": {}},
        _tax,
    )

    srv.register(
        "risk_metrics",
        "Concentration metrics for the current holdings.",
        {"type": "object", "properties": {}},
        lambda _a: {
            "max_weight": float(_HOLDINGS.max()),
            "herfindahl": float(np.sum(_HOLDINGS**2)),
            "effective_assets": float(1.0 / np.sum(_HOLDINGS**2)),
        },
    )

    return srv
