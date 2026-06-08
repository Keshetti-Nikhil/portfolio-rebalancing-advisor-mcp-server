---
title: "Portfolio Rebalancing After Tax: A 400-Scenario MCP Bench"
subtitle: "Why the strategy that tracks your target best is the worst for your wealth"
author: "Nikhil Keshetti"
date: "2025-03-17"
---

# 1. The premise (or: why this bench exists)

Rebalancing is the one piece of portfolio maintenance everyone agrees on: let your
allocation drift and you take risk you did not choose, so periodically trade back
to target. The disagreement, and it is an expensive one, is how often. Each
rebalance sells whatever has appreciated, and selling appreciated assets in a
taxable account realises capital gains, which are taxed, and the tax leaves the
portfolio permanently. So the strategy that holds the allocation closest to target,
rebalancing on a fixed calendar, is also the one that realises the most gains and
pays the most tax. Whether that tax is worth the tracking precision is an empirical
question, and this bench answers it across 400 market scenarios.

It is also a working Model Context Protocol server: the five tools let an LLM
inspect a portfolio's drift, propose trades under a chosen policy, and estimate the
tax bill before advising an action, with the benchmark establishing which policy it
should prefer.

# 2. The market fixture

The simulator generates 400 independent return paths over 120 monthly periods for
6 assets whose annual drifts span 3% to 12% and volatilities 10% to 26%. Because
the assets grow at different rates, an unrebalanced portfolio naturally
concentrates into the high-return assets, which is the risk rebalancing exists to
control. Returns are lognormal monthly steps, fully deterministic under the seed;
`test_market.py` pins reproducibility and the drift spread that drives
concentration. Every strategy is scored on the identical set of paths.

# 3. The portfolio model

The portfolio starts at the equal-weight target with value 1.0 and a matching cost
basis. Each period, assets grow by their returns, then the strategy may trade.
Sells realise capital gains in proportion to the asset's appreciation over its
basis, taxed at 20%; all trades pay a 10 basis-point transaction cost. Both the tax
and the cost leak out of the portfolio, scaling its value down, which is what makes
turnover expensive. `test_portfolio.py` checks the desired-weight logic for each
strategy and that the simulation returns sane metrics.

# 4. The four strategies

**No-rebalance** never trades. **Calendar** rebalances to target every period.
**Threshold** rebalances to target only when the maximum weight deviation exceeds a
4% band. **Tax-aware** also triggers on the band, but rebalances only to the edge
of the band rather than all the way to target, which halves the turnover and the
gains it realises. The metrics are net (after-tax, after-cost) terminal wealth,
RMS tracking error, annual turnover, tax drag, the net-return Sharpe ratio, and the
worst single-asset concentration reached.

# 5. Headline result, in detail

| Strategy | Net wealth | Tracking err | Turnover | Tax drag | Sharpe | Max wt |
|---|---|---|---|---|---|---|
| no_rebalance | 2.196 | 0.160 | 0.000 | 0.000 | 0.895 | 0.388 |
| calendar | 1.890 | 0.020 | 0.222 | 0.142 | 0.878 | 0.197 |
| threshold | 1.978 | 0.040 | 0.071 | 0.083 | 0.930 | 0.223 |
| tax_aware | 2.010 | 0.047 | 0.044 | 0.066 | 0.942 | 0.225 |

The rendered results:

![Net terminal wealth](../../results/figures/chart_1.png){width=49%}
![Tracking error](../../results/figures/chart_2.png){width=49%}

![Annual turnover](../../results/figures/chart_3.png){width=49%}
![Tax drag](../../results/figures/chart_4.png){width=49%}

![Net wealth vs tracking error](../../results/figures/chart_5.png){width=49%}
![Concentration risk](../../results/figures/chart_6.png){width=49%}

# 6. Why calendar rebalancing loses

Calendar rebalancing does exactly what it promises: tracking error of 0.020, the
tightest of any strategy, a fifth of the threshold band. And it is the worst
strategy for the investor, with the lowest net terminal wealth at 1.890. The reason
is the tax-drag column: 0.142, meaning 14% of the starting wealth is paid in taxes
over the horizon, more than double the threshold strategy and over twice tax-aware.
Every month it sells whatever rose to buy whatever fell, and every one of those
sells writes a tax check. The tracking precision it buys is real but worthless,
because nobody is paid for tracking a target; they are paid for terminal wealth, and
on that axis the precision is pure cost. This is the central result: minimising
tracking error is optimising a proxy that diverges from the objective.

