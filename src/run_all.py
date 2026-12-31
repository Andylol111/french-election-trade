"""Runs every step in order. Takes about ten seconds."""
import backtest
import election
import figures
import gap_levels
import hedge
import market_view
import report_numbers
import simulation
from common import FIGURES

if __name__ == "__main__":
    FIGURES.mkdir(parents=True, exist_ok=True)
    for step in (election, gap_levels, simulation, backtest, market_view, hedge, figures,
                 report_numbers):
        step.main()
