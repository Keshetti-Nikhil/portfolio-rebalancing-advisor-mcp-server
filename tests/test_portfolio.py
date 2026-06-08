import numpy as np

from pra.data.market import generate
from pra.models.portfolio import _desired_weights, simulate
from pra.types import DataSpec, Strategy

SPEC = DataSpec(n_scenarios=20, seed=6)


def test_no_rebalance_never_trades() -> None:
    w = np.array([0.4, 0.3, 0.3])
    t = np.array([0.33, 0.33, 0.34])
    assert _desired_weights(Strategy.NO_REBALANCE, w, t, 0.04) is None


def test_threshold_holds_inside_band() -> None:
    t = np.array([0.5, 0.5])
    w = np.array([0.52, 0.48])  # max dev 0.02 < band 0.04
    assert _desired_weights(Strategy.THRESHOLD, w, t, 0.04) is None


def test_tax_aware_rebalances_to_band_edge_not_target() -> None:
    t = np.array([0.5, 0.5])
    w = np.array([0.6, 0.4])  # max dev 0.10 > band
    wd = _desired_weights(Strategy.TAX_AWARE, w, t, 0.04)
    assert wd is not None
    # tax-aware stops short of the target (less turnover than a full rebalance)
    assert abs(wd[0] - 0.5) > 0.0
    assert abs(wd[0] - 0.5) < abs(w[0] - 0.5)


def test_simulate_returns_metrics() -> None:
    m = generate(SPEC)
    out = simulate(Strategy.THRESHOLD, m.returns[0], m.target, SPEC)
    assert out["net_terminal_wealth"] > 0
    assert out["tracking_error"] >= 0
    assert out["tax_drag"] >= 0
