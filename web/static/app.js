/* D-Tracker demo front-end. Plain JS + Plotly, no build step. */
"use strict";

Plotly.setPlotConfig({ topojsonURL: "/static/vendor/topojson/" });

const S = { ds: null, meta: null, kw: 0, loc: 0, h: 7, step: 0, detail: null, series: null,
            view: "overview", mapMode: "now", playing: null, jobTimer: null };
const $ = (id) => document.getElementById(id);
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const GC = () => [0, 1, 2, 3, 4, 5].map((i) => css(`--g${i}`));
const unitWord = () => (S.meta.freq === "D" ? "ngày" : "tuần");
const fmt = (x, d = 1) => (x == null || Number.isNaN(x) ? "–" : Number(x).toFixed(d));

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

function baseLayout(extra = {}) {
  return Object.assign({
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: css("--ink"), size: 12, family: "system-ui, sans-serif" },
    margin: { l: 48, r: 12, t: 10, b: 36 },
    xaxis: { gridcolor: css("--line"), zerolinecolor: css("--line") },
    yaxis: { gridcolor: css("--line"), zerolinecolor: css("--line") },
    legend: { orientation: "h", y: -0.18 },
    hovermode: "x unified",
  }, extra);
}
const PCFG = { displaylogo: false, responsive: true, modeBarButtonsToRemove: ["lasso2d", "select2d"] };

/* ------------------------------------------------------------------ init */
async function init() {
  const list = await api("/api/datasets");
  const tabs = $("dsTabs");
  list.forEach((d) => {
    const b = document.createElement("button");
    b.textContent = d.title + (d.ready ? "" : " (chưa có kết quả)");
    b.dataset.ds = d.id;
    b.onclick = () => loadDataset(d.id);
    tabs.appendChild(b);
  });
  document.querySelectorAll(".view").forEach((b) => (b.onclick = () => setView(b.dataset.view)));
  document.querySelectorAll("#mapMode button").forEach((b) => (b.onclick = () => {
    S.mapMode = b.dataset.m;
    document.querySelectorAll("#mapMode button").forEach((x) => x.classList.toggle("on", x === b));
    drawMap();
  }));
  $("kwSel").onchange = (e) => { S.kw = +e.target.value; refreshAll(); };
  $("locSel").onchange = (e) => { S.loc = +e.target.value; refreshAll(); };
  $("hSel").onchange = (e) => { S.h = +e.target.value; refreshAll(); };
  $("stepRange").oninput = (e) => { S.step = +e.target.value; updateStepLabel(); debounceDetail(); };
  $("playBtn").onclick = togglePlay;
  $("refreshBtn").onclick = startRefresh;
  const first = list.find((d) => d.ready) || list[0];
  if (first) loadDataset(first.id);
}

async function loadDataset(ds) {
  stopPlay();
  S.ds = ds;
  document.querySelectorAll("#dsTabs button").forEach((b) => b.classList.toggle("on", b.dataset.ds === ds));
  try {
    S.meta = await api(`/api/${ds}/meta`);
  } catch (e) {
    $("dsTitle").textContent = "Chưa có dữ liệu";
    $("dsSource").textContent = e.message;
    return;
  }
  const m = S.meta;
  $("dsTitle").textContent = `${m.title} · ${m.first_date} → ${m.last_date}`;
  $("dsSource").textContent = `Nguồn: ${m.source}`;
  const badge = $("liveBadge");
  badge.className = "badge " + (m.live ? "live" : "replay");
  badge.textContent = m.live ? "Dữ liệu thật, cập nhật được" : "Phát lại dữ liệu lịch sử (mô phỏng)";
  $("refreshBtn").textContent = m.live ? "Cập nhật dữ liệu mới" : "Chạy lại stream";
  $("kwSel").innerHTML = m.keywords.map((k, i) => `<option value="${i}">${k.label}</option>`).join("");
  $("locSel").innerHTML = m.locations.map((l, i) => `<option value="${i}">${l.name}</option>`).join("");
  const hs = m.freq === "D" ? [1, 3, 7, 14].filter((x) => x <= m.lf) : [1, 4, 8, 13].filter((x) => x <= m.lf);
  $("hSel").innerHTML = hs.map((h) => `<option value="${h}">${h} ${unitWord()}</option>`).join("");
  S.kw = 0;
  S.loc = Math.max(0, m.locations.findIndex((l) => /Hà Nội|Cả nước/.test(l.name)));
  S.h = hs[Math.min(2, hs.length - 1)];
  $("kwSel").value = S.kw; $("locSel").value = S.loc; $("hSel").value = S.h;
  $("stepRange").max = Math.max(0, m.steps.length - 1);
  S.step = m.steps.length - 1;
  $("stepRange").value = S.step;
  $("lcTxt").textContent = `${m.lc} ${unitWord()}`;
  $("pTxt").textContent = `${m.period} ${unitWord()}`;
  document.querySelectorAll(".lfTxt").forEach((e) => (e.textContent = `${m.lf} ${unitWord()}`));
  updateStepLabel();
  if (m.job && m.job.running) pollJob();
  await refreshAll();
}

