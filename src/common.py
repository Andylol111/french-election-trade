"""Paths, constants and bond arithmetic shared by the other scripts."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"

GAP_NOW = 144.2        # French less German ten-year yield, bp, 23 December 2026
SIZE = 25              # EUR m of French bonds in each purchase
DURATION = 7.84        # % price change of a French ten-year bond per 1% of yield
CONVEXITY = 0.0075     # price gained back, % per (100bp)^2, times 100
INCOME = 28.8          # yearly income of the position, in bp of yield
DEALING = 2            # bp of yield per purchase, there and back


def price_change(gap_change):
    """Result of owning EUR 100m of France against Germany when the gap moves, EUR m."""
    unit = DURATION / 100
    return -(unit * gap_change - 0.5 * CONVEXITY / 100 * gap_change ** 2)


def yields():
    return pd.read_csv(DATA / "yields.csv", index_col="date", parse_dates=True)


def save(table, name, digits=3):
    table.round(digits).to_csv(RESULTS / f"{name}.csv", index=False)
    print(f"\n{name}\n{table.round(digits).to_string(index=False)}")


def eur_million(bp):
    """bp of yield on one purchase of EUR 25m, in EUR m."""
    return np.asarray(bp) * SIZE * DURATION / 1e4
