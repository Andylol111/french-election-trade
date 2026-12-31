# French election trade

Data and calculations for a trade on French against German ten-year bonds around the presidential
election of April 2027. Prices are of 23 December 2026.

Two versions of the report are in `report`:

- [Short version](report/pre-work-Bridgewater-AndreHeid-short.pdf), four pages
- [Full version](report/pre-work-Bridgewater-AndreHeid.pdf), five pages

## The trade

1. Buy EUR 25m of French ten-year bonds and sell about EUR 23.3m of German ones.
2. The day after round 1, buy the same again if Mélenchon is in the runoff and the gap between the
   two yields is at least 170bp.
3. Close around 21 May 2027, or later if the gap is still wide. Close the day after round 2 if
   Mélenchon wins.

Before round 1, the trade closes if runoff polls put Mélenchon at 40%, and is reviewed if the gap
passes about 200bp. The simulation always closes on 21 May and does not apply these two rules.

## Running it

    git clone https://github.com/Andylol111/french-election-trade.git
    cd french-election-trade
    pip install -r requirements.txt
    cd src
    python run_all.py

It takes about ten seconds and rewrites everything in `results`. Random seeds are fixed, so the
numbers come out the same each time. Tested with Python 3.13 and the versions in
`requirements.txt`.

| Script | What it does |
|---|---|
| `election.py` | Polls to each candidate's chances, fitted on 2002 to 2022 |
| `gap_levels.py` | The gap assumed after each winner |
| `simulation.py` | 40,000 elections and the result of the trade in each |
| `backtest.py` | The first purchase on 24 past votes, and four tests |
| `market_view.py` | What is priced in: the election, and Mélenchon's chance |
| `hedge.py` | The cost of puts against a Mélenchon win, and early exit rules |
| `figures.py` | The seven figures |
| `report_numbers.py` | Recomputes each number quoted in the reports |

## Where each number comes from

[`results/report_numbers.csv`](results/report_numbers.csv) lists each calculated number in the
reports, the value the code gives, and the file it comes from. Numbers taken from others, such as
the deficit forecasts, are in the footnotes of the reports.

| Short version | Full version | Made from |
|---|---|---|
| Figure 1, gaps | Figure 1, France and Belgium only | `data/yields.csv` |
| Figure 2, what is priced in | | `results/priced_in.csv`, `betting.csv`, `options.csv` |
| Figure 3, four endings | Figure 2 | `results/by_winner.csv` |
| Figure 4, simulated gap | Figure 3 | `src/simulation.py` |
| Figure 5, simulated results | Figure 4 | `results/simulations.csv` |
| Figure 6, past votes | Figure 5 | `results/past_votes.csv`, `french_presidential_votes.csv` |
| Figure 7, if the assumptions are wrong | Figure 6 | `src/simulation.py`, `results/risk.csv` |
| Table 2, past votes | Table 2 | `results/backtest.csv` |

The figures are in `results/figures`.

## Results

EUR million. The two columns are for a gap that averages 170bp or 185bp the day after round 1 if
Mélenchon qualifies.

| Ending | Chance | 170bp | 185bp |
|---|---|---|---|
| Mainstream candidate wins | 34% | +1.09 | +1.09 |
| Le Pen beats Mélenchon | 47% | +0.50 | +0.78 |
| Le Pen beats a mainstream candidate | 16% | +0.09 | +0.09 |
| Mélenchon wins | 3% | -7.46 | -7.18 |
| **All runs** | | **+0.36** | **+0.50** |

These buy the second half in every run in which Mélenchon qualifies. In some of those runs the gap
is below 170bp. Applying the 170bp rule run by run gives +0.36 and +0.48, and -5.5 and -6.2 if he
wins (`results/by_winner_rule_applied.csv`).

`results/simulations.csv` has one row for each simulated election.

## What is priced in

**The election.** Belgium and Italy are heavily indebted too, but do not vote in April. They pay
103bp and 107bp more than Germany, so France without the election is put at about 100bp. The other
44bp of the 144bp is the election. [Vontobel](https://am.vontobel.com/en/insights/a-reality-check-across-the-credit-spectrum)
puts a fair gap at 100bp to 120bp and the election at 30bp to 50bp (`results/priced_in.csv`).

**Mélenchon.** The simulation is averaged again with other chances of a Mélenchon win until the
trade earns nothing. That happens at 7.8% and 9.7% (`results/risk.csv`). Betting markets give him
8.9% (`results/betting.csv`), and bond options fit best with 6.6% (`results/options.csv`).

**The 3.4% used here.** He reaches the runoff in 51% of simulations (`results/election_chances.csv`,
weighted by the chance that Philippe and Retailleau withdraw) and wins 7% of those.

## Backtest

First purchase only, EUR 25m.

| Votes | Number | Average, EUR m | Made money |
|---|---|---|---|
| All with a feared outcome | 24 | +0.09 | 15 |
| Gap already 10bp or more above its earlier average | 5 | +0.31 | 4 |
| Last four French presidential votes | 4 | +0.01 | 2 |

None of the four tests passed (`results/tests.csv`):

| Test | Result | p |
|---|---|---|
| The 24 votes beat ordinary dates | +4.7bp | 0.45 |
| The five with fear in the price beat ordinary dates | +16.0bp | 0.22 |
| Buying after a feared candidate reaches a runoff pays, 18 runoffs | -0.44 usual moves | 0.95 |
| Buying after fear builds up pays on dates without votes | -7.3bp | |

The history does not prove the trade. The case for it is that Mélenchon looks less likely to win
than betting odds say.

## Assumptions to question

- The gap after each winner is a judgement. If it settles near 175bp under Le Pen, the average
  result is about zero or a small loss (`results/other_gap_levels.csv`).
- The jump after round 1 has no French precedent.
- Mélenchon's chance in a runoff is set at 7%. The model gives about 2%.
- The chance that Philippe and Retailleau both withdraw is set at one in three.
- The election model missed badly in 2022: Mélenchon and Pécresse were both outside its range.
- The option prices are settlement prices without open positions.

Sources are in `data/SOURCES.md`.
