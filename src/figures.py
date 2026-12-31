"""Step 6. The seven figures, black and white."""
import datetime as dt

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import election
from common import FIGURES, GAP_NOW, RESULTS, yields
from simulation import DAYS, ENDINGS, ROUND_1, ROUND_2, jump_to, results, simulate

plt.rcParams.update({"font.family": "Times New Roman", "font.size": 12,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 12, "axes.titlelocation": "left",
                     "axes.titleweight": "bold"})
SHADES = {"Mélenchon wins": "k", "Le Pen beats a mainstream candidate": ".85",
          "Le Pen beats Mélenchon": ".5", "Mainstream candidate wins": "w"}


def store(fig, name):
    fig.savefig(FIGURES / f"{name}.png", dpi=200, bbox_inches="tight", facecolor="w")
    plt.close(fig)


def gap_history():
    names = {"FR": "France", "BE": "Belgium", "IT": "Italy", "ES": "Spain", "PT": "Portugal",
             "AT": "Austria", "FI": "Finland", "NL": "Netherlands", "IE": "Ireland"}
    y = yields()["2025":] * 100
    gap = pd.DataFrame({n: y[f"{c}10"] - y.DE10 for c, n in names.items()}).ffill(limit=3)
    week = gap.resample("W-WED").last()
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.1),
                               gridspec_kw=dict(width_ratios=(1.45, 1), wspace=.62))
    for name, line in (("France", "-"), ("Belgium", "--"), ("Netherlands", ":")):
        a.plot(week[name], color="k", ls=line, lw=1.5)
        a.text(week.index[-1], week[name].iloc[-1], f"  {name} {week[name].iloc[-1]:.0f}",
               va="center")
    a.set(ylim=(0, 180), title="(a) Gap to Germany, bp")
    a.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
    a.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    rise = (gap.iloc[-1] - gap["2026-06":"2026-08"].mean()).sort_values()
    b.barh(rise.index, rise, .65, edgecolor="k", lw=.8,
           color=[{"France": "k", "Belgium": ".5"}.get(n, "w") for n in rise.index])
    for i, v in enumerate(rise):
        b.text(max(v, 0) + 1.5, i, f"{v:+.0f}".replace("-", "−"), va="center")
    b.axvline(0, color="k", lw=.8)
    b.set(xlim=(-6, 76), xticks=[], title="(b) Rise since the summer, bp")
    b.spines[["bottom", "left"]].set_visible(False)
    b.tick_params(axis="y", length=0)
    store(fig, "gap_history")


def short(name):
    """Mainstream candidates are called moderates in the figures."""
    name = name.replace("a mainstream candidate", "a moderate")
    return name.replace("Mainstream candidate wins", "Moderate wins")


def money(low, high):
    text = lambda v: f"{'+' if v > 0 else '−'}€{abs(v):.1f}"
    same = f"{low:.1f}" == f"{high:.1f}"
    return f"{text(low)}m" if same else f"{text(low)} to {text(high)}m"


def tree(run):
    x = {j: results(run, j) for j in (170, 185)}
    inside, his, her = run["inside"], run["melenchon"], run["le_pen"]
    p_in = inside.mean()
    p_his = his.sum() / inside.sum()
    p_her = (her & ~inside).sum() / (~inside).sum()
    fig, ax = plt.subplots(figsize=(10.4, 3.4))
    ax.axis("off")
    ax.set(xlim=(0, 102), ylim=(0, 104))

    def box(cx, cy, text, width, height=15, line=.8):
        ax.add_patch(plt.Rectangle((cx - width / 2, cy - height / 2), width, height,
                                   fc="w", ec="k", lw=line))
        ax.text(cx, cy, text, ha="center", va="center", fontsize=11, linespacing=1.25)

    def branch(a, b, chance):
        ax.plot((a[0], b[0]), (a[1], b[1]), "k", lw=.8 + 3 * chance)
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 3.2, f"{chance:.0%}", ha="center",
                fontsize=11, bbox=dict(fc="w", ec="none", pad=.8))

    branch((14, 50), (30, 75), p_in)
    branch((14, 50), (30, 25), 1 - p_in)
    branch((50, 75), (63, 90), p_his)
    branch((50, 75), (63, 63), 1 - p_his)
    branch((50, 25), (63, 37), p_her)
    branch((50, 25), (63, 10), 1 - p_her)
    box(8, 50, "Today\n144bp", 12)
    box(40, 75, "Mélenchon in runoff\n170 to 185bp", 20)
    box(40, 25, "Mélenchon out\n114bp", 20)
    for cy, name, level in ((90, "Mélenchon wins", 375), (63, "Le Pen beats Mélenchon", 150),
                            (37, "Le Pen beats a mainstream candidate", 150),
                            (10, "Mainstream candidate wins", 100)):
        m = ENDINGS[name](run)
        amount = money(x[170][m].mean(), x[185][m].mean())
        box(82, cy, f"{short(name)} ({m.mean():.0%})\n{level}bp, {amount}", 38, 17, 1.5)
    for cx, text in ((8, "Now"), (40, "First round"),
                     (82, "Second round: final gap, average result")):
        ax.text(cx, 101, text, ha="center", fontsize=11, weight="bold")
    store(fig, "scenarios")


