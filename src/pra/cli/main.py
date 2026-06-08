"""Typer CLI: ``pra info``, ``pra bench``, ``pra serve``."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import typer
from rich.console import Console
from rich.table import Table

from pra.runner import run
from pra.types import DataSpec

app = typer.Typer(add_completion=False, help="Portfolio rebalancing advisor + bench.")
console = Console()


@app.command()
def info() -> None:
    spec = DataSpec()
    console.print(f"[bold]Scenarios:[/bold] {spec.n_scenarios}  Periods: {spec.n_periods}")
    console.print(f"Assets: {spec.n_assets}  Band: {spec.band}  Tax rate: {spec.tax_rate}")


@app.command()
def bench(
    out_dir: Path = typer.Option(Path("runs/latest")),
    n_scenarios: int = typer.Option(400),
    seed: int = typer.Option(51901),
) -> None:
    spec = DataSpec(n_scenarios=n_scenarios, seed=seed)
    summary = run(out_dir, spec)
    table = Table(title=f"Rebalancing — {spec.n_scenarios} scenarios x {spec.n_periods} periods")
    for col in (
        "strategy",
        "net wealth",
        "tracking err",
        "turnover",
        "tax drag",
        "sharpe",
        "max wt",
    ):
        table.add_column(col)
    for r in cast("list[dict[str, Any]]", summary["results"]):
        table.add_row(
            r["strategy"],
            f"{r['net_terminal_wealth']:.3f}",
            f"{r['tracking_error']:.4f}",
            f"{r['annual_turnover']:.3f}",
            f"{r['tax_drag']:.4f}",
            f"{r['net_sharpe']:.3f}",
            f"{r['max_weight']:.3f}",
        )
    console.print(table)


@app.command()
def serve() -> None:
    """Run the MCP server over stdio."""
    from pra.mcp.tools import build_server

    build_server().serve()


if __name__ == "__main__":
    app()
