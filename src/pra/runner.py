"""Orchestration: simulate every strategy across all market scenarios."""

from __future__ import annotations

import json
from pathlib import Path

from pra.data.market import Market, generate
from pra.models.portfolio import simulate
from pra.types import DataSpec, Strategy, StrategyResult

_KEYS = (
    "net_terminal_wealth",
    "tracking_error",
    "annual_turnover",
    "tax_drag",
    "net_sharpe",
    "max_weight",
)


def evaluate(strategy: Strategy, market: Market, spec: DataSpec) -> StrategyResult:
    acc = dict.fromkeys(_KEYS, 0.0)
    n = market.returns.shape[0]
    for s in range(n):
        m = simulate(strategy, market.returns[s], market.target, spec)
        for key in _KEYS:
            acc[key] += m[key]
    return StrategyResult(
        strategy=strategy,
        net_terminal_wealth=acc["net_terminal_wealth"] / n,
        tracking_error=acc["tracking_error"] / n,
        annual_turnover=acc["annual_turnover"] / n,
        tax_drag=acc["tax_drag"] / n,
        net_sharpe=acc["net_sharpe"] / n,
        max_weight=acc["max_weight"] / n,
        n_scenarios=n,
    )


def run(out_dir: Path, spec: DataSpec) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    market = generate(spec)
    results = [evaluate(s, market, spec) for s in Strategy]
    summary = {
        "spec": spec.model_dump(),
        "mu": market.mu.tolist(),
        "sigma": market.sigma.tolist(),
        "results": [r.model_dump() for r in results],
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str))

    try:
        from pra.viz.charts import render_all

        render_all(results, market.target, Path("results/figures"))
    except Exception as exc:
        summary["chart_error"] = str(exc)
        raise
    return summary
