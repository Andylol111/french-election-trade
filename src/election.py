"""Step 1. From polls to each candidate's chances.

Round 1: part of each candidate's unsure voters leave and choose among the others, by closeness on
the left-right scale and by strength in the polls. How many leave, and how large the popularity
shocks are, is fitted on the elections of 2002 to 2022.
Round 2: each group of voters splits between the finalists as the December 2026 polls say. The usual
miss of early runoff polls is added.
"""
from itertools import product

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from common import DATA, save

FOLDER = DATA / "election"
RUNS = 120_000
EARLY = (90, 125)                  # days before the vote that count as early polls
UNSURE = 0.45                      # share of voters who may still change, past elections
LARGEST_LOSS = 0.72 / 0.53         # Pecresse lost 72% in 2022, with 53% of her voters unsure
BOTH_WITHDRAW = 1 / 3              # chance that Philippe and Retailleau both withdraw
FREED = {"Lisnard": .54, "Glucksmann": .20, "Le Pen": .10, "Villepin": .08, "Small left": .06,
         "Zemmour": .02}           # where polls send their votes
POLLED_SPLIT = {"Lisnard": .54, "Glucksmann": .20, "Le Pen": .10, "Mélenchon": 0.}
RUNOFF_POLLS = {"Mélenchon": 65.0, "Lisnard": 48.4, "Glucksmann": 53.0, "Philippe": 54.0}
RUNOFF_MISS = 7.44                 # usual miss of early runoff polls, points
LATE_DECIDERS = 0.6                # largest share of those naming nobody who still decide
WITHOUT_LE_PEN = 38.5              # Melenchon's share against a mainstream rival
MELENCHON_IN_RUNOFF = 0.07         # cautious chance used instead of the model's own
MOVES = (.2, .4, .7, 1., 1.4, 2.)  # settings searched: part of unsure voters who move
SHOCKS = (.3, .45, .6, .9, 1.3)    # settings searched: size of popularity shocks


def read(name):
    return pd.read_csv(FOLDER / f"{name}.csv")


def second_choice_fit():
    """How strength and distance decide second choices, December 2021."""
    c = read("candidates_2021")
    choices = pd.read_csv(FOLDER / "second_choices_2021.csv", index_col=0)
    share, place = c.poll.to_numpy(), c.position.to_numpy()

    def loss(p):
        total = 0
        for who, row in choices.iterrows():
            i = c.candidate.tolist().index(who)
            w = share ** p[0] * np.exp(-p[1] * np.abs(place - place[i])
                                       - p[2] * ((place == -2) & (place[i] > -2)))
            w[i] = 0
            q = row.to_numpy() / row.sum()
            total -= (q * np.log(w / w.sum() + 1e-12)).sum()
        return total

    return minimize(loss, (1., .7, .2), method="Nelder-Mead").x


def move_voters(start, place, unsure, move, shock, pull, rng, n, fix=None, cap=True):
    """Final first-round shares, one row per run."""
    s = np.broadcast_to(np.atleast_2d(start), (n, len(place))).astype(float)
    e = rng.normal(0, shock, s.shape) / np.sqrt(np.maximum(1, 6 / np.maximum(s, .5)))
    m = rng.uniform(0, 2 * move, (n, 1))
    power = rng.uniform(0, 2 * pull[0], (n, 1))
    if cap:
        most = np.minimum(LARGEST_LOSS * np.asarray(unsure), .95) * np.ones(s.shape[1])
        leave = s * most * (1 - np.exp(-unsure * m * np.exp(-e) / most))
    else:
        leave = s * np.clip(unsure * m * np.exp(-e), 0, .95)
    distance = np.abs(place[:, None] - place[None, :])
    into_radical_left = (place[None, :] <= -2) & (place[:, None] > -2)
    near = np.exp(-pull[1] * distance - pull[2] * into_radical_left)
    np.fill_diagonal(near, 0)
    if fix is not None:
        near = near * fix
    want = np.maximum(s, .3) ** power * np.exp(2 * e) * (s > 0)
    w = want[:, None, :] * near[None]
    return s - leave + (leave[:, :, None] * w / w.sum(2, keepdims=True)).sum(1)


# Past elections

def past_elections():
    """Early polls and results: average of each pollster's average, 90 to 125 days before."""
    polls = read("polls_round1")
    polls = polls[polls.days_before_vote.between(*EARLY)]
    out = {}
    for year, r in read("results_round1").groupby("year"):
        p = polls[polls.year == year].groupby(["candidate", "pollster"]).share.mean()
        early = p.groupby("candidate").mean()
        out[year] = r.assign(poll=r.candidate.map(early))
    return out


def range_error(runs, result):
    """Continuous ranked probability score, points. Lower is better."""
    x, n = np.sort(runs, axis=0), len(runs)
    k = np.arange(1, n + 1)[:, None]
    return np.abs(x - result).mean(0) - ((2 * k - n - 1) * x).sum(0) / n ** 2


