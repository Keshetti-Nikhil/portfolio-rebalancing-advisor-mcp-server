"""Typed specs and results for the rebalancing-strategy bench."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Strategy(StrEnum):
    NO_REBALANCE = "no_rebalance"
    CALENDAR = "calendar"
    THRESHOLD = "threshold"
    TAX_AWARE = "tax_aware"


class DataSpec(BaseModel):
    n_scenarios: int = Field(default=400, ge=1)
    n_periods: int = Field(default=120, ge=2)  # monthly over 10 years
    n_assets: int = Field(default=6, ge=2, le=20)
    band: float = Field(default=0.04, ge=0.0, le=0.5)  # rebalancing tolerance band
    tax_rate: float = Field(default=0.20, ge=0.0, le=0.6)  # tax on realised gains
    cost_rate: float = Field(default=0.0010, ge=0.0)  # transaction cost per traded dollar
    seed: int = Field(default=51901)


class StrategyResult(BaseModel):
    strategy: Strategy
    net_terminal_wealth: float  # after tax + transaction cost, start = 1.0
    tracking_error: float  # RMS deviation from target weights
    annual_turnover: float
    tax_drag: float  # total tax paid / initial wealth
    net_sharpe: float
    max_weight: float  # worst single-asset concentration reached
    n_scenarios: int
