"""Portfolio simulation with realised-gain taxes and transaction costs.

Each period: assets grow by their returns, then the strategy decides whether and
how to trade back toward the target. Sells realise capital gains (taxed) and all
trades pay a transaction cost; both leak out of the portfolio, which is what makes
frequent rebalancing expensive after tax.
"""

from __future__ import annotations

import numpy as np

from pra.types import DataSpec, Strategy


def _desired_weights(
    strategy: Strategy, w: np.ndarray, target: np.ndarray, band: float
) -> np.ndarray | None:
    """Return desired post-trade weights, or None to hold (no trade)."""
    max_dev = float(np.max(np.abs(w - target)))
    if strategy is Strategy.NO_REBALANCE:
        return None
    if strategy is Strategy.CALENDAR:
        return target
    if max_dev <= band:
        return None
    if strategy is Strategy.THRESHOLD:
        return target
    # TAX_AWARE: rebalance only to the edge of the tolerance band, not all the way
    # to target, which cuts turnover and the realised gains it triggers.
    dev = np.clip(w - target, -band / 2, band / 2)
    wd = target + dev
    out: np.ndarray = wd / wd.sum()
    return out


def simulate(
    strategy: Strategy, path: np.ndarray, target: np.ndarray, spec: DataSpec
) -> dict[str, float]:
    k = target.size
    v = target.copy()  # market value per asset, start total = 1.0
    basis = target.copy()  # cost basis per asset
    total_tax = 0.0
    total_turnover = 0.0
    dev_sq_sum = 0.0
    max_weight = float(target.max())
    values = [1.0]

    for p in range(path.shape[0]):
        v = v * (1.0 + path[p])
        total = v.sum()
        w = v / total
        dev_sq_sum += float(np.sum((w - target) ** 2))
        max_weight = max(max_weight, float(w.max()))

        wd = _desired_weights(strategy, w, target, spec.band)
        if wd is not None:
            desired = wd * total
            trades = desired - v
            # taxes on the sells
            tax = 0.0
            for i in range(k):
                if trades[i] < 0 and v[i] > 0:
                    sell = -trades[i]
                    gain = sell * (1.0 - basis[i] / v[i])
                    tax += spec.tax_rate * max(0.0, gain)
                    basis[i] -= sell * (basis[i] / v[i])
                elif trades[i] > 0:
                    basis[i] += trades[i]
            cost = spec.cost_rate * float(np.sum(np.abs(trades)))
            total_turnover += float(np.sum(np.abs(trades))) / 2.0 / total
            v = desired.copy()
            leak = tax + cost
            scale = (total - leak) / total
            v *= scale
            basis *= scale
            total_tax += tax
        values.append(float(v.sum()))

    vals = np.asarray(values)
    rets = vals[1:] / vals[:-1] - 1.0
    sharpe = float(np.mean(rets) / (np.std(rets) + 1e-12) * np.sqrt(12))
    years = path.shape[0] / 12.0
    return {
        "net_terminal_wealth": float(vals[-1]),
        "tracking_error": float(np.sqrt(dev_sq_sum / path.shape[0])),
        "annual_turnover": total_turnover / years,
        "tax_drag": total_tax,
        "net_sharpe": sharpe,
        "max_weight": max_weight,
    }
