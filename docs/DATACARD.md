# Data card

## Coverage

3,424,097 draws, 529 games with draws out of 608 in the catalogue, 99 countries and territories, 1812-12-18 to 2026-12-24. 293,799 rows say how many people won the top prize.

The draws are uneven. The United States has 54.8 % of them, because its daily games are drawn two or more times a day. Compare games or countries, not raw counts.

| country   |   draws |   games |   pct | first      | last       |
|:----------|--------:|--------:|------:|:-----------|:-----------|
| US        | 1877764 |     187 |  54.8 | 1976-04-10 | 2026-12-24 |
| CA        |  236355 |      39 |   6.9 | 1978-11-18 | 2026-12-19 |
| RU        |  234346 |       5 |   6.8 | 2008-11-10 | 2026-12-24 |
| IT        |   96495 |       4 |   2.8 | 1871-01-07 | 2026-12-21 |
| MX        |   62433 |      13 |   1.8 | 1984-08-19 | 2026-12-23 |
| PH        |   57281 |       9 |   1.7 | 2007-01-03 | 2026-12-24 |
| PL        |   50684 |       7 |   1.5 | 1957-01-27 | 2026-12-23 |
| CN        |   39609 |       8 |   1.2 | 2002-01-01 | 2026-12-22 |
| MY        |   38201 |       9 |   1.1 | 1985-04-25 | 2026-12-23 |
| BR        |   34567 |      10 |   1   | 1962-09-15 | 2026-12-21 |
| FI        |   29866 |       4 |   0.9 | 1971-01-10 | 2026-12-22 |
| DE        |   29863 |       5 |   0.9 | 1955-10-09 | 2026-12-23 |
| PR        |   29358 |       6 |   0.9 | 1991-07-19 | 2026-12-23 |
| FR        |   27790 |       4 |   0.8 | 1976-05-19 | 2026-12-23 |
| LV        |   27685 |       3 |   0.8 | 2000-01-08 | 2026-12-06 |
| SK        |   27336 |       8 |   0.8 | 1957-04-28 | 2026-12-21 |
| NZ        |   25805 |       3 |   0.8 | 1987-08-01 | 2026-12-22 |
| TW        |   25428 |       6 |   0.7 | 2003-04-07 | 2026-12-22 |
| GR        |   25237 |       4 |   0.7 | 1990-12-05 | 2026-12-22 |
| UA        |   24764 |       4 |   0.7 | 2001-04-11 | 2026-12-23 |
| LT        |   24309 |       2 |   0.7 | 1995-11-06 | 2026-12-21 |
| BE        |   22381 |       3 |   0.7 | 1978-02-04 | 2026-12-21 |
| ES        |   21806 |       8 |   0.6 | 1812-12-18 | 2026-12-23 |
| HU        |   20616 |       5 |   0.6 | 1957-03-09 | 2026-12-21 |
| IE        |   20520 |       3 |   0.6 | 1988-04-16 | 2026-12-21 |

## Where the draws come from

1,634 source files from 137 websites. The largest is `www.lotteryextreme.com`, with 23 % of the draws. Most games rest on a single source. Where two sources overlapped they were compared; if they disagreed, the lottery itself was preferred.

Known limits:

- Some third-party sites copy each other, so two that agree are not always two independent sources.
- For a few games the order of the balls, the extra ball or the time of day of the draw is not known. Those fields are empty, not guessed.
- `jackpot_winners` is empty when the source does not say. `jackpot_winners_status` marks periods in which a source only reported draws with a winner.
- Money is in the currency of the draw. Older amounts are not adjusted for inflation.

## Randomness

757 sets of rules were tested. After correcting for the number of tests (Benjamini-Hochberg, 5 %), 12 show main numbers that are not uniform, and 2 of 109 show extra balls that are not. A flag is a reason to look, not proof of fraud: errors in an old archive, a physical set of balls or a wrong rule date can all cause one. `research/` has the cases we looked into.

Tests use one set of rules at a time (`regime_id`) and skip repeated copies of a draw. When the expected count of a cell is under 5, `chi2_asymptotic_valid` is false.

## Money and laws

- Sales, revenue and surplus are different things. `accounting_basis` says which one each row is; do not add them.
- Figures by country compare countries, not households.
- National totals of unclaimed prizes mix different years.
- Some addresses in the governance and price tables point to the home page of the regulator, because the exact page moves.

## People

Private winners, claimants and minors are not named. Public officials, historical figures and people convicted in court appear only where the case needs it. A case without a conviction is marked as such.
