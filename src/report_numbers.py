"""Step 8. Every calculated number quoted in the two reports, recomputed, with its source file."""
import numpy as np
import pandas as pd

import election
from common import DEALING, DURATION, GAP_NOW, RESULTS, SIZE, save, yields
from gap_levels import MAINSTREAM
from simulation import DAYS, JUMPS, ROUND_1, ROUND_2, results, simulate, value


def table(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


def gaps():
    y = yields()

    def g(c):
        return ((y[f"{c}10"] - y.DE10) * 100).dropna()

    fr, source = g("FR"), "data/yields.csv"
    rows = [("Gap today, bp", "144", fr.iloc[-1], source),
            ("Gap over the summer, June to August average, bp", "78",
             fr["2026-06":"2026-08"].mean(), source),
            ("Gap in August, average, bp", "nearly doubles", fr["2026-08"].mean(), source),
            ("Gap in October, average, bp", "nearly doubles", fr["2026-10"].mean(), source)]
    for c, name in (("BE", "Belgium"), ("IT", "Italy")):
        quoted = {"BE": "103", "IT": "107"}[c]
        rows.append((f"{name}'s gap today, bp", quoted, g(c).iloc[-1], source))
    for text, day, quoted in (("2017, before round 1", "2017-04-21", "63"),
                              ("2017, day after round 1", "2017-04-24", "43"),
                              ("2024, before round 1", "2024-06-27", "81"),
                              ("2024, day after round 2", "2024-07-08", "65")):
        rows.append((f"French gap in {text}, bp", quoted, fr[day], source))
    return rows


def chances(run, model):
    x, c = model["x"], model["candidates"].candidate.tolist()
    out = ~run["inside"]
    own = (model["winner"] == "Mélenchon")[model["inside"]].mean()
    polls = election.past_elections()[2022].set_index("candidate")
    miss = table("runoff_poll_misses").miss.abs().max()
    source = "src/election.py"
    return [("Mélenchon reaches the runoff, %", "51", 100 * run["inside"].mean(), source),
            ("Mélenchon wins, %", "3.4", 100 * run["melenchon"].mean(), "results/by_winner.csv"),
            ("His chance in the runoff in the model, %", "about 2", 100 * own, source),
            ("His chance in the runoff used, %", "7", 100 * election.MELENCHON_IN_RUNOFF, source),
            ("Le Pen wins if he is out, %", "32", 100 * run["le_pen"][out].mean(), source),
            ("Le Pen reaches the runoff, %", "all but guaranteed",
             100 * (np.argsort(-x, 1)[:, :2] == c.index("Le Pen")).any(1).mean(), source),
            ("His 2022 result above his December polls, points", "12",
             polls.result["Mélenchon"] - polls.poll["Mélenchon"], "results/election_past.csv"),
            ("Largest miss of early runoff polls, points", "5.5", miss,
             "results/runoff_poll_misses.csv"),
            ("Betting markets, Mélenchon, %", "8.9",
             100 * table("betting").set_index("winner").chance["Mélenchon"], "results/betting.csv")]


def trade(run, odds):
    gap, his = run["gap"], run["melenchon"]
    row, close = np.arange(len(gap)), np.where(his, ROUND_2, DAYS - 1)
    v, cost = value(gap), DEALING * DURATION / 100
    first = SIZE / 100 * (v[row, close] - cost)
    dip = (SIZE / 100 * (v[:, :ROUND_1].min(axis=1) - cost) < -.5).mean()
    lower = simulate(odds, mainstream=123)
    after = gap[~run["inside"], ROUND_1].mean() + GAP_NOW
    by, risk, hedge = table("by_winner").set_index("ending"), table("risk"), table("hedge")
    rows, source = [], "results/by_winner.csv"
    for j, average, wins in zip(JUMPS, ("0.36", "0.50"), ("80", "85")):
        rows += [(f"Average result, {j}bp, EUR m", average, by.loc["All runs", f"average, {j}bp"],
                  source),
                 (f"Makes money, {j}bp, %", wins,
                  100 * by.loc["All runs", f"makes money, {j}bp"], source),
                 (f"Mélenchon wins, {j}bp, EUR m", "about -7",
                  by.loc["Mélenchon wins", f"average, {j}bp"], source)]
    rows += [("Value of one basis point on EUR 25m, EUR", "about 20,000", SIZE * DURATION * 100,
              "src/common.py"),
             ("Yield difference earned to 21 May on EUR 25m, EUR m", "0.15",
              SIZE * GAP_NOW / 1e4 * 149 / 365, "src/common.py"),
             ("Gap after round 1 if he is out, bp", "114", after, "src/simulation.py"),
             ("Average without the second purchase, EUR m", "0.28", first.mean(),
              "src/simulation.py"),
             ("Down more than EUR 0.5m before round 1, % of runs", "about 15", 100 * dip,
              "src/simulation.py"),
             (f"Moderate wins at {np.mean(MAINSTREAM):.0f}bp, EUR m", "almost half",
              results(run, 185)[run["mainstream"]].mean(), "src/simulation.py"),
             ("Moderate wins at 123bp, EUR m", "almost half",
              results(lower, 185)[lower["mainstream"]].mean(), "src/simulation.py")]
    rows += [(f"Chance of his win at which the trade earns nothing, {j}bp, %", "8 to 10", 100 * e,
              "results/risk.csv") for j, e in zip(JUMPS, risk["break-even chance"])]
    rows += [("Loss if he wins, worst 1 in 10, EUR m", "9.5", risk["his wins, worst 1 in 10"].min(),
              "results/risk.csv"),
             ("Loss if he wins, best 1 in 10, EUR m", "5", risk["his wins, best 1 in 10"].max(),
              "results/risk.csv"),
             ("Cost of the puts, EUR m", "0.28", hedge.cost.max(), "results/hedge.csv")]
    with_puts, without = hedge[hedge.cost > 0], hedge[hedge.cost == 0]
    cut = 100 * (1 - with_puts["if he wins"] / with_puts["gap after round 1"].map(
        without.set_index("gap after round 1")["if he wins"]))
    exit_ = table("early_exit").value
    return rows + [("Part of the loss removed by the puts, lowest, %", "40", cut.min(),
                    "results/hedge.csv"),
                   ("Part of the loss removed by the puts, highest, %", "60", cut.max(),
                    "results/hedge.csv"),
                   ("Result when closed at 200bp, EUR m", "about -1", exit_[1],
                    "results/early_exit.csv"),
                   ("His poll at which the trade stops paying, %", "40", exit_[2:].mean(),
                    "results/early_exit.csv")]


def past_votes():
    t, tests = table("backtest"), table("tests")
    source = "results/backtest.csv"
    rows = [(f"{r.votes}: average, EUR m", q, r.average, source)
            for r, q in zip(t.itertuples(), ("0.09", "0.31", "0.03", "0.01"))]
    french = table("french_presidential_votes").set_index("vote").result
    return rows + [("Result in 2017, EUR m", "0.16", french["2017-04-23"],
                    "results/french_presidential_votes.csv"),
                   ("Result in 2022, EUR m", "-0.32", french["2022-04-10"],
                    "results/french_presidential_votes.csv"),
                   ("Second purchase on 18 runoffs, usual moves", "lost on average",
                    tests.result[2], "results/tests.csv")]


def main():
    odds, model = election.chances()
    run = simulate(odds)
    rows = gaps() + chances(run, model) + trade(run, odds) + past_votes()
    save(pd.DataFrame(rows, columns=["number", "in the report", "calculated", "source"]),
         "report_numbers", 2)


if __name__ == "__main__":
    main()
