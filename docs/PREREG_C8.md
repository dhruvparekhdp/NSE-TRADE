# C8 trials, pre-registered 5 Dec 2026, not run

These are new trials after the 2020–2026 backtests. They are not a change to
S1–S7 parameters. They have not been executed. A run, when the owner asks,
goes through `lab/evaluate.py` and `lab/ledger.py` and is counted before any
number is reported (plan rule 6). `strategies_enabled` stays empty.

## T_C8_A_COST_FLOOR

Book A. Reject a signal whose round-trip MIS cost is more than 0.25R before
the entry is logged as a pick. Report how many signals each of S1–S5 still
has. Do not change the stop or the target of a strategy to make more of them
survive.

## T_C8_B_TREND_GATE

Book B S6. Skip a new entry when the Nifty 50-day slope is negative or when
fewer than half of `universe_on(date)` close above their own 50-day average.
This is a different rule from F1 (30-day vol rank) and F2 (200-day average).
It does not replace them in code until this trial is run and the owner enables
it. Halves stay 2012–2018 and 2019–2026. Gate is the Book B gate already in
`lab/evaluate.py`.