function updateStepLabel() {
  const s = S.meta.steps[S.step];
  if (!s) { $("stepLabel").textContent = "—"; return; }
  $("stepLabel").textContent = `bước ${S.step + 1}/${S.meta.steps.length} · dữ liệu đến ${s.date}`;
}

let detailTimer = null;
function debounceDetail() { clearTimeout(detailTimer); detailTimer = setTimeout(loadDetail, 120); }

async function refreshAll() {
  document.querySelectorAll(".hTxt").forEach((e) => (e.textContent = `${S.h} ${unitWord()}`));
  S.series = await api(`/api/${S.ds}/series?kw=${S.kw}&loc=${S.loc}&h=${S.h}`);
  await loadDetail();
  drawRolling(); drawRegimes(); drawMae();
}

async function loadDetail() {
  if (!S.meta.steps.length) return;
  S.detail = await api(`/api/${S.ds}/step/${S.step}?kw=${S.kw}&loc=${S.loc}&h=${S.h}`);
  drawAllDetail();
}

function drawAllDetail() {
  drawMap(); drawSentences(); drawMiniForecast();
  if (S.view === "how") { drawForecast(); drawDecomp(); drawLatent(); drawMdl(); drawW(); }
  if (S.view === "trend") { drawDiffMap(); drawCells(); }
  markRollingStep();
}

function setView(v) {
  S.view = v;
  document.querySelectorAll(".view").forEach((b) => b.classList.toggle("active", b.dataset.view === v));
  document.querySelectorAll(".view-pane").forEach((p) => p.classList.toggle("hidden", p.id !== `view-${v}`));
  if (S.detail) drawAllDetail();
  if (v === "trend") { drawRegimes(); drawMae(); }
  window.dispatchEvent(new Event("resize"));
}

/* ------------------------------------------------------------- playback */
function togglePlay() { S.playing ? stopPlay() : startPlay(); }
function startPlay() {
  if (S.step >= S.meta.steps.length - 1) S.step = 0;
  $("playBtn").textContent = "❚❚";
  S.playing = setInterval(async () => {
    if (S.step >= S.meta.steps.length - 1) { stopPlay(); return; }
    S.step += 1; $("stepRange").value = S.step; updateStepLabel();
    await loadDetail();
  }, 900);
}
function stopPlay() { if (S.playing) clearInterval(S.playing); S.playing = null; $("playBtn").textContent = "▶"; }

/* --------------------------------------------------------------- refresh */
async function startRefresh() {
  $("refreshBtn").disabled = true;
  await api(`/api/${S.ds}/refresh`, { method: "POST" });
  pollJob();
}
function pollJob() {
  $("jobLog").classList.remove("hidden");
  $("refreshBtn").disabled = true;
  clearInterval(S.jobTimer);
  const ds = S.ds;
  S.jobTimer = setInterval(async () => {
    const j = await api(`/api/${ds}/status`);
    $("jobLog").textContent = (j.log || []).slice(-12).join("\n") + (j.error ? `\nLỗi: ${j.error}` : "");
    $("jobLog").scrollTop = 1e9;
    if (!j.running) {
      clearInterval(S.jobTimer);
      $("refreshBtn").disabled = false;
      if (!j.error) setTimeout(() => { $("jobLog").classList.add("hidden"); }, 6000);
      if (ds === S.ds) loadDataset(ds);
    }
  }, 1500);
}