def paths(run):
    gap = jump_to(run, 185) + GAP_NOW
    marks = ((-1, dt.date(2026, 12, 30)), (ROUND_1, dt.date(2027, 4, 12)),
             (ROUND_2, dt.date(2027, 4, 26)), (DAYS - 1, dt.date(2027, 5, 21)))
    days = np.interp(np.arange(-1, DAYS), [m[0] for m in marks], [m[1].toordinal() for m in marks])
    days = [dt.date.fromordinal(int(round(d))) for d in days]
    fig, axes = plt.subplots(1, 4, figsize=(11, 2.4), sharey=True, gridspec_kw=dict(wspace=.09))
    for ax, name in zip(axes, list(ENDINGS)[:4]):
        m = ENDINGS[name](run)
        low, middle, high = np.c_[[GAP_NOW] * 3, np.percentile(gap[m], (10, 50, 90), axis=0)]
        ax.fill_between(days, low, high, color=".85", lw=0)
        for i in np.flatnonzero(m)[[3, 11, 29]]:
            ax.plot(days, np.r_[GAP_NOW, gap[i]], color=".55", lw=.6)
        ax.plot(days, middle, "k", lw=1.8)
        ax.axhline(GAP_NOW, color="k", lw=.6, ls=":")
        for d in (ROUND_1 + 1, ROUND_2 + 1):
            ax.axvline(days[d], color="k", lw=.5, ls="--")
        ax.set_title(f"{short(name)}\n({m.mean():.0%} of runs)", fontsize=11)
        ax.text(days[-1], middle[-1] + (16 if middle[-1] < 300 else -45), f"{middle[-1]:.0f}",
                ha="right", weight="bold")
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.set_ylim(50, 480)
    axes[0].set_ylabel("Gap to Germany, bp")
    store(fig, "simulated_paths")


def outcomes(run):
    x = results(run, 185)
    groups = [(name, ENDINGS[name](run)) for name in SHADES]
    count = [round(100 * m.mean()) for _, m in groups]
    count[2] += 100 - sum(count)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 2.5),
                               gridspec_kw=dict(width_ratios=(1.55, 1), wspace=.17))
    at = 0
    for (name, m), n in zip(groups, count):
        a.bar(np.arange(at, at + n), np.percentile(x[m], (np.arange(n) + .5) / n * 100), .85,
              color=SHADES[name], edgecolor="k", lw=.6)
        places = {3: (5, -6.3, "left"), 16: (at + 1, -2.4, "left")}
        cx, cy, side = places.get(n, (at + n / 2, 2.6, "center"))
        a.text(cx, cy, f"{short(name)} ({n})", ha=side, fontsize=10.5)
        at += n + 1
    a.axhline(0, color="k", lw=.8)
    a.set(xticks=[], ylim=(-9.5, 3.4), ylabel="Result, € million",
          title="(a) 100 representative elections, one bar each")
    a.spines["bottom"].set_visible(False)
    b.hist([x[m] for _, m in groups], np.arange(-10, 3.01, .25), stacked=True,
           color=list(SHADES.values()), edgecolor="k", lw=.4,
           weights=[np.full(m.sum(), 100 / len(x)) for _, m in groups])
    b.axvline(0, color="k", lw=.8)
    b.set(xlabel="Result, € million", title="(b) All 40,000 runs, % of runs")
    store(fig, "results")