def fit(pull, n=4000):
    """Settings within 1% of the smallest error, and how often results fell in the 80% range.

    Each election is judged with the settings fitted on the other four.
    """
    data = past_elections()

    def run(year, setting, seed):
        d = data[year]
        return move_voters(d.poll, d.position.to_numpy(), UNSURE, *setting, pull,
                           np.random.default_rng(seed), n, cap=year != 2022)

    grid, error = list(product(MOVES, SHOCKS)), {}
    for g in grid:
        error[g] = {y: range_error(run(y, g, 211), d.result.to_numpy())[(d.poll >= 5)].mean()
                    for y, d in data.items()}
    rows = []
    for year, d in data.items():
        others = [y for y in data if y != year]
        best = min(grid, key=lambda g: np.mean([error[g][y] for y in others]))
        x = run(year, best, 212)
        low, high = np.percentile(x, (10, 90), axis=0)
        for i in np.flatnonzero(d.poll >= 5):
            r = d.iloc[i]
            rows.append((year, r.candidate, r.poll, low[i], high[i], r.result,
                         "yes" if low[i] <= r.result <= high[i] else "no"))
    table = pd.DataFrame(rows, columns=["year", "candidate", "early_poll", "range_low",
                                        "range_high", "result", "in_range"])
    average = {g: np.mean(list(v.values())) for g, v in error.items()}
    good = [g for g in grid if average[g] <= 1.01 * min(average.values())]
    return good, table


def runoff_poll_misses():
    """Runoffs that took place: polls 90 to 160 days before against the result."""
    p = read("polls_runoff")
    real = {(2007, "Royal", "Sarkozy"): 46.94, (2012, "Hollande", "Sarkozy"): 51.64,
            (2017, "Macron", "Le Pen"): 66.10, (2022, "Macron", "Le Pen"): 58.55}
    rows = []
    for (year, a, b), result in real.items():
        q = p[(p.year == year) & (p.candidate == a) & (p.opponent == b)
              & p.days_before_vote.between(90, 160)]
        rows.append((year, a, b, q.share.mean(), result, result - q.share.mean()))
    return pd.DataFrame(rows, columns=["year", "candidate", "opponent", "early_poll", "result",
                                       "miss"])


# 2027

def age_weights(turnout):
    pop = read("population")
    bands = np.array((18, 25, 35, 50, 60, 70, 200))
    group = np.searchsorted(bands, pop.age, side="right") - 1
    votes = pop.people * np.asarray(turnout)[np.maximum(group, 0)]
    w = np.array([votes[group == g].sum() for g in range(6)])
    return w / w.sum()


def second_choices_today(c, pull):
    """Correct the 2021 fit so that centre-right votes go where current polls send them."""
    who, place = c.candidate.tolist(), c.position.to_numpy()
    s = (c.poll / c.poll.sum() * 100).to_numpy()
    leavers = [who.index("Philippe"), who.index("Retailleau")]
    flow = np.zeros(len(who))
    for k in leavers:
        w = s ** pull[0] * np.exp(-pull[1] * np.abs(place - place[k])
                                  - pull[2] * ((place == -2) & (place[k] > -2)))
        w[leavers] = 0
        flow += s[k] * w / w.sum()
    flow /= flow.sum()
    rest = [i for i, name in enumerate(who)
            if name not in POLLED_SPLIT and name not in ("Philippe", "Retailleau")]
    factor = np.ones(len(who))
    factor[rest] = (1 - sum(POLLED_SPLIT.values())) / flow[rest].sum()
    for name, share in POLLED_SPLIT.items():
        factor[who.index(name)] = share / flow[who.index(name)]
    fix = np.ones((len(who), len(who)))
    for k in (*leavers, who.index("Villepin")):
        fix[k] = factor
    fix[who.index("Lisnard"), who.index("Mélenchon")] = 0
    return fix


def round_1(c, setting, pull, fix, seed):
    rng = np.random.default_rng(seed)
    who, n = c.candidate.tolist(), RUNS
    s0 = (c.poll / c.poll.sum() * 100).to_numpy()
    withdraw = rng.random(n) < BOTH_WITHDRAW
    turnout = read("turnout")
    stated, came = turnout.turnout_stated_2026.to_numpy(), turnout.turnout_2022.to_numpy()

    # Younger voters moved more between December 2021 and April 2022
    a, b = (read(f"vote_by_age_{y}").drop(columns="age").to_numpy(float) for y in (2021, 2022))
    a, b = (v / v.sum(1, keepdims=True) * 100 for v in (a, b))
    moved, w = np.abs(a - b).sum(1) / 2, age_weights(stated)
    speed = moved / (moved @ w)

    # Vote by age, scaled to agree with the poll averages
    table = read("vote_by_age_2026").drop(columns="age").to_numpy(float)
    table = table / table.sum(1, keepdims=True) * w[:, None] * 100
    for _ in range(200):
        table *= s0 / table.sum(0)
        table *= (w * 100 / table.sum(1))[:, None]

    mix = rng.random((n, 1))
    turn = (mix * came + (1 - mix) * stated) / stated
    leaving = [who.index("Philippe"), who.index("Retailleau")]
    final, state = np.zeros((n, len(who))), rng.bit_generator.state
    for age in range(6):
        s = np.repeat(table[age][None], n, 0)
        gone = s[withdraw][:, leaving].sum(1)
        s[np.ix_(withdraw, leaving)] = 0
        for name, part in FREED.items():
            s[withdraw, who.index(name)] += part * gone
        rng.bit_generator.state = state  # the same national shock in every age group
        size = s.sum(1, keepdims=True)
        x = move_voters(s / size * 100, c.position.to_numpy(), 1 - c.sure.to_numpy(),
                        setting[0] * speed[age], setting[1], pull, rng, n, fix)
        final += x * size / 100 * turn[:, [age]]
    return final / final.sum(1, keepdims=True) * 100, withdraw