/* ------------------------------------------------------------------ map */
function geoLayout() {
  return {
    scope: "asia", resolution: 50, projection: { type: "mercator" },
    lonaxis: { range: [101.6, 110.2] }, lataxis: { range: [8.2, 23.6] },
    showland: true, landcolor: css("--bg"), showocean: true, oceancolor: css("--card"),
    showcountries: true, countrycolor: css("--muted"), coastlinecolor: css("--muted"),
    showlakes: false, bgcolor: "rgba(0,0,0,0)",
  };
}

function drawMap() {
  const d = S.detail; if (!d) return;
  const m = S.meta, kwl = m.keywords[S.kw].label;
  const pts = d.map;
  let color, title, cs = "YlOrRd", showscale = true, cmin, cmax;
  if (S.mapMode === "group") {
    const g = GC();
    color = pts.map((p) => g[p.group % g.length]); showscale = false;
    title = `Nhóm vùng do D-Tracker tự gom (theo W_loc)`;
  } else {
    const vals = pts.map((p) => (S.mapMode === "now" ? p.now : p.forecast));
    color = vals;
    const all = pts.flatMap((p) => [p.now, p.forecast]);
    cmin = Math.min(...all); cmax = Math.max(...all);
    title = S.mapMode === "now" ? `${kwl} ngày/tuần cuối cửa sổ (${d.window[1]})`
                                : `${kwl} dự báo cho ${d.horizon_date} (+${d.horizon} ${unitWord()})`;
  }
  $("mapTitle").textContent = title;
  const text = pts.map((p) => `<b>${p.name}</b><br>hiện tại: ${fmt(p.now)} ${m.unit}<br>dự báo +${d.horizon}: ${fmt(p.forecast)}`
    + (p.actual_h != null ? `<br>thực tế +${d.horizon}: ${fmt(p.actual_h)}` : "") + `<br>nhóm vùng ${p.group + 1}`);
  const trace = {
    type: "scattergeo", lat: pts.map((p) => p.lat), lon: pts.map((p) => p.lon), text, hoverinfo: "text",
    mode: "markers", marker: {
      size: pts.map((_, i) => (i === S.loc ? 20 : 13)), color, colorscale: cs, cmin, cmax, showscale,
      colorbar: { title: { text: m.unit, side: "right" }, thickness: 12, len: 0.7 },
      line: { color: pts.map((_, i) => (i === S.loc ? css("--ink") : "rgba(0,0,0,0.25)")), width: pts.map((_, i) => (i === S.loc ? 2.5 : 0.5)) },
    },
  };
  const el = $("mapPlot");
  Plotly.react(el, [trace], baseLayout({ geo: geoLayout(), margin: { l: 0, r: 0, t: 0, b: 0 }, hovermode: "closest" }), PCFG);
  el.removeAllListeners && el.removeAllListeners("plotly_click");
  el.on("plotly_click", (ev) => { const i = ev.points[0].pointIndex; S.loc = i; $("locSel").value = i; refreshAll(); });
}

