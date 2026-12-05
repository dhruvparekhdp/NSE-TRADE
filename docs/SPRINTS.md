# Sprint plan (5 Dec 2026)

Pending work after V0–V6, NSE-001, NSE-003, AUD-3, and NSE-005 were already on
`main`. V7 (live orders) is not a sprint. It needs the owner's written yes.
Nothing in these sprints sets `mode` or `live_orders`.

Merge order when two PRs touch the same files: S1, then S2, then S3, then S7.
The others target `main` and do not share those files, except S12 which sits
on S5.

| Sprint | What | Where it stands |
|---|---|---|
| S1 | Land `fix/c19-review`: Book B paper, Book A paper, portal hubs, news fetch, migrations 005–007. Credentials still go through `config/broker_secrets.py`. | PR |
| S2 | Admin HTTP stays on loopback unless `EXPOSE_HTTP=true`. Optional bearer token. | PR, stacked on S1 |
| S3 | Four-flag live guard (`LIVE_ORDERS_ENABLED` and `LIVE_ORDERS_CONFIRM`, both default off). Does not copy NSE-006's second scheduler. | PR, stacked on S2 |
| S4 | `config/events.json`, 2026 RBI dates corrected, overnight events map to the next Indian session. CPI dates left empty. | PR |
| S5 | Black-Scholes, NFO tick, expiry shift, `fo_costs`. Rates not verified on a contract note. | PR |
| S6 | Diagnostic MFE / MAE / horizon R. Not a ledger trial. | PR |
| S7 | SQLite `.backup` with 30-day retention, wired to `job_backup` on the paper runner. | PR, stacked on S3 |
| S8 | This plan, `CURSOR_NEXT.md`, `PLAN_V9_OPTIONS.md`, the 2020–2026 research note, and unrun C8 trial text. Stopgap scripts that write a PIN or open a socket are not included. | PR |
| S9 | Parse recorder JSONL offline. Price-only bars stay marked. | PR |
| S10 | Cue source chain: fall through on 429 / timeout / empty. No live vendor chosen. | PR |
| S11 | `deploy.yml` SSH step runs only if `ALLOW_SSH_DEPLOY` is `true`. Market-hours guard stays. | PR |
| S12 | Paper vol-book hedge decision. Does not import the broker. | PR, stacked on S5 |

## Still not started, on purpose

These need the server, a broker socket, or a full history download. Tests in
this repo must not open those.

| Ticket | Why it is not in a sprint PR |
|---|---|
| V7 live orders | Owner's written yes. The guard in S3 makes a send harder, it does not enable one. |
| C6 live Angel WebSocket inside the runner | Needs a real session. `data/stream.py` on the paper stack is still a hub the runner does not start. A fake-socket recorder belongs with the deploy, not a silent socket from CI. |
| C1 quotes from that socket | Depends on C6. Yahoo remains the tape fallback until the socket is the source. |
| C7 GDELT news history | Network download, polite rate, run on a machine with the history. Not the server hot path. |
| C8 run the new trials | Definitions are written in S8 before any run. Running them on the same history and reporting that history would break plan rule 6. |
| C9 save keys over SSH | `scripts/stopgap/set_mpin.py` writes a PIN. It stays off git as an executable path. |
| C10 365-day bar store | Depends on the lake layout on the server. Not invented here. |
| C14 opening cards from live minutes | Needs the bars C6 records. |
| C15 Book A outcome column | Needs those minutes. S6 is the pure calculation. |
| C16 Yahoo removal and the shared Angel limiter | Removing Yahoo before C1 has a replacement would blank the tape. |
| Real bhav backfill and the V3 gate table | Owner runs `scripts.download_bhav` on a machine that can reach NSE. |
| Contract-note verification of costs | Owner's note. `verified_against_contract_note` stays false. |
| `holidays_2027.json` | When NSE publishes the list. The loader already refuses a missing year. |

## C8 trials, written and not run

See `docs/PREREG_C8.md`. They are not enabled in `strategies_enabled`.
