import json

from pra.runner import run
from pra.types import DataSpec, Strategy


def test_end_to_end_smoke(tmp_path) -> None:
    run(tmp_path / "out", DataSpec(n_scenarios=80, seed=2))
    data = json.loads((tmp_path / "out" / "summary.json").read_text())
    assert len(data["results"]) == len(Strategy)
    for r in data["results"]:
        assert r["net_terminal_wealth"] > 0


def test_calendar_minimises_tracking_error(tmp_path) -> None:
    summary = run(tmp_path / "out", DataSpec(n_scenarios=200, seed=3))
    by = {r["strategy"]: r for r in summary["results"]}
    te = {k: v["tracking_error"] for k, v in by.items()}
    # rebalancing every period must track the target most tightly
    assert te[Strategy.CALENDAR.value] == min(te.values())


def test_no_rebalance_has_highest_concentration(tmp_path) -> None:
    summary = run(tmp_path / "out", DataSpec(n_scenarios=200, seed=3))
    by = {r["strategy"]: r for r in summary["results"]}
    mw = {k: v["max_weight"] for k, v in by.items()}
    assert mw[Strategy.NO_REBALANCE.value] == max(mw.values())
