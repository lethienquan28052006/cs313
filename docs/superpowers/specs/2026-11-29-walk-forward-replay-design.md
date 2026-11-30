# Walk-forward replay design

## Intent

The user wants viewers to understand how D-Tracker predicts one selected keyword/location at a time instead of immediately seeing results for the whole dataset. The selected mode is manual three-stage replay: known window → precomputed forecast → reveal actuals/errors, then advance. Existing backend states remain the source of every model and forecast.

## Chosen approach

Use the current precomputed `StepRecord` and existing `/step`/`series` responses. Add a walk-forward presentation layer to Overview; do not fit anything in the browser, change model parameters or rewrite saved results. A small CSS entrance/pacing effect is permissible only under the explicit label **REPLAY · kết quả đã tính trước**. Do not use a spinner/copy that falsely implies a backend fit is running.

At each stream step, show:

1. **Dữ kiện đã biết:** selected keyword/location, current 104/56/84/336-entry window, actual history and plain phase explanation. The primary guided plot does not reveal future actuals.
2. **Dự báo đã tính:** add fitted reconstruction and forecast for the selected horizon; show `made_at`, horizon date and the selected model/ranks/regime. Copy explicitly says computed earlier by backend.
3. **Đối chiếu thực tế:** reveal only the actual values that exist after the cutoff, show point comparison and normalized/raw MAE as applicable for that selected series. Then allow one click to advance to the next stream step and return to stage 1.

The existing play slider can still choose a step. Any dataset/step/keyword/location/horizon change resets to stage 1. Previous step is available. Changing tabs never recomputes state. Existing Plotly analytic tabs retain full access for an advanced viewer; guided masking applies to Overview controls/cards so `actual_h` and future plot actuals do not leak before reveal.

The current full-history rolling chart moves inside a native `<details>` named `Toàn cảnh`. It is closed by default and remains available on demand; the primary bottom card becomes the selected step journey instead of a full-dataset result.

## Comparison formulas and truthfulness

Let `n=series.n_window`, `horizon=detail.horizon`, `k=min(horizon, detail.future_known)`:

- prediction errors: `abs(forecast[0:k] - actual[n:n+k])`;
- persistence errors: `abs(actual[n-1] - actual[n:n+k])`;
- MAE is the mean on identical first-k pairs, never over future dates without actual data.
- If `k=0`, show `Chưa có dữ liệu thực tế sau window` and no percentage/winner claim.
- If `0<k<horizon`, explicitly display `MAE trên k/horizon bước đã có thực tế`, not a full-horizon claim.
- Colors distinguish actual known history, D-Tracker fit, forecast and revealed future actuals. Raw units persist. No causal or live-computation claims.

## Alternatives considered

- Automatic playback only: useful for a slideshow but lacks deliberate inspection, so it is not the primary interaction.
- One global predicted/error summary: preserves the current confusion between global fitting and future forecasting and does not meet the user's intent.
- Move computation to the backend during interaction: unnecessary because every step/model/forecast is already saved. Real backend refresh remains outside this feature and is never triggered in acceptance.

## Files and scope

Modify only `web/static/index.html`, `web/static/style.css`, `web/static/app.js`, `web/README.md`, static DOM contracts and browser acceptance evidence. No API schema change is required because `series.n_window`, `future_known`, fit/forecast/current map and model metadata already exist.

## Acceptance

- Dataset selection starts at stage 1; CTA transitions stage 1→2→3→next step. Previous/restart works.
- Future actuals are absent from the guided chart, location stats and map hover before reveal; reveal restores them.
- Comparison values match independent hand calculation from the API for complete, partial and zero-known future cases.
- All datasets retain their model output, map/keyword/location/horizon behavior; vjs/API full-suite remains green.
- Fresh headless-subagent desktop/mobile checks cover keyboard/click, transitions, plot rendering, no overflow/console/network errors, no POST/rebuild and screenshots. Model/text agents do not claim subjective visual review from unsupported image input.