# 7. Why no-rebalance wins on wealth and loses on risk

No-rebalance posts the highest net wealth at 2.196, simply by never paying tax or
cost and letting the highest-return asset compound unchecked. But the
concentration column tells the other half of the story: it lets a single asset grow
to 0.388 of the portfolio, more than double its 0.167 target weight. That is a
large, unchosen, undiversified bet, and its lower Sharpe (0.895 versus tax-aware's
0.942) shows the extra return came with more than proportional risk. Raw wealth is
not the objective either; risk-adjusted wealth is, and there no-rebalance trails.

# 8. Why tax-aware banding wins the metric that matters

Tax-aware rebalancing has the highest Sharpe ratio (0.942) and the second-highest
net wealth (2.010), within 9% of doing nothing while keeping concentration in check
at 0.225. It achieves this by rebalancing only to the edge of the tolerance band,
which cuts turnover to 0.044 (a fifth of calendar's) and tax drag to 0.066 (less
than half). It captures most of the diversification benefit of rebalancing while
paying a fraction of the tax. The lesson for a taxable investor is precise: trigger
on a band, not a calendar, and when you do trade, trade the minimum that restores
discipline rather than snapping all the way to target.

# 9. Limitations

The tax model is a flat rate on realised gains and ignores wash-sale rules, tax-loss
harvesting, lot selection, and the long/short-term distinction, all of which a
production tax-aware engine would exploit to do even better than shown. The market
is lognormal and ignores fat tails and regime changes that would stress the
unrebalanced portfolio's concentration further. But the core finding, that tracking
error and after-tax wealth are different and often opposed objectives, is a property
of taxation, not of the market model, and holds under any positive tax rate.

# 10. The MCP server

The five tools are served over JSON-RPC on stdio with the standard initialize,
tools/list, and tools/call methods and -32602/-32601 error codes. `compute_drift`
and `risk_metrics` let an LLM assess the current portfolio, `propose_rebalance`
takes the strategy as an argument so the model can compare policies, and
`tax_impact` surfaces the realised-gains cost so the recommendation is tax-aware by
construction. `test_mcp.py` exercises every protocol path including the error codes.

# 11. Reproducing

```bash
make install
make bench    # full 400-scenario run, writes runs/latest/summary.json + 6 charts
make test     # 16 tests
make serve    # run as an MCP server over stdio
```

Every number in section 5 is from `runs/latest/summary.json` at the default seed.
CI runs ruff, mypy --strict, the tests, and a smaller benchmark on every push.

# 12. Test suite and results

Sixteen tests run under pytest across four files. `test_market.py` checks
determinism, shapes, and the drift spread. `test_portfolio.py` checks each
strategy's desired-weight rule, including that tax-aware stops short of the target,
and that the simulation returns positive wealth and non-negative tax. `test_mcp.py`
exercises the protocol: initialize, the five-tool listing, a propose_rebalance call,
and the two error codes. `test_runner.py` runs the pipeline and asserts two
structural facts: calendar minimises tracking error, and no-rebalance reaches the
highest concentration.

```
============================= test session starts ==============================
platform darwin -- Python 3.14.3, pytest-9.0.3
collected 16 items

tests/test_market.py ....                                                [ 25%]
tests/test_mcp.py .....                                                   [ 56%]
tests/test_portfolio.py ....                                             [ 81%]
tests/test_runner.py ...                                                  [100%]

============================== 16 passed in 3.35s ==============================
```

`ruff` and `mypy --strict` run alongside in CI, and the fast benchmark runs on
every push, so a regression in the market model, the tax accounting, or the
protocol fails the build.

# 13. References

1. Anthropic (2024). *Model Context Protocol Specification.* modelcontextprotocol.io.
2. Markowitz, H. (1952). *Portfolio Selection.* Journal of Finance.
3. Jaconetti, C., Kinniry, F. & Zilbering, Y. (2010). *Best Practices for Portfolio Rebalancing.* Vanguard Research.
4. Arnott, R. & Lovell, R. (1993). *Rebalancing: Why? When? How Often?* Journal of Investing.
5. Daryanani, G. (2008). *Opportunistic Rebalancing.* Journal of Financial Planning.
6. Israelsen, C. (2005). *A Refinement to the Sharpe Ratio.* Journal of Asset Management.
