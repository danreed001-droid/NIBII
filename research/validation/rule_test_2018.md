# Rule test: the default plan's added rules, chosen on 2000-2018 and read on 2019-2026

Backtest 2000-01-10 to 2026-12-31, S&P 500 members of each date, 0.15% a trade. Information only.

| | 2000-2018 a year | worst drop | 2019-2026 a year | worst drop |
|---|---|---|---|---|
| Default plan (all rules) | +44.4% | -25.3% | +99.7% | -23.8% |
| Chosen on 2000-2018: without the rules that did not help there | +45.9% | -25.1% | +76.0% | -32.1% |
| Chosen on 2000-2018: without the rules worth under 1 point a year there | +42.3% | -25.6% | +75.2% | -32.1% |
| Boost list (none of the layer) | +11.2% | -85.5% | +37.3% | -42.9% |
| S&P 500 | +4.8% | -55.2% | +15.9% | -33.7% |

19 of 23 rules helped on 2000-2018; 15 of those also helped on 2019-2026.

Dropped for the first chosen plan: fzr, jobwarn, reentry, vz.
Dropped for the second: fallgroup, fzr, jobwarn, prec, reentry, vz, vz2.

## Each rule: the whole plan minus the plan without it, in points a year

| Rule | 2000-2018 | 2019-2026 |
|---|---|---|
| weekly downtrend exit (`major`) | +10.0 | +6.1 |
| grinding-downtrend exit (`overlay`) | +5.9 | +3.7 |
| crash-rebound ranking (`rebound`) | +3.7 | +2.8 |
| candle re-entry and crash-bottom candle (`candle`) | +3.2 | +3.2 |
| stretched-and-warned exit (`stretchwarn`) | +3.1 | +0.0 |
| buying-volume, earnings-jump and near-the-high weighting (`vw`) | +2.8 | +9.2 |
| back to stocks after a rally (`fstock`) | +2.2 | +0.0 |
| price-break haven rule (`pbreak`) | +2.2 | +1.6 |
| near-high earnings sell (`earnsell`) | +2.2 | +2.6 |
| no-T-bills haven pick (`nobil`) | +1.9 | +12.4 |
| run-up skip (`nostretch_down`) | +1.8 | +1.7 |
| narrow-market step-aside (`narrowcash`) | +1.6 | +18.8 |
| fading-energy filter (`pf`) | +1.5 | +0.2 |
| Fed-day hold (`fedday`) | +1.5 | +0.7 |
| resistance-line exit (`resist`) | +1.4 | -3.2 |
| whipsaw switch (`side`) | +1.1 | +1.5 |
| heavy-volume selling: sell part (`vz2`) | +0.9 | -0.3 |
| falling stock-and-industry skip (`fallgroup`) | +0.0 | +2.1 |
| order of the re-entry, step-aside, lower-high and rebound rules (`prec`) | +0.0 | +8.8 |
| unemployment step-aside (`jobwarn`) | -0.0 | +6.2 |
| buy freeze and green light (`fzr`) | -0.2 | +8.3 |
| heavy-volume selling: no new buys (`vz`) | -0.4 | +1.2 |
| break re-entry (`reentry`) | -1.4 | +13.1 |

Limits: each rule's own settings were still chosen with all the years in view, and dropping rules one at a time does not see how they work together. The years after 2018 were in view when the rules were written.
