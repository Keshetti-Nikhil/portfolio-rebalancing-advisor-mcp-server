import numpy as np
import pytest

from pra.data.market import generate
from pra.types import DataSpec

SPEC = DataSpec(n_scenarios=50, seed=4)


@pytest.mark.parametrize("seed", [4, 22])
def test_deterministic(seed: int) -> None:
    a = generate(DataSpec(n_scenarios=30, seed=seed))
    b = generate(DataSpec(n_scenarios=30, seed=seed))
    assert np.allclose(a.returns, b.returns)


def test_shapes_and_target() -> None:
    m = generate(SPEC)
    assert m.returns.shape == (50, SPEC.n_periods, SPEC.n_assets)
    assert np.isclose(m.target.sum(), 1.0)


def test_drift_spread() -> None:
    m = generate(SPEC)
    # assets must have distinct drifts so an unrebalanced portfolio concentrates
    assert m.mu.max() - m.mu.min() > 0.04
