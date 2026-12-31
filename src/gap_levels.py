"""Step 2. The gap assumed after each result, bp. Judgement, with its sources."""
import pandas as pd

from common import save

# lowest, most likely, highest gap after each winner
MAINSTREAM = (73, 103, 124)        # average 100
LE_PEN = (125, 175)                # middle drawn from here, then up to 25bp either side
MELENCHON = (250, 375, 500)
LE_PEN_WIDTH = 25

# Between the rounds the gap is the average of the possible endings
MARKET_CHANCE = (.08, .18, .40)    # chance traders give Melenchon once he is in the runoff
IF_HE_IS_OUT = (.29, .71)          # weight of Le Pen and of a mainstream win


def main():
    save(pd.DataFrame([
        ("Mainstream candidate", 100, "73 to 124",
         "Kepler Cheuvreux 70; Vontobel fair value 100 to 120"),
        ("Le Pen", 150, "100 to 200, 8 in 10 runs between 126 and 173",
         "Kepler Cheuvreux 125 without a majority, 175 with one"),
        ("Mélenchon", 375, "250 to 500",
         "Kepler Cheuvreux 250 without a majority, 500 with one"),
    ], columns=["winner", "average gap, bp", "range drawn, bp", "source"]), "gap_levels")


if __name__ == "__main__":
    main()
