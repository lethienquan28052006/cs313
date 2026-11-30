# Dataset `crypto_5m` — Binance Spot public market data

- Collector: `python -m data_sources.crypto`; no API key and no authenticated/trading endpoint.
- Public endpoints: `https://data-api.binance.vision/api/v3/klines` and `https://api.binance.com/api/v3/klines`, interval `5m`.
- Assets: BTC, ETH, SOL, BNB, AVAX, SUI, RENDER, FET, TAO, DOGE, PEPE, WIF, LINK, UNI, AAVE (USDT pairs).
- Metrics in tensor order: `close_price` = kline field 4, `quote_volume` = field 7, `trade_count` = field 8. Quote volume is the exchange's actual field, not base-volume × close.
- Long CSV schema: `date,volume,query,geo`, where query is metric ID and geo is asset ID. Engine tensor order is `(time,metric,asset)`.
- `date` names the completed interval end in UTC. The collector uses open time + five minutes and excludes rows whose exchange close time is not before fetch time.
- Initial history: three days = 864 timestamps. Later updates append newly closed intervals and preserve prior observations.
- Every timestamp must contain exactly 15 × 3 = 45 finite, non-negative cells on an uninterrupted five-minute grid. Missing cells/gaps are errors; explicit exchange zero-volume/trade values are retained.
- Writes are atomic. A failed/incomplete update leaves the previous valid gzip untouched; the UI must call stale data STALE rather than a successful LIVE update.
- Initial imported snapshot: 2026-11-26T14:30..2026-11-29T14:25 UTC, exactly 864 timestamps / 38,880 rows, 45 cells per timestamp.
- Initial compressed-source SHA-256: `05842edbf5ec10f3190cda3e036df7b5d942815cfa7aa9e952d148d92d2e8185` (changes naturally on later valid appends).
- Interpretation: groups and arrows describe learned activity/price patterns, not literal capital transfer or trading recommendations.