def runoff_transfers(c):
    """For each opponent of Le Pen: % of each group choosing the opponent, and choosing her."""
    t = read("runoff_transfers")
    return {o: g.set_index("voters_of").loc[c.candidate, ["to_opponent", "to_le_pen"]]
            .to_numpy(float) for o, g in t.groupby("opponent")}


def le_pen_share(x, table, late):
    told = table.sum(1)
    extra = late[:, None] * (100 - told)
    other, her = (table[:, k] + extra * table[:, k] / told for k in (0, 1))
    a, b = (x * her).sum(1), (x * other).sum(1)
    return 100 * a / (a + b)


def round_2(c, x, seed=2028):
    rng = np.random.default_rng(seed)
    who, n = np.array(c.candidate, object), len(x)
    pen, mel = list(who).index("Le Pen"), list(who).index("Mélenchon")
    top = np.argsort(-x, 1)[:, :2]
    she_is_in = (top == pen).any(1)
    rival = np.where(she_is_in, np.where(top[:, 0] == pen, top[:, 1], top[:, 0]), -1)
    late, miss = rng.uniform(0, LATE_DECIDERS, n), rng.normal(0, RUNOFF_MISS, n)
    transfers = runoff_transfers(c)
    today = (c.poll / c.poll.sum() * 100).to_numpy()[None]
    winner = np.full(n, "", object)
    for k, name in enumerate(who):
        j = rival == k
        if not j.any():
            continue
        t = name if name in transfers else "Lisnard"
        level = RUNOFF_POLLS[t] - le_pen_share(today, transfers[t], np.zeros(1))[0]
        share = le_pen_share(x[j], transfers[t], late[j]) + level + miss[j]
        winner[j] = np.where(share > 50, "Le Pen", name)
    j = ~she_is_in
    a, b = top[j, 0], top[j, 1]
    has_mel, other = (a == mel) | (b == mel), np.where(a == mel, b, a)
    winner[j] = np.where(has_mel, np.where(WITHOUT_LE_PEN + miss[j] > 50, "Mélenchon", who[other]),
                         np.where(miss[j] > 0, who[a], who[b]))
    return (top == mel).any(1), winner


def chances():
    """Chance that Melenchon reaches the runoff, and that Le Pen wins if he does not."""
    c, pull = read("candidates_2027"), second_choice_fit()
    settings, past = fit(pull)
    fix = second_choices_today(c, pull)
    parts = [round_1(c, g, pull, fix, 2027 + i) for i, g in enumerate(settings)]
    x, withdraw = (np.concatenate(v) for v in zip(*parts))
    inside, winner = round_2(c, x)
    pen = winner == "Le Pen"
    out = {}
    for name, m in (("both withdraw", withdraw), ("not both", ~withdraw)):
        out[name] = (inside[m].mean(), (pen & ~inside)[m].sum() / (~inside)[m].sum())
    return out, dict(x=x, inside=inside, winner=winner, candidates=c, past=past,
                     settings=settings)


def main():
    out, m = chances()
    print("settings used:", m["settings"])
    save(pd.DataFrame([(k, *v) for k, v in out.items()],
                      columns=["Philippe and Retailleau", "Mélenchon in runoff",
                               "Le Pen wins if he is out"]), "election_chances")
    x, c = m["x"], m["candidates"]
    low, high = np.percentile(x, (10, 90), axis=0)
    save(pd.DataFrame({"candidate": c.candidate, "poll": c.poll, "average": x.mean(0),
                       "range_low": low, "range_high": high}), "round1_2027", 1)
    own = (m["winner"] == "Mélenchon")[m["inside"]].mean()
    print(f"\nModel's own chance for Mélenchon once in the runoff {own:.1%}; used instead "
          f"{MELENCHON_IN_RUNOFF:.0%}")
    save(m["past"], "election_past", 1)
    print(f"In the 80% range: {(m['past'].in_range == 'yes').mean():.0%}")
    save(runoff_poll_misses(), "runoff_poll_misses", 1)


if __name__ == "__main__":
    main()
