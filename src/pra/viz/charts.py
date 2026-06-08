"""Six charts for the rebalancing bench. Palette 'Inbox Steel', unique here."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from cycler import cycler

from pra.types import StrategyResult

_COLORS = ("#2B2D42", "#8D99AE", "#EF233C", "#5C677D", "#D90429", "#A7B0BE")
_BG, _GRID, _ACCENT = "#FBFCFD", "#DDE3E8", "#EF233C"


def _style() -> None:
    matplotlib.rcParams.update(
        {
            "figure.facecolor": _BG,
            "axes.facecolor": _BG,
            "savefig.facecolor": _BG,
            "axes.edgecolor": _GRID,
            "axes.grid": True,
            "grid.color": _GRID,
            "grid.alpha": 0.6,
            "axes.prop_cycle": cycler(color=list(_COLORS)),
            "font.size": 10,
            "axes.titlesize": 13,
        }
    )


def render_all(results: list[StrategyResult], target: np.ndarray, out: Path) -> None:
    _style()
    out.mkdir(parents=True, exist_ok=True)
    names = [r.strategy.value for r in results]

    def bars(
        vals: list[float], title: str, ylabel: str, fname: str, accent_min: bool = False
    ) -> None:
        fig, ax = plt.subplots(figsize=(7.8, 4.6))
        b = ax.bar(names, vals, color=_COLORS[: len(names)])
        if accent_min:
            b[int(np.argmin(vals))].set_color(_ACCENT)
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(names, rotation=18, ha="right")
        ax.set(ylabel=ylabel, title=title)
        fig.tight_layout()
        fig.savefig(out / fname, dpi=130)
        plt.close(fig)

    bars(
        [r.net_terminal_wealth for r in results],
        "Net terminal wealth (after tax + cost)",
        "x initial",
        "chart_1.png",
    )
    bars(
        [r.tracking_error for r in results],
        "Tracking error (RMS weight deviation)",
        "error",
        "chart_2.png",
    )
    bars([r.annual_turnover for r in results], "Annual turnover", "turnover", "chart_3.png")
    bars([r.tax_drag for r in results], "Tax drag (total tax / initial)", "drag", "chart_4.png")

    # 5. after-tax wealth vs tracking error (the core trade-off)
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    for i, r in enumerate(results):
        ax.scatter(r.tracking_error, r.net_terminal_wealth, s=180, color=_COLORS[i])
        ax.annotate(r.strategy.value, (r.tracking_error, r.net_terminal_wealth), fontsize=8)
    ax.set(
        xlabel="tracking error", ylabel="net terminal wealth", title="Net wealth vs tracking error"
    )
    fig.tight_layout()
    fig.savefig(out / "chart_5.png", dpi=130)
    plt.close(fig)

    # 6. concentration risk (max weight reached)
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    b = ax.bar(names, [r.max_weight for r in results], color=_COLORS[: len(names)])
    b[int(np.argmax([r.max_weight for r in results]))].set_color(_ACCENT)
    ax.axhline(float(target.max()), color=_COLORS[0], ls="--", lw=1, label="target weight")
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, rotation=18, ha="right")
    ax.set(ylabel="max single-asset weight", title="Concentration risk reached")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "chart_6.png", dpi=130)
    plt.close(fig)
