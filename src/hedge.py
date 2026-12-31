"""Step 6. What it costs to limit the loss if Melenchon wins, and when to close early.

The hedge is puts on the French ten-year bond future, lowest strike listed, expiring on 21 May 2027,
the day the trade closes. They cover both purchases. Puts protect against a rise in the French yield
and not in the gap, so the result also depends on German yields: unchanged, moving as they have
since 2022, or doing so and falling 40bp if he wins. Prices are settlements without open positions.
"""
import numpy as np
import pandas as pd
from scipy.stats import norm

import election
from common import DEALING, DURATION, GAP_NOW, RESULTS, SIZE, save, yields
from market_view import options, price_per_bp
from simulation import BLOCK, DAYS, JUMPS, ROUND_1, ROUND_2, jump_to, results, simulate, value

CASH = 15          # EUR m kept behind the trade
PURCHASES = 2      # the puts cover both
SAFE_HAVEN = 40    # fall in the German yield if he wins, bp, in the third case
LIMIT = 200        # gap before round 1 at which the trade is closed, bp
POLL = 35          # his share against Le Pen in runoff polls, %


def german_moves(n):
    d = yields().DE10.dropna()["2022":].diff().dropna().to_numpy() * 100
    d, rng = d - d.mean(), np.random.default_rng(77)
    start = rng.integers(0, len(d) - BLOCK, (n, DAYS // BLOCK + 1))
    return d[(start[:, :, None] + np.arange(BLOCK)).reshape(n, -1)[:, :DAYS]].cumsum(axis=1)


def sharpe(x):
    return x.mean() / x.std() * (365 / 149) ** .5


def puts(run):
    table, forward, _ = options()
    strike, k = table.index.min(), price_per_bp() / 100
    price = table.P[strike]
    contracts = PURCHASES * SIZE * 1e6 * DURATION / 1e4 / (k * forward * 1000)
    his = run["melenchon"]
    row, close = np.arange(len(his)), np.where(his, ROUND_2, DAYS - 1)
    german = german_moves(len(his))[row, close]
    cases = {"German yields unchanged": 0 * german, "German yields move": german,
             "and fall 40bp if he wins": german - SAFE_HAVEN * his}
    rows = []
    for j in JUMPS:
        x, gap = results(run, j), jump_to(run, j)[row, close]
        rows.append((j, "no puts", 0, x.mean(), x[his].mean(), (x > 0).mean(), sharpe(x),
                     x.mean() / CASH))
        for name, move in cases.items():
            payoff = np.maximum(strike - forward * np.exp(-k * (gap + move)), 0)
            y = x + (payoff - price) * contracts / 1000
            rows.append((j, name, price * contracts / 1000, y.mean(), y[his].mean(),
                         (y > 0).mean(), sharpe(y), y.mean() / CASH))
    print(f"\nPut at {strike}, price {price}, {contracts:.0f} contracts")
    return pd.DataFrame(rows, columns=["gap after round 1", "case", "cost", "average",
                                       "if he wins", "makes money", "Sharpe ratio, yearly",
                                       "average on cash"])


def early_exit(run):
    """Closing before round 1 when the gap passes LIMIT, and the poll at which it stops paying."""
    before = run["gap"][:, :ROUND_1] + GAP_NOW >= LIMIT
    hit, row = before.any(axis=1), np.arange(len(before))
    loss = SIZE / 100 * (value(run["gap"])[row, before.argmax(axis=1)] - DEALING * DURATION / 100)
    even = pd.read_csv(RESULTS / "risk.csv")["break-even chance"].to_numpy()
    spread = (50 - POLL) / norm.isf(election.MELENCHON_IN_RUNOFF)
    poll = 50 - spread * norm.isf(even / run["inside"].mean())
    return pd.DataFrame([(f"gap passes {LIMIT}bp, share of runs", hit.mean()),
                         (f"average result when closed at {LIMIT}bp, EUR m", loss[hit].mean()),
                         *((f"his runoff poll at which the trade earns nothing, {j}bp, %", p)
                           for j, p in zip(JUMPS, poll))], columns=["item", "value"])


def main():
    chances, _ = election.chances()
    run = simulate(chances)
    save(puts(run), "hedge")
    save(early_exit(run), "early_exit")


if __name__ == "__main__":
    main()
