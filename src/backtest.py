"""Step 4. The trade on past votes.

Buy the country's ten-year bond against Germany's 80 trading days before the vote, sell 20 days
after the last round. Result in bp of yield: change in the gap, plus income after funding and the
gain from ageing down the curve, less 2bp of dealing. The benchmark is the same trade on ordinary
dates.
"""
import numpy as np
import pandas as pd

from common import DATA, DEALING, eur_million, save, yields

COUNTRIES = "FR IT ES BE NL AT PT IE FI".split()
BEFORE, AFTER = 80, 20
FEAR = 10            # bp above the average gap of 60 to 160 days earlier
DRAWS = 100_000


def bond_price(coupon, years, y):
    times = np.arange(1, years + 1)
    return (coupon / (1 + y / 100) ** times).sum() + 100 / (1 + y / 100) ** years


def sensitivity(coupon, years=10):
    """Loss for 1bp on 100 of a par bond."""
    return bond_price(coupon, years, coupon - .005) - bond_price(coupon, years, coupon + .005)


def daily_results():
    """Gap to Germany and daily result of owning each country against it, bp."""
    c = yields()["1999":]
    c = c[c.DE10.notna()].ffill(limit=5)
    night = pd.read_csv(DATA / "overnight_rate.csv", index_col="date", parse_dates=True).overnight
    night = night.reindex(c.index, method="ffill")
    days = pd.Series(c.index, c.index).diff().dt.days

    def income(k):
        other, years = ("DE7", 3) if k == "DE" else (k + "5", 5)
        size = np.array([sensitivity(v) if v == v else np.nan for v in c[k + "10"]])
        return (c[k + "10"] - night) / size + (c[k + "10"] - c[other]) * 100 / years

    gap = pd.DataFrame({k: (c[k + "10"] - c.DE10) * 100 for k in COUNTRIES})
    earned = pd.DataFrame({k: income(k) - income("DE") for k in COUNTRIES})
    return gap, -gap.diff() + earned.shift().mul(days / 365, axis=0)


def trade(gap, pay, country, vote, last_round):
    g = gap[country].dropna()
    p = pay[country].dropna().reindex(g.index).fillna(0)
    eve = g.index.searchsorted(pd.Timestamp(vote)) - 1
    a, z = eve - BEFORE, g.index.searchsorted(pd.Timestamp(last_round)) - 1 + AFTER
    if a < BEFORE or z >= len(g):
        return None
    path = p.iloc[a + 1:z + 1].cumsum()
    return dict(country=country, vote=vote, fear=g.iloc[a] - g.iloc[max(a - 160, 0):a - 60].mean(),
                gap_bought=g.iloc[a], gap_eve=g.iloc[eve], gap_sold=g.iloc[z],
                result_bp=path.iloc[-1] - DEALING, worst_bp=min(path.min() - DEALING, 0))


def ordinary_dates(pay, votes):
    """Results of the trade on dates away from each country's votes."""
    pool = {}
    for c in votes.country.unique():
        m = (pay[c].fillna(0).rolling(100).sum().shift(-100) - DEALING)["2002":].dropna()
        near = np.zeros(len(m), bool)
        for v in votes[votes.country == c].vote:
            days = (pd.Timestamp(v) - m.index).days
            near |= (days > -60) & (days < 200)
        pool[c] = m.to_numpy()[~near]
    return pool


def against_luck(t, pool, rng):
    draws = np.mean([rng.choice(pool[c], DRAWS) for c in t.country], axis=0)
    return draws.mean(), (1 + (draws >= t.result_bp.mean()).sum()) / (1 + DRAWS)


def after_first_round():
    """Buying the day after a feared candidate reached a runoff, 18 votes, price moves only.

    Unit: the country's usual move over the same number of days, from the 250 days before.
    """
    gaps = pd.read_csv(DATA / "gaps_runoff_countries.csv", index_col="date", parse_dates=True)
    votes, rows = pd.read_csv(DATA / "runoffs.csv"), []
    for v in votes.itertuples():
        g = gaps[v.country].dropna()
        a = g.index.searchsorted(pd.Timestamp(v.vote))
        z = g.index.searchsorted(pd.Timestamp(v.last_round)) - 1 + AFTER
        usual = g.iloc[a - 250:a + 1].diff().std() * (z - a) ** .5
        rows.append((v.country, v.vote, v.feared, v.won, g.iloc[a], g.iloc[z],
                     (g.iloc[a] - g.iloc[z]) / usual, z - a))
    t = pd.DataFrame(rows, columns=["country", "vote", "feared", "won", "gap_bought", "gap_sold",
                                    "result_usual_moves", "days"])
    rng, draws = np.random.default_rng(204), []
    for v in t.itertuples():
        g = gaps[v.country].dropna()
        near = np.zeros(len(g), bool)
        for w in votes[votes.country == v.country].itertuples():
            near |= ((g.index > pd.Timestamp(w.vote) - pd.Timedelta(days=200))
                     & (g.index < pd.Timestamp(w.last_round) + pd.Timedelta(days=60)))
        usual = g.diff().rolling(250).std() * v.days ** .5
        draws.append(rng.choice(((g - g.shift(-v.days)) / usual)[~near].dropna(), DRAWS))
    draws = np.mean(draws, axis=0)
    return t, (1 + (draws >= t.result_usual_moves.mean()).sum()) / (1 + DRAWS)


