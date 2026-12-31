"""Runs every step in order. Takes about a minute."""
import backtest
import election
import figures
import gap_levels
import hedge
import market_view
import simulation
from common import FIGURES

if __name__ == "__main__":
    FIGURES.mkdir(parents=True, exist_ok=True)
    for step in (election, gap_levels, simulation, backtest, market_view, hedge, figures):
        step.main()
