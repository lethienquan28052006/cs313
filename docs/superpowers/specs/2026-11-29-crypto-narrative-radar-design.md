# Crypto Narrative Radar design

## Intent and approved scope

Build an observational D-Tracker demo for a viewer who does not know trading terminology. The viewer should see individual coins, their fixed narrative labels, groups learned from behaviour, and price/activity trends at an understandable five-minute cadence. There are **no buy/sell/hold recommendations, portfolio simulations, orders, wallet connections or claims of profitable trading**.

The approved configuration is 15 individual coins × three metrics × five-minute observations. Live snapshot collection and precomputed replay share the same data/model pipeline. The initial history is three days so first precompute remains practical; data then appends five minutes at a time without rewriting earlier observations.

## Tensor and catalogues

Conceptually the tensor is `(metrics, assets, time) = (3, 15, T)`. The existing engine consumes `(T, K, L) = (time, metrics, assets)`; the collector's long CSV uses `date,query,geo`, where `query` is a metric ID and `geo` is an asset ID.

Metrics, in order:

1. `close_price`: last trade price of the completed five-minute interval, USDT.
2. `quote_volume`: Binance kline field 7, actual quote-asset volume rather than `base volume × close`.
3. `trade_count`: Binance kline field 8; a trade-activity measure, not Google search interest.

Assets, in order, with fixed display-only narratives:

| Narrative | Assets |
|---|---|
| Core | BTC, ETH |
| Layer-1 | SOL, BNB, AVAX, SUI |
| AI | RENDER, FET, TAO |
| Meme | DOGE, PEPE, WIF |
| DeFi | LINK, UNI, AAVE |

Narratives are not an input axis and are not forced onto `Wloc`. The UI shows fixed narrative labels and learned `Wloc` groups separately. A learned grouping may disagree with a narrative, change over time or have no active diffusion arrows; all are valid outcomes.

The timestamps name interval **end** in UTC: open time 10:00 becomes snapshot `10:05`. All 15 × 3 values must exist for a timestamp. Only completed bars enter the tensor. Missing bars/values are errors, never silently converted to zero. A real zero-volume/zero-trade bar returned by the exchange remains zero.

## Source and fetching

Use Binance Spot public `GET /api/v3/klines?symbol=<COIN>USDT&interval=5m`, with `https://data-api.binance.vision` and `https://api.binance.com` as public endpoints. No API key, trading endpoint, CCXT, pandas or new runtime dependency is necessary; Python standard-library HTTP/CSV plus existing NumPy are sufficient. A live preflight on 2026-11-29 retrieved one valid five-minute bar for all 15 symbols from both endpoints.

One initial request per asset retrieves up to 864 completed bars (three days). Incremental fetches start at the first unseen open time and retain closed bars only. Fetch all assets successfully before atomically replacing `data/processed/crypto_5m.csv.gz`; an error leaves the previous snapshot untouched and is displayed as stale data, not fake LIVE success.

## Model configuration and causal scale

Dataset ID: `crypto`. State: `data/processed/state/crypto.state.json.gz`.

- five-minute steps: `lc=576` (48 hours), `lf=12` (one hour), `period=288` (24 hours), `dt=1`, `time_scale=12` (one ODE unit per hour).
- horizons: `1,3,6,12` steps; default `6` = 30 minutes.
- rank grids: `dk=(1,2,3)`, `dl=(2,3,4)`, `ds=(0,1,2)`, minimum `(1,2,0)`.
- `map_view="network"`; assets have no fabricated geographic coordinates.

For this live dataset only, add a causal `scale="max_each"` normalization: `lo=0` and `hi=max` independently for every `(metric,asset)` over the first known `lc=576` observations, then freeze both arrays on resume. This preserves non-negative input even if a later value falls below the initial minimum. A new high may exceed 1; do not clip it or silently rescale historical steps. Raw values are always de-normalized for display. Existing datasets retain their normalization and state unchanged.

This deliberately replaces offline whole-history min-max for crypto to avoid future-derived scaling in walk-forward/live updates. The consequence is that some later normalized values can exceed 1; this is an explicit scale convention, not a model forecast error.