def sensitivity(run, chances):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 2.35), gridspec_kw=dict(wspace=.2))
    levels = np.arange(130, 186, 5)
    runs = [simulate(chances, 100, v) for v in levels]
    chance = np.linspace(0, .14, 60)
    his = run["melenchon"]
    for jump, line, spot in ((170, "--", (131, .28)), (185, "-", (152, .58))):
        a.plot(levels, [results(r, jump).mean() for r in runs], "k", ls=line, lw=1.6)
        a.text(*spot, f"{jump}bp after round 1", fontsize=10.5)
        x = results(run, jump)
        b.plot(100 * chance, (1 - chance) * x[~his].mean() + chance * x[his].mean(), "k",
               ls=line, lw=1.6)
    for ax in (a, b):
        ax.axhline(0, color="k", lw=.8)
    top = a.get_ylim()[1]
    a.axvline(150, color="k", lw=.6, ls=":")
    a.text(150.7, top * .93, "assumed", fontsize=10.5)
    top = b.get_ylim()[1]
    betting = pd.read_csv(RESULTS / "betting.csv").set_index("winner").chance["Mélenchon"]
    options = pd.read_csv(RESULTS / "options.csv")["chance he wins"][1]
    for value, name, height in ((100 * his.mean(), "this paper", .93),
                                (100 * options, "options", .93), (100 * betting, "betting", .8)):
        b.axvline(value, color="k", lw=.6, ls=":")
        b.text(value + .12, top * height, name, fontsize=10.5)
    a.set(ylabel="Average result, € million",
          title="(a) By where the gap settles if Le Pen wins, bp")
    b.set(title="(b) By Mélenchon's true chance of winning, %")
    store(fig, "sensitivity")


def backtest():
    t = pd.read_csv(RESULTS / "past_votes.csv")
    f = pd.read_csv(RESULTS / "french_presidential_votes.csv").tail(4)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 2.6),
                               gridspec_kw=dict(wspace=.16, width_ratios=(1.7, 1)))
    a.bar(range(len(t)), t.result, .7, color=np.where(t.fear >= 10, ".35", "w"),
          edgecolor="k", lw=.8)
    a.set_xticks(range(len(t)), [f"{c} {v[2:4]}" for c, v in zip(t.country, t.vote)],
                 rotation=90, fontsize=10)
    a.set_title("(a) First step on 24 past votes, € million; dark: fear already in the price")
    year = f.vote.str[:4]
    b.bar(year, f.result, .55, color=np.where(year == "2017", ".35", "w"), edgecolor="k", lw=.8)
    for i, v in enumerate(f.result):
        b.text(i, v + (.02 if v > 0 else -.02), f"{v:+.2f}".replace("-", "−"), ha="center",
               va="bottom" if v > 0 else "top")
    b.set(ylim=(-.45, .4), title="(b) Last four French presidential votes")
    for ax in (a, b):
        ax.axhline(0, color="k", lw=.8)
    store(fig, "backtest")


def priced_in(run):
    betting = pd.read_csv(RESULTS / "betting.csv").set_index("winner").chance["Mélenchon"]
    options = pd.read_csv(RESULTS / "options.csv")["chance he wins"][1]
    even = 100 * pd.read_csv(RESULTS / "risk.csv")["break-even chance"]
    split = pd.read_csv(RESULTS / "priced_in.csv").set_index("item").bp
    calm, vote = split["France without the election"], split["Election"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 2.1), gridspec_kw=dict(wspace=.3))
    a.barh([0], [calm], .5, color=".75", edgecolor="k", lw=.8)
    a.barh([0], [vote], .5, left=[calm], color="w", edgecolor="k", lw=.8)
    a.text(calm / 2, 0, f"Without the election\n{calm:.0f}", ha="center", va="center")
    a.text(calm + vote / 2 + 4, 0, f"Election\n{vote:.0f}", ha="center", va="center")
    for name, side in (("Belgium", "right"), ("Italy", "left")):
        a.axvline(split[name], ymin=.12, ymax=.83, color="k", lw=.9, ls="--")
        a.text(split[name] + (1 if side == "left" else -1), .42, f"{name} {split[name]:.0f}",
               ha=side, fontsize=10.5)
    a.set(yticks=[], ylim=(-.45, .55), xlim=(0, 150), title="(a) What makes up the 144bp gap")
    a.spines["left"].set_visible(False)
    names = ("My simulations", "Bond options", "Betting markets")
    values = np.array((run["melenchon"].mean(), options, betting)) * 100
    b.axvspan(*even, color=".88", lw=0)
    b.text(even.mean(), 2.62, "trade breaks even", ha="center", fontsize=10.5)
    b.barh(names, values, .55, color=("k", ".6", "w"), edgecolor="k", lw=.8)
    for i, v in enumerate(values):
        b.text(v + .15, i, f"{v:.1f}", va="center")
    b.set(xlim=(0, 12), ylim=(-.5, 2.95), title="(b) Mélenchon's chance of winning, %")
    b.tick_params(axis="y", length=0)
    store(fig, "priced_in")


def main():
    chances, _ = election.chances()
    run = simulate(chances)
    gap_history()
    priced_in(run)
    tree(run)
    paths(run)
    outcomes(run)
    sensitivity(run, chances)
    backtest()
    print("\nfigures written to results/figures")


if __name__ == "__main__":
    main()
