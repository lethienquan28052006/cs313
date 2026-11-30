# Regime matrices UI — short design

## Intent

The user wants to inspect \(a_{ij}\) and \(d_{ijj'}\) for each D-Tracker regime directly on the existing UI. The primary need is exact numeric inspection, not another forecast chart.

## Chosen approach and alternatives

Chosen: a read-only numeric matrix card in **Bên trong mô hình**, using the saved model of the selected regime and a regime dropdown. Alternatives rejected: heatmap-only (small coefficients are difficult to read) and exposing only raw JSON (unfriendly, and existing step A/D belongs to `window_model`, not necessarily the active regime model).

## Behavior

- New GET `/api/{ds}/regime/{id}` reads `StreamState.regimes[id].model`. `-1` means latest regime. No fit/update/model mutation.
- Response: `{id,start,end,ranks,A,D,key_groups,loc_groups,model_kind:"active_regime"}`. A has shape `(dk,dl)` with `A[i][j]`. D has shape `(dk,dl,dl)` with `D[i][j][j']`; full JSON float precision is preserved. Group labels/members derive from the same regime model, not `step.window_model`.
- Card includes a regime selector, A/D segmented control, metadata/ranks, and for D a `K_i` selector. K/L columns include compact group labels/members.
- A table row is `K_i`, column `L_j`. D table uses **transposed display for readability: row = source `j'`, column = destination `j`**, with cell value exactly `D[i][j][j']`. Explicit text states this mapping. Diagonal/lack of diffusion is not invented as an arrow.
- Values use enough significant digits / scientific notation for very small coefficients and have full-value hover text.
- Picking a regime changes only this card, not the current forecast/step. By default the card follows the current step's regime; changing dataset/step resets that follow state. A manually picked regime remains when switching tabs until the dataset/step changes.
- Dataset/regime/A-D/K/request changes invalidate old panel content and use a request serial guard. Crypto interaction generation also increments so matrix inspection cannot accidentally trigger auto-follow.
- Desktop/mobile tables scroll horizontally without widening the document. Existing geo/network/journey behavior remains unchanged.

## Verification

- API unit test compares every A/D value to the saved model of both an early and latest crypto regime, verifies shape/nonnegative coefficients/group metadata, latest `-1`, invalid index and unchanged state hash.
- Static DOM tests cover required controls/panel IDs and pending content contract.
- Fresh browser subagent after implementation: independently compare selected table cells to saved API matrices for at least two crypto regimes and one 4×4 author-dataset regime, D source/destination order, small-value formatting, follow-vs-pinned behavior, delayed response identity, mobile overflow and zero errors. Scheduling disabled during acceptance; no POST/fetch/rebuild.
- Keep all computations/state unmodified. End with full tests; restart only the managed server and restore `CRYPTO_AUTO=1` after acceptance.

## Scope and tooling

Small change to `web/server.py`, `web/static/index.html`, `web/static/app.js`, `web/static/style.css`, focused tests and `web/README.md`. Preserve native uncommitted work, no new dependency or git mutation. Update docs/interfaces.md with the endpoint contract.
