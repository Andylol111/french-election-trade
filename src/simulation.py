"""Step 3. 40,000 elections, the path of the gap in each, and the result of the trade.

Daily moves are ten-day blocks of real changes in the French gap, half of the runs from prices since
2022 and half since 2024. The gap jumps to a new level the day after each round.
"""
import numpy as np
import pandas as pd

import election
import gap_levels as levels
from common import DEALING, GAP_NOW, INCOME, SIZE, price_change, save, yields, RESULTS, DURATION

DAYS, ROUND_1, ROUND_2 = 104, 75, 85   # trading days to 21 May, 12 April and 26 April
HALF = 20_000
BLOCK = 10
JUMPS = (170, 185)                     # average gap the day after round 1 if he is in, bp
ADD_FROM = 170                         # the second purchase needs at least this gap
SEEDS = {"2022": 900, "2024": 901}


def gap_moves(since):
    y = yields()[["FR10", "DE10"]].dropna()
    d = ((y.FR10 - y.DE10) * 100).diff().dropna()[since:]
    return (d - d.mean()).to_numpy()


def simulate(chances, mainstream=100, le_pen=150):
    """Change in the gap from today by run and day, and who is in the runoff and wins."""
    parts = []
    for since, seed in SEEDS.items():
        rng, n = np.random.default_rng(seed), HALF
        both = rng.random(n) < election.BOTH_WITHDRAW
        he_is_in, she_wins = (np.where(both, chances["both withdraw"][k], chances["not both"][k])
                              for k in (0, 1))
        shift = rng.uniform(mainstream, mainstream, n) - 100
        middle = rng.uniform(le_pen, le_pen, n)
        half_width = (levels.LE_PEN[1] - levels.LE_PEN[0]) / 2
        middle = rng.uniform(middle - half_width, middle + half_width)

        path = np.random.default_rng(seed + 50)
        h = gap_moves(since)
        start = path.integers(0, len(h) - BLOCK, (n, DAYS // BLOCK + 1))
        steps = h[(start[:, :, None] + np.arange(BLOCK)).reshape(n, -1)[:, :DAYS]]
        gap = np.cumsum(steps, axis=1)
        inside = path.random(n) < he_is_in
        w = levels.LE_PEN_WIDTH
        pen = path.triangular(middle - w, middle, middle + w, n)
        main = path.triangular(*(v + shift for v in levels.MAINSTREAM), n)
        traders = path.triangular(*levels.MARKET_CHANCE, n)
        a, b = levels.IF_HE_IS_OUT
        after_1 = np.where(inside, traders * 375 + (1 - traders) * pen, a * pen + b * main)
        her = inside | (path.random(n) < she_wins)
        after_2 = np.where(her, pen, main)
        for first, last, level in ((ROUND_1, ROUND_2, after_1), (ROUND_2, DAYS, after_2)):
            gap[:, first:last] += (level - GAP_NOW)[:, None] - gap[:, [first]]

        his = inside & (rng.random(n) < election.MELENCHON_IN_RUNOFF)
        level = rng.triangular(*levels.MELENCHON, n) - GAP_NOW
        gap[his, ROUND_2:] += level[his, None] - gap[his][:, [ROUND_2]]
        parts.append((gap, inside, his, her & ~his))
    gap, inside, his, her = (np.concatenate(v) for v in zip(*parts))
    return dict(gap=gap, inside=inside, melenchon=his, le_pen=her, mainstream=~his & ~her)


def jump_to(run, level):
    """Shift the gap between the rounds so that it averages `level` when he is in."""
    gap, inside = run["gap"].copy(), run["inside"]
    gap[inside, ROUND_1:ROUND_2] += level - (gap[inside, ROUND_1].mean() + GAP_NOW)
    return gap


def value(gap):
    """Price and income so far on EUR 100m, EUR m, by day."""
    day = np.arange(1, DAYS + 1)
    return price_change(gap) + INCOME / 365 * day * 149 / DAYS * DURATION / 100


def results(run, level, rule=False):
    """EUR m by run. rule: buy the second half only where the gap reached ADD_FROM.

    Without it, the second half is bought in every run in which he qualifies.
    """
    gap = jump_to(run, level)
    row, cost = np.arange(len(gap)), DEALING * DURATION / 100
    close = np.where(run["melenchon"], ROUND_2, DAYS - 1)
    v = value(gap)
    first = v[row, close] - cost
    second = v[row, close] - v[:, ROUND_1] - cost
    buy = run["inside"] & (gap[:, ROUND_1] + GAP_NOW >= ADD_FROM if rule else True)
    return SIZE / 100 * (first + np.where(buy, second, 0))


ENDINGS = {"Mainstream candidate wins": lambda r: r["mainstream"],
           "Le Pen beats Mélenchon": lambda r: r["le_pen"] & r["inside"],
           "Le Pen beats a mainstream candidate": lambda r: r["le_pen"] & ~r["inside"],
           "Mélenchon wins": lambda r: r["melenchon"],
           "All runs": lambda r: np.ones(len(r["gap"]), bool)}


def by_winner(run, rule=False):
    x = {j: results(run, j, rule) for j in JUMPS}
    rows = []
    for name, pick in ENDINGS.items():
        m = pick(run)
        rows.append((name, m.mean(), *(x[j][m].mean() for j in JUMPS),
                     *((x[j][m] > 0).mean() for j in JUMPS)))
    return pd.DataFrame(rows, columns=["ending", "chance", *(f"average, {j}bp" for j in JUMPS),
                                       *(f"makes money, {j}bp" for j in JUMPS)])


def main():
    chances, _ = election.chances()
    run = simulate(chances)
    save(by_winner(run), "by_winner")
    save(by_winner(run, rule=True), "by_winner_rule_applied")

    rows = []
    for a, b in ((100, 150), (100, 157), (110, 160), (123, 160), (100, 175)):
        r = simulate(chances, a, b)
        rows.append((a, b, *(results(r, j).mean() for j in JUMPS),
                     *(results(r, j, True).mean() for j in JUMPS)))
    save(pd.DataFrame(rows, columns=["after mainstream", "after Le Pen", "170bp", "185bp",
                                     "170bp, rule applied", "185bp, rule applied"]),
         "other_gap_levels")

    rows = []
    for j in JUMPS:
        x, his = results(run, j), run["melenchon"]
        lost, kept = x[his].mean(), x[~his].mean()
        rows.append((j, kept / (kept - lost), np.percentile(x[his], 10), np.percentile(x[his], 90),
                     x.mean() / x.std() * (365 / 149) ** .5))
    save(pd.DataFrame(rows, columns=["gap after round 1", "break-even chance",
                                     "his wins, worst 1 in 10", "his wins, best 1 in 10",
                                     "Sharpe ratio, yearly"]), "risk")

    winner = np.select([run["mainstream"], run["le_pen"]], ["mainstream", "Le Pen"], "Mélenchon")
    close = np.where(run["melenchon"], ROUND_2, DAYS - 1)
    table = {"run": np.arange(1, len(winner) + 1),
             "runoff": np.where(run["inside"], "Mélenchon", "mainstream"), "winner": winner}
    for j in JUMPS:
        g = jump_to(run, j) + GAP_NOW
        table[f"gap_after_round1_{j}"] = g[:, ROUND_1]
    table["gap_at_close"] = g[np.arange(len(g)), close]
    for j in JUMPS:
        table[f"result_{j}"] = results(run, j)
        table[f"result_{j}_rule_applied"] = results(run, j, True)
    pd.DataFrame(table).round(3).to_csv(RESULTS / "simulations.csv", index=False)
    print("\nsimulations.csv written,", len(winner), "runs")


if __name__ == "__main__":
    main()