## Page and interactions

Reuse Aurora, vanilla JS and bundled Plotly. No framework or remote front-end dependency.

### Overview — groups and trends first

- Replace the geographic map only for `map_view="network"` with a deterministic node layout grouped spatially by fixed narrative; colour encodes learned `Wloc` group. Nodes are coins, labelled with symbol and region/narrative.
- Mode buttons show current value, model forecast and learned groups. Current/raw and forecast units remain explicit. The forecast mode is optional inspection, never a trading recommendation.
- Selecting a node updates coin details and the three-phase walk-forward already used by other datasets. Preserve the existing distinction between fit within the known window and out-of-sample forecast.
- Selected close-price trends show true USDT values. Group comparisons may rebase observed close prices to 100 at the comparison start, clearly labelled; raw price and volume/trade units are not mixed on one axis.
- Written insights say `coin`, `nhóm coin` and `tín hiệu`, not country/region. They never call activity volume capital transferred between owners.

### Diffusion — secondary explanation

The Trend tab reuses `arrows` from `F[i,j,j'] = D[i,j,j'] × max(0,w[j']-w[j])`, with source `j'` and destination `j`; it never draws from `D` alone. Learned groups are hubs in a network rather than fake map coordinates. Copy states: “lan truyền tín hiệu được mô hình ước lượng, không phải dòng tiền thật”. No literal claim such as “BTC sent money to AI”, fixed BTC→L1→AI sequence, precise lead-lag duration or investor-nationality inference.

## Freshness, scheduling and failure behaviour

- Manual refresh and automatic scheduling use the same single-job guard and a single writer per dataset. Never run crypto precompute concurrently with `run.sh` or another dataset writer during acceptance/build.
- `CRYPTO_AUTO=1` enables a daemon scheduler aligned to five-minute boundaries through FastAPI lifespan; default/test/acceptance mode is off. Shutdown signals the scheduler rather than leaving an externally managed process.
- After a successful scheduled fetch, resume `web.store crypto`, purge its API cache and expose `finished_at`, last successful snapshot, freshness and any error through existing job metadata.
- A failure keeps the last good snapshot, changes wording to `STALE` with age/error and never blocks GET replay.
- While the viewer is on the latest crypto snapshot in phase 0, a small polling loop may automatically load a newly completed backend snapshot. If the viewer selected an earlier step or is inspecting/revealing a forecast, do not reset their selection/phase; show “có snapshot mới” and let them return to latest explicitly. Delayed responses retain current request-identity guards.
- Backend precomputation is real only when refresh/scheduler runs. Browser replay never implies a fit is in progress.

## Verification and evidence

Every feature follows RED→GREEN. Unit/API tests use static Binance-shaped fixtures and run no real network. Tests cover raw field indices, interval-end UTC, active-bar exclusion, missing-cell rejection, all 15/order/three metrics, causal scaling, appended-resume identity, five-minute horizon dates, no geographic coords, network arrow source/destination and job/stale behaviour.

Run the existing full suite after every task. Record all protected hashes before building crypto and verify other states/source blobs unchanged. Record fit plus h=6 forecast errors against persistence on the same known pairs; make no winner claim if D-Tracker is worse.

A fresh headless-browser subagent performs implementation-final desktop/mobile acceptance with no POST/rebuild/refresh, automatic scheduling disabled and at most three screenshots. It checks both fixed/learned groups, node/detail sync, trends, walk-forward masking/comparison, arrows, stale copy, delayed responses, automatic non-interruption where testable through GET fixtures, overflow and zero console/network errors. A separate browser round runs after any fix.

## Non-goals

No exchange/regional mode, funding rate, Google Trends search proxy, one-second model updates, arbitrary alternative timeframes, trade execution, investment recommendations or profitability promises in this iteration.

## Documentation and preserved work

Update the root/web data documentation after the state works. Keep all current uncommitted work in the native tree. No commit, push, dependency installation or external service change. Acceptance/review artifacts stay under this plan's `.superpowers/sdd/` workspace and approved temp directory.