def without_votes(gap, pay, votes, votes_france):
    """Does buying after fear has built up pay when there is no vote? Monthly, 2002 to 2026."""
    g, p = gap.ffill(), pay.fillna(0)
    at = lambda d: g.index.searchsorted(pd.Timestamp(d)) - 1
    busy = {c: [(at(v.vote), at(v.last_round)) for v in votes[votes.country == c].itertuples()]
            for c in COUNTRIES}
    busy["FR"] += [(at(v.vote), at(v.last_round)) for v in votes_france.itertuples()]
    first = g.index.to_series()["2002":].groupby(lambda d: (d.year, d.month)).first()
    rows = []
    for c in COUNTRIES:
        for i in map(g.index.get_loc, first):
            if i < 160 or i + 100 >= len(g) or g[c].iloc[i - 160:i].isna().any():
                continue
            if any(i - 5 <= z and a <= i + 100 for a, z in busy[c]):
                continue
            rows.append((g[c].iloc[i] - g[c].iloc[i - 160:i - 60].mean(),
                         p[c].iloc[i + 1:i + 101].sum() - DEALING))
    t = pd.DataFrame(rows, columns=["fear", "result_bp"])
    return t[t.fear >= FEAR].result_bp, t[t.fear < FEAR].result_bp


def main():
    gap, pay = daily_results()
    votes, france = pd.read_csv(DATA / "votes.csv"), pd.read_csv(DATA / "votes_france.csv")
    rows = [r | dict(feared=v.feared, happened=v.happened) for v in votes.itertuples()
            for r in [trade(gap, pay, v.country, v.vote, v.last_round)] if r]
    t = pd.DataFrame(rows).sort_values("vote")
    t["result"], t["worst"] = eur_million(t.result_bp), eur_million(t.worst_bp)
    save(t, "past_votes", 2)
    f = pd.DataFrame([trade(gap, pay, "FR", v.vote, v.last_round) | dict(feared=v.feared)
                      for v in france.itertuples()])
    f["result"], f["worst"] = eur_million(f.result_bp), eur_million(f.worst_bp)
    save(f, "french_presidential_votes", 2)

    pool, rng, rows = ordinary_dates(pay, votes), np.random.default_rng(202), []
    groups = (("All with a feared outcome", t), ("Fear already in the price", t[t.fear >= FEAR]),
              ("Little or no fear in the price", t[t.fear < FEAR]))
    for name, q in groups:
        luck, p = against_luck(q, pool, rng)
        rows.append((name, len(q), q.result.mean(), (q.result > 0).sum(), eur_million(luck), p))
    last = f.tail(4)
    rows.append(("Last four French presidential votes", 4, last.result.mean(),
                 (last.result > 0).sum(), np.nan, np.nan))
    save(pd.DataFrame(rows, columns=["votes", "number", "average", "made money",
                                     "ordinary dates", "p"]), "backtest")

    r, p = after_first_round()
    save(r.drop(columns="days"), "runoffs", 2)
    fear, calm = without_votes(gap, pay, votes, france)
    save(pd.DataFrame([
        ("First step beats ordinary dates, 24 votes", t.result_bp.mean(), "bp", rows[0][5]),
        ("First step beats ordinary dates, fear in the price, 5 votes",
         t[t.fear >= FEAR].result_bp.mean(), "bp", rows[1][5]),
        ("Buying after a feared candidate qualifies, 18 runoffs", r.result_usual_moves.mean(),
         "usual moves", p),
        ("Buying after fear builds up, dates without votes, against other dates",
         fear.mean() - calm.mean(), "bp", np.nan),
    ], columns=["test", "result", "unit", "p"]).assign(passed="no"), "tests", 3)


if __name__ == "__main__":
    main()
