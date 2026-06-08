"""Deterministic multi-asset market simulator (the benchmark fixture).

Assets have distinct drifts and volatilities, so an unrebalanced portfolio
naturally concentrates into the high-return assets over time. Each scenario is an
independent return path; the strategies are scored on the same set of paths.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from pra.types import DataSpec


@dataclass
class Market:
    returns: np.ndarray  # [n_scenarios, n_periods, n_assets] simple returns
    target: np.ndarray  # [n_assets] target weights (sum 1)
    mu: np.ndarray  # annual drift per asset
    sigma: np.ndarray  # annual vol per asset


def generate(spec: DataSpec) -> Market:
    rng = np.random.default_rng(spec.seed)
    k = spec.n_assets
    # spread of annual drifts and vols so assets diverge at different rates
    mu = np.linspace(0.03, 0.12, k) + rng.normal(0, 0.005, k)
    sigma = np.linspace(0.10, 0.26, k) + rng.normal(0, 0.01, k)
    sigma = np.clip(sigma, 0.05, None)

    dt = 1.0 / 12.0
    z = rng.standard_normal((spec.n_scenarios, spec.n_periods, k))
    # monthly simple returns from a lognormal-ish step
    drift = (mu - 0.5 * sigma**2) * dt
    diffusion = sigma * np.sqrt(dt) * z
    returns = np.exp(drift + diffusion) - 1.0

    target = np.full(k, 1.0 / k)  # equal-weight target
    return Market(returns=returns.astype(np.float64), target=target, mu=mu, sigma=sigma)