function drawSentences() {
  const d = S.detail;
  $("sentences").innerHTML = d.sentences.map((s) => `<li>${s}</li>`).join("");
  const st = S.meta.steps[S.step];
  const k = [
    ["Regime", `#${d.regime + 1}${d.switched ? " (mới)" : ""}`],
    ["Số nhóm (dk, dl, ds)", `(${d.ranks.join(", ")})`],
    ["Bất thường giữ lại", d.n_outliers],
    ["MAE bước này", st && st.mae != null ? `${fmt(st.mae, 3)} <span class="muted small">vs ${fmt(st.naive_mae, 3)}</span>` : "chưa có dữ liệu thật"],
  ];
  $("kpis").innerHTML = k.map(([l, v]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
}

function seriesTraces(d, withComponents = false) {
  const s = d.series, n = s.n_window;
  const wd = s.dates.slice(0, n), fd = s.dates.slice(n - 1);
  const known = n + d.future_known;
  const tr = [
    { x: s.dates.slice(0, known), y: s.actual.slice(0, known), name: "Thực tế", mode: "lines", line: { color: css("--muted"), width: 1.5 } },
    { x: wd, y: s.fit, name: "D-Tracker khớp", mode: "lines", line: { color: css("--g0"), width: 2 } },
    { x: fd, y: [s.fit[n - 1]].concat(s.forecast), name: "Dự báo", mode: "lines", line: { color: css("--g4"), width: 2.5 } },
  ];
  if (withComponents) tr.push({ x: s.dates, y: s.trend, name: "Xu hướng X_d", mode: "lines", line: { color: css("--g2"), width: 1.5, dash: "dot" } });
  return tr;
}
function cutLine(d) {
  const x = d.series.dates[d.series.n_window - 1];
  return [{ type: "line", x0: x, x1: x, yref: "paper", y0: 0, y1: 1, line: { color: css("--muted"), width: 1, dash: "dash" } }];
}

function drawMiniForecast() {
  const d = S.detail;
  Plotly.react($("miniForecast"), seriesTraces(d), baseLayout({ shapes: cutLine(d), showlegend: false,
    yaxis: { title: S.meta.unit, gridcolor: css("--line") } }), PCFG);
}

/* -------------------------------------------------------- rolling chart */
function regimeShapes(yref = "paper") {
  const g = GC();
  return S.meta.regimes.map((r) => ({ type: "rect", xref: "x", yref, x0: r.start, x1: r.end, y0: 0, y1: 1,
    fillcolor: g[r.id % g.length], opacity: 0.08, line: { width: 0 } }));
}
function drawRolling() {
  const s = S.series, g = GC();
  const tr = [{ x: s.dates, y: s.values, name: "Thực tế", mode: "lines", line: { color: css("--muted"), width: 1.2 } },
    { x: s.rolling.map((r) => r.date), y: s.rolling.map((r) => r.value), name: `Dự báo trước ${S.h} ${unitWord()}`,
      mode: "markers+lines", line: { color: css("--g4"), width: 1 }, marker: { size: 6, color: s.rolling.map((r) => g[r.regime % g.length]) },
      text: s.rolling.map((r) => `dự báo lúc ${r.made_at}`), hovertemplate: "%{y:.1f} (%{text})<extra></extra>" }];
  Plotly.react($("rollingPlot"), tr, baseLayout({ shapes: regimeShapes(), yaxis: { title: S.meta.unit, gridcolor: css("--line") } }), PCFG);
  markRollingStep();
}
function markRollingStep() {
  const st = S.meta.steps[S.step]; if (!st || !S.series) return;
  const shapes = regimeShapes().concat([{ type: "line", x0: st.date, x1: st.date, yref: "paper", y0: 0, y1: 1,
    line: { color: css("--accent"), width: 2 } }]);
  if ($("rollingPlot").data) Plotly.relayout($("rollingPlot"), { shapes });
}

/* --------------------------------------------------------------- view 2 */
function drawForecast() {
  const d = S.detail;
  Plotly.react($("fcPlot"), seriesTraces(d, true), baseLayout({ shapes: cutLine(d),
    yaxis: { title: S.meta.unit, gridcolor: css("--line") } }), PCFG);
}
function drawDecomp() {
  const d = S.detail, s = d.series, n = s.n_window;
  const wd = s.dates.slice(0, n);
  const tr = [
    { x: s.dates.slice(0, n + d.future_known), y: s.actual.slice(0, n + d.future_known), name: "Thực tế", line: { color: css("--muted") }, xaxis: "x", yaxis: "y" },
    { x: s.dates, y: s.trend, name: "X_d xu hướng (+ngoại suy)", line: { color: css("--g2"), width: 2 }, xaxis: "x", yaxis: "y" },
    { x: s.dates, y: s.seasonal, name: "X_s mùa vụ", line: { color: css("--g1") }, xaxis: "x", yaxis: "y2" },
    { x: wd, y: s.outlier, name: "X_o bất thường", type: "bar", marker: { color: css("--g4") }, xaxis: "x", yaxis: "y3" },
  ];
  const lay = baseLayout({
    yaxis: { title: "mức", gridcolor: css("--line"), domain: [0.45, 1] },
    yaxis2: { title: "mùa vụ", gridcolor: css("--line"), domain: [0.22, 0.42] },
    yaxis3: { title: "bất thường", gridcolor: css("--line"), domain: [0, 0.19] },
    shapes: cutLine(d), legend: { orientation: "h", y: -0.12 } });
  Plotly.react($("decompPlot"), tr, lay, PCFG);
}
function drawLatent() {
  const d = S.detail, g = GC();
  const tr = d.latent.values.map((v, i) => ({ x: d.latent.dates, y: v, name: d.latent.labels[i], mode: "lines",
    line: { color: g[i % g.length], width: 2, dash: Math.floor(i / S.detail.ranks[1]) % 2 ? "dot" : "solid" } }));
  Plotly.react($("latentPlot"), tr, baseLayout({ shapes: cutLine(d), yaxis: { title: "w_ij", gridcolor: css("--line") } }), PCFG);
}
function drawMdl() {
  const d = S.detail;
  const keep = d.cost_keep, sw = d.cost_switch;
  const lo = Math.min(keep, sw), hi = Math.max(keep, sw), span = Math.max(1, hi - lo);
  const w = (c) => 30 + 70 * (c - lo) / span;
  $("mdlBox").innerHTML = `
    <div class="row"><span>Giữ regime hiện tại</span><div class="barbg"><div class="barfg" style="width:${w(keep)}%"></div></div><span class="mono">${fmt(keep, 0)} bit</span></div>
    <div class="row"><span>Chuyển sang mô hình mới</span><div class="barbg"><div class="barfg" style="width:${w(sw)}%;background:var(--g1)"></div></div><span class="mono">${fmt(sw, 0)} bit</span></div>
    <div class="verdict">${d.switched ? "→ Chuyển regime: mô hình mới mô tả dữ liệu rẻ hơn." : "→ Giữ regime: mô hình cũ vẫn đủ tốt."}</div>
    <div class="muted small">Chi phí = bit lưu tham số (32 bit/số khác 0) + bit mã hóa phần dư (Gauss). Ít bit hơn thì tốt hơn (Eq. 10).</div>`;
  const rl = S.meta.rank_log.map(([dt, r]) => `${dt}: (${r.join(", ")})`).join(" · ");
  $("rankBox").innerHTML = `<h3>Lịch sử số nhóm (dk, dl, ds)</h3>${rl}`;
}
function heat(el, z, ynames, xnames, title) {
  Plotly.react(el, [{ type: "heatmap", z, x: xnames, y: ynames, colorscale: "Teal", zmin: 0, zmax: 1,
    hovertemplate: "%{y} · %{x}: %{z:.2f}<extra></extra>", colorbar: { thickness: 10 } }],
    baseLayout({ margin: { l: 70, r: 10, t: 6, b: 90 }, xaxis: { tickangle: -50, automargin: true }, hovermode: "closest" }), PCFG);
}
function drawW() {
  const d = S.detail, m = S.meta;
  heat($("wkeyPlot"), d.Wkey, d.key_groups.map((g) => `K${g.id + 1}`), m.keywords.map((k) => k.label));
  heat($("wlocPlot"), d.Wloc, d.loc_groups.map((g) => `L${g.id + 1}`), m.locations.map((l) => l.name));
}

/* --------------------------------------------------------------- view 3 */
function drawDiffMap() {
  const d = S.detail, g = GC(), m = S.meta;
  const pts = d.map;
  const traces = [{
    type: "scattergeo", lat: pts.map((p) => p.lat), lon: pts.map((p) => p.lon), mode: "markers", hoverinfo: "text",
    text: pts.map((p) => `${p.name} · nhóm ${p.group + 1}`), marker: { size: 12, color: pts.map((p) => g[p.group % g.length]), line: { width: 0.5, color: "#0006" } },
    showlegend: false,
  }];
  const maxF = Math.max(1e-9, ...d.arrows.map((a) => a.flux));
  d.arrows.forEach((a) => {
    const s = d.centroids[a.src], t = d.centroids[a.dst];
    if (!s || !t) return;
    const kg = d.key_groups[a.key_group].label;
    traces.push({ type: "scattergeo", lat: [s[0], t[0]], lon: [s[1], t[1]], mode: "lines+markers",
      line: { width: 2 + 6 * a.flux / maxF, color: g[a.dst % g.length] },
      marker: { size: [0, 14], symbol: "triangle-up", angleref: "previous", color: g[a.dst % g.length] },
      hoverinfo: "text", text: `${kg}: nhóm ${a.src + 1} → nhóm ${a.dst + 1}`, name: `${kg}: L${a.src + 1}→L${a.dst + 1}` });
  });
  d.centroids.forEach((c, j) => { if (c) traces.push({ type: "scattergeo", lat: [c[0]], lon: [c[1]], mode: "text",
    text: [`L${j + 1}`], textfont: { size: 14, color: css("--ink") }, showlegend: false, hoverinfo: "skip" }); });
  Plotly.react($("diffMap"), traces, baseLayout({ geo: geoLayout(), margin: { l: 0, r: 0, t: 0, b: 0 }, hovermode: "closest",
    legend: { orientation: "h", y: 0 } }), PCFG);
  $("arrowList").innerHTML = d.arrows.length
    ? d.arrows.slice(0, 6).map((a) => `<li><b>${d.key_groups[a.key_group].label}</b>: nhóm ${a.src + 1} (${d.loc_groups[a.src].label}) → nhóm ${a.dst + 1} (${d.loc_groups[a.dst].label})
       <span class="muted small">· ${fmt(100 * a.rel, 1)}%/${unitWord()} so với mức nhóm đích</span></li>`).join("")
    : `<li class="muted">Không có dòng lan truyền đáng kể ở bước này (mức các nhóm gần nhau hoặc d ≈ 0).</li>`;
  void m;
}
function drawCells() {
  const d = S.detail, g = GC();
  const rows = d.cells.slice().sort((a, b) => Math.abs(b.pct) - Math.abs(a.pct)).map((c) => `
    <tr><td>${d.key_groups[c.key_group].label}</td>
    <td><span class="dot" style="background:${g[c.loc_group % g.length]}"></span>L${c.loc_group + 1}: ${d.loc_groups[c.loc_group].label}</td>
    <td class="mono">${fmt(c.growth, 3)}</td>
    <td class="${c.pct > 0 ? "up" : "down"}">${c.pct > 0 ? "▲" : "▼"} ${fmt(Math.abs(c.pct), 0)}%</td></tr>`).join("");
  $("cellsTable").innerHTML = `<table><thead><tr><th>Nhóm đại lượng</th><th>Nhóm vùng</th><th>a (tăng trưởng)</th><th>Xu hướng ${S.meta.lf} ${unitWord()} tới</th></tr></thead><tbody>${rows}</tbody></table>
  <p class="muted small">a &gt; 0: tự tăng, a &lt; 0: tự giảm. Cột cuối là thay đổi của lớp xu hướng X_d (đã gồm cả khuếch tán), không gồm mùa vụ.</p>`;
}
function drawRegimes() {
  if (!S.meta) return;
  const g = GC();
  const tr = S.meta.regimes.map((r) => ({ type: "bar", orientation: "h", y: ["regime"], base: [r.start],
    x: [new Date(r.end) - new Date(r.start) + 864e5], marker: { color: g[r.id % g.length] }, name: `#${r.id + 1}`,
    hovertemplate: `Regime #${r.id + 1}: ${r.start} → ${r.end}<br>(dk, dl, ds) = (${r.ranks.join(", ")})<extra></extra>` }));
  Plotly.react($("regimePlot"), tr, baseLayout({ barmode: "overlay", xaxis: { type: "date", gridcolor: css("--line") },
    yaxis: { visible: false }, showlegend: false, hovermode: "closest", margin: { l: 10, r: 10, t: 10, b: 30 } }), PCFG);
  $("regimeList").innerHTML = S.meta.regimes.map((r) => `<span class="dot" style="background:${g[r.id % g.length]}"></span>#${r.id + 1}: ${r.start} → ${r.end} · (${r.ranks.join(", ")})`).join("<br>");
}
function drawMae() {
  if (!S.meta) return;
  const st = S.meta.steps.filter((s) => s.mae != null);
  Plotly.react($("maePlot"), [
    { x: st.map((s) => s.date), y: st.map((s) => s.mae), name: "D-Tracker", mode: "lines+markers", line: { color: css("--g0") }, marker: { size: 4 } },
    { x: st.map((s) => s.date), y: st.map((s) => s.naive_mae), name: "Giữ nguyên giá trị cuối", mode: "lines", line: { color: css("--muted"), dash: "dot" } },
  ], baseLayout({ shapes: regimeShapes(), yaxis: { title: "MAE", gridcolor: css("--line") } }), PCFG);
  const ok = st.filter((s) => s.known === S.meta.lf);
  const mean = (a) => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);
  if (ok.length) {
    $("maePlot").setAttribute("title", `Trung bình: D-Tracker ${fmt(mean(ok.map((s) => s.mae)), 3)} · giữ nguyên ${fmt(mean(ok.map((s) => s.naive_mae)), 3)}`);
  }
}

window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (S.detail) { drawAllDetail(); drawRolling(); drawRegimes(); drawMae(); } });
init().catch((e) => { $("dsTitle").textContent = "Lỗi khởi động"; $("dsSource").textContent = e.message; });
