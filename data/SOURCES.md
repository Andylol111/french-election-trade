# Sources

The LSEG and Eurex prices belong to their owners and are licensed. They are not free to reuse.

| File | Contents | Source |
|---|---|---|
| `yields.csv` | Government bond yields, daily closes, % | LSEG Workspace, `B_YLD_1` |
| `overnight_rate.csv` | Euro overnight rate, %. EONIA less 0.085 until 1 October 2019, then €STR | ECB |
| `futures.csv` | French ten-year bond future, settlement | Eurex, through LSEG |
| `options_may_2027.csv` | Options on that future expiring 21 May 2027, settlement of 23 December 2026 | Eurex, through LSEG |
| `betting_odds.csv` | Prices of each candidate, daily | [Kalshi](https://kalshi.com/markets/kxfrenchpres/market/kxfrenchpres-27) |
| `votes.csv` | 24 euro-area votes and the outcome that was feared | Own list, fixed before looking at prices |
| `votes_france.csv` | French presidential votes | French Interior Ministry |
| `runoffs.csv` | 18 votes in which a feared candidate reached a runoff | Own list |
| `gaps_runoff_countries.csv` | Ten-year yield (Brazil eight-year) less Germany's, or the United States' outside Europe, bp | LSEG; London Strategic Edge |

In `election`:

| File | Contents | Source |
|---|---|---|
| `polls_round1.csv` | First-round polls, 2002 to 2022 | [Wikipedia](https://en.wikipedia.org/wiki/Opinion_polling_for_the_2022_French_presidential_election) and the pages for earlier elections |
| `polls_runoff.csv` | Runoff polls, 2002 to 2022 | Same |
| `results_round1.csv` | Results; `position` runs from -2 (radical left) to 2 (far right) and is my own | [French Interior Ministry](https://www.archives-resultats-elections.interieur.gouv.fr/) |
| `candidates_2027.csv` | Poll averages of December 2026 and share of voters sure of their choice | [Ipsos](https://www.ipsos.com/fr-fr/presidentielle-2027-intentions-de-vote-enquete-electorale-decembre-2026), [Toluna](https://tolunacorporate.com/wp-content/uploads/2026/12/Rapport-Toluna-Harris-Interactive-Barometre-Presidentielle-2027-Vague-12-M6-RTL-LExpress-21-decembre-2026.pdf), Ifop, OpinionWay; certainty from [Ifop, in TF1 Info](http://www.tf1info.fr/politique/elections/presidentielle/presidentielle-2027-le-pen-melenchon-lisnard-pour-quels-candidats-les-electeurs-sont-ils-les-plus-incertains-de-leur-choix-2483290.html) |
| `runoff_transfers.csv` | How each group of voters would vote in a runoff | Toluna, 15 to 17 December 2026; groups it does not cover are assumed |
| `vote_by_age_2026.csv` | Vote by age | Ipsos, December 2026 |
| `vote_by_age_2021.csv`, `candidates_2021.csv`, `second_choices_2021.csv` | Vote by age and second choices | [Ipsos, December 2021](https://www.ipsos.com/sites/default/files/ct/news/documents/2021-12/Rapport%20Ipsos_CEVIPOF%20LEMONDE%20FJJ%20_Enque%CC%82te%20e%CC%81lectorale%202022%20vague%203%20-%20De%CC%81cembre%202021%20.pdf) |
| `vote_by_age_2022.csv`, `turnout.csv` | Vote and turnout by age, April 2022; turnout stated in December 2026 | Ipsos |
| `population.csv` | People by age, latest year | [Eurostat](https://ec.europa.eu/eurostat/databrowser/view/demo_pjan/default/table) |

Gap levels in `src/gap_levels.py`:

- [Kepler Cheuvreux, 14 December 2026, published by Renalco](https://renalco.ch/news/the-oat-strikes-back/)
- [Vontobel, 8 December 2026](https://am.vontobel.com/en/insights/a-reality-check-across-the-credit-spectrum)
