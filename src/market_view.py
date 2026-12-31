"""Step 5. What is priced in: the election in today's gap, and the chance of a Melenchon win."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import norm

from common import DATA, GAP_NOW, save, yields

LE_PEN_SIDE = ("MLEP", "JBAR")  # Bardella would stand if Le Pen could not
POINTS = norm.ppf((np.arange(400) + .5) / 400)


def betting():
    k = pd.read_csv(DATA / "betting_odds.csv", parse_dates=["date"])
    k = k[k.date <= "2026-12-23"].sort_values("date").groupby("ticker").tail(1)
    middle = (k.bid + k.ask) / 2
    code = k.ticker.str[-4:]
    side = np.where(code == "JMEL", "Mélenchon",
                    np.where(code.isin(LE_PEN_SIDE), "Le Pen", "Mainstream"))
    return middle.groupby(side).sum() / middle.sum()


def options():
    o = pd.read_csv(DATA / "options_may_2027.csv")
    t = o.pivot_table(index="strike", columns="side", values="settlement").dropna()
    parity = t.C - t.P
    forward = float((parity + t.index)[parity.abs().nsmallest(6).index].median())
    return t, forward, int(o.open_positions.sum())


def price_per_bp():
    """% change of the French bond future for 1bp of the ten-year yield, 2026, without rolls."""
    f = pd.read_csv(DATA / "futures.csv", index_col="date", parse_dates=True).iloc[:, 0]
    d = pd.concat([f.pct_change() * 100, yields().FR10.dropna().diff() * 100], axis=1,
                  keys=("f", "y")).dropna()["2026":]
    d = d[~(d.index.month.isin((3, 6, 9, 12)) & (d.index.day >= 5) & (d.index.day <= 12))]
    return -np.cov(d.f, d.y)[0, 1] / d.y.var()


def fit(mainstream, melenchon, chance=None):
    """Three endings plus noise, fitted to all put prices. Error in futures points."""
    table, forward, _ = options()
    k = price_per_bp() / 100
    odds = betting()
    pen_part = odds["Le Pen"] / (1 - odds["Mélenchon"])
    strikes = table.index.to_numpy(float)
    puts = np.where(strikes <= forward, table.P, table.C - forward + strikes)

    def model(q, pen, noise):
        p = np.array([(1 - q) * (1 - pen_part), (1 - q) * pen_part, q])
        levels = (mainstream, pen, melenchon)
        y = np.concatenate([g - GAP_NOW + noise * POINTS for g in levels])
        w = np.repeat(p / len(POINTS), len(POINTS))
        f = np.exp(-k * y)
        f *= forward / (w @ f)
        return (w[:, None] * np.maximum(strikes[None] - f[:, None], 0)).sum(0)

    def loss(v):
        q = abs(v[2]) / 100 if chance is None else chance
        error = ((model(q, v[0], abs(v[1]) + 1) - puts) ** 2).mean()
        return error + 1e3 * max(0, mainstream - v[0]) ** 2 + 1e3 * max(0, q - .5) ** 2

    starts = ((140., 45., 3.), (160., 55., 1.), (120., 60., 6.))
    s = min((minimize(loss, x, method="Nelder-Mead",
                      options=dict(maxiter=3000, xatol=1e-3, fatol=1e-10)) for x in starts),
            key=lambda r: r.fun)
    return abs(s.x[2]) / 100 if chance is None else chance, s.x[0], s.fun ** .5


def split_of_gap():
    """How much of the gap is the election.

    Belgium and Italy are heavily indebted too, but do not vote in April. Their gaps show what
    France might pay without the election, rounded down to 100. The rest is the election.
    """
    y = yields().dropna(subset=["DE10"]).iloc[-1]
    peers = {name: (y[code] - y.DE10) * 100
             for name, code in (("Belgium", "BE10"), ("Italy", "IT10"))}
    calm = 100
    return pd.DataFrame([
        ("France today", GAP_NOW, "LSEG, 23 December 2026"),
        *((name, gap, "LSEG, 23 December 2026") for name, gap in peers.items()),
        ("France without the election", calm, "Judgement, from Belgium and Italy; Vontobel's fair "
         "gap is 100 to 120"),
        ("Election", GAP_NOW - calm, "The rest; Vontobel's estimate is 30 to 50"),
    ], columns=["item", "bp", "source"])


def main():
    save(split_of_gap(), "priced_in", 1)
    odds = betting()
    save(odds.rename("chance").rename_axis("winner").reset_index(), "betting")
    rows = [(f"{m} / {h}", *fit(m, h)) for m, h in ((100, 250), (100, 375), (100, 500))]
    rows += [("100 / 375, chance fixed", *fit(100, 375, q))
             for q in (0, .01, .034, .066, .089, .12)]
    save(pd.DataFrame(rows, columns=["gap after mainstream / Mélenchon", "chance he wins",
                                     "gap after Le Pen", "error, points"]), "options")
    print("Open positions in these options:", options()[2])


if __name__ == "__main__":
    main()
