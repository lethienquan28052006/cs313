/* D-Tracker demo front-end. Plain JS + Plotly, no build step. */
"use strict";

Plotly.setPlotConfig({ topojsonURL: "/static/vendor/topojson/" });

const S = { ds: null, meta: null, kw: 0, loc: 0, h: 7, step: 0, detail: null, series: null,
            view: "overview", mapMode: "now", playing: null, jobTimer: null };
const $ = (id) => document.getElementById(id);
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const GC = () => [0, 1, 2, 3, 4, 5].map((i) => css(`--g${i}`));
const unitWord = () => ({ H: "giờ", D: "ngày" }[S.meta.freq] || "tuần");
const STEP_MS = () => ({ H: 36e5, D: 864e5 }[S.meta.freq] || 6048e5);
const fmt = (x, d = 1) => (x == null || Number.isNaN(x) ? "–" : Number(x).toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d }));
const fmtDate = (s) => {
  if (!s) return "–";
  const [day, time] = s.split("T"); const [y, m, d] = day.split("-");
  return time ? `${time.slice(0, 2)}h ${d}/${m}` : `${d}/${m}/${y}`;
};
const VALUE_SCALE = [[0, "#ecfdf5"], [0.25, "#fde68a"], [0.5, "#fb923c"], [0.75, "#ef4444"], [1, "#7f1d1d"]];

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

function layout(extra = {}) {
  const grid = "#eef1f5";
  const base = {
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: "#475569", size: 11.5, family: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif" },
    margin: { l: 44, r: 8, t: 6, b: 30 },
    xaxis: { gridcolor: grid, showgrid: false, zeroline: false, linecolor: "#e2e8f0", ticks: "", automargin: true,
             tickformat: ({ W: "%m/%Y", H: "%d/%m\n%Hh" }[S.meta && S.meta.freq] || "%d/%m\n%Y"),
             hoverformat: S.meta && S.meta.freq === "H" ? "%Hh %d/%m/%Y" : "%d/%m/%Y" },
    yaxis: { gridcolor: grid, zeroline: false, ticks: "", automargin: true },
    legend: { orientation: "h", y: -0.16, x: 0, font: { size: 11.5 } },
    hovermode: "x unified",
    hoverlabel: { bgcolor: "#ffffff", bordercolor: "#e2e8f0", font: { color: "#0f172a", size: 12 } },
  };
  for (const [k, v] of Object.entries(extra)) {
    base[k] = (v && typeof v === "object" && !Array.isArray(v) && base[k] && typeof base[k] === "object") ? { ...base[k], ...v } : v;
  }
  return base;
}
const PCFG = { displayModeBar: false, responsive: true };
const plot = (id, data, lay) => Plotly.react($(id), data, lay, PCFG);

/* ================================================================ init */
async function init() {
  const list = await api("/api/datasets");
  $("dsSwitch").innerHTML = list.map((d) =>
    `<button data-ds="${d.id}" title="${d.subtitle}">${d.short}${d.ready ? "" : " (chưa có)"}</button>`).join("");
  $("dsSwitch").querySelectorAll("button").forEach((b) => (b.onclick = () => loadDataset(b.dataset.ds)));
  document.querySelectorAll(".tab").forEach((b) => (b.onclick = () => setView(b.dataset.view)));
  document.querySelectorAll("#mapMode button").forEach((b) => (b.onclick = () => {
    S.mapMode = b.dataset.m;
    document.querySelectorAll("#mapMode button").forEach((x) => x.classList.toggle("on", x === b));
    drawMap();
  }));
  $("locSel").onchange = (e) => { S.loc = +e.target.value; refreshAll(); };
  $("stepRange").oninput = (e) => { S.step = +e.target.value; updateStepLabel(); debounceDetail(); };
  $("playBtn").onclick = togglePlay;
  $("refreshBtn").onclick = startRefresh;
  const first = list.find((d) => d.ready && d.id === "aq_hourly") || list.find((d) => d.ready) || list[0];
  if (first) loadDataset(first.id);
}

async function loadDataset(ds) {
  stopPlay();
  S.ds = ds;
  $("dsSwitch").querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.ds === ds));
  try {
    S.meta = await api(`/api/${ds}/meta`);
  } catch (e) {
    $("mapTitle").textContent = "Chưa có dữ liệu";
    $("mapSub").textContent = e.message;
    return;
  }
  const m = S.meta;
  const badge = $("liveBadge");
  badge.className = "pill " + (m.live ? "live" : "replay");
  badge.textContent = m.live ? `Dữ liệu đến ${fmtDate(m.last_date)}` : "Phát lại dữ liệu lịch sử";
  $("refreshBtn").textContent = m.live ? "Cập nhật dữ liệu" : "Chạy lại stream";
  $("dsSource").textContent = `Nguồn: ${m.source}`;

  $("kwChips").innerHTML = m.keywords.map((k, i) => `<button class="chip" data-i="${i}">${k.label}</button>`).join("");
  $("kwChips").querySelectorAll(".chip").forEach((c) => (c.onclick = () => { S.kw = +c.dataset.i; syncChips(); refreshAll(); }));
  $("locSel").innerHTML = m.locations.map((l, i) => `<option value="${i}">${l.name}</option>`).join("");
  const hs = { H: [1, 6, 24, 48], D: m.lf > 14 ? [1, 7, 14, 21] : [1, 3, 7, 14] }[m.freq] || [1, 4, 8, 13];
  const H = hs.filter((x) => x <= m.lf);
  $("hSeg").innerHTML = H.map((h) => `<button data-h="${h}">${h} ${unitWord()}</button>`).join("");
  $("hSeg").querySelectorAll("button").forEach((b) => (b.onclick = () => { S.h = +b.dataset.h; syncH(); refreshAll(); }));

  S.kw = 0;
  S.loc = Math.max(0, m.locations.findIndex((l) => /Hà Nội|Cả nước|Việt Nam/.test(l.name)));
  S.h = H[Math.min(2, H.length - 1)];
  syncChips(); syncH();
  $("locSel").value = S.loc;
  $("stepRange").max = Math.max(0, m.steps.length - 1);
  S.step = m.steps.length - 1;
  if (m.start_at) { const i = m.steps.findIndex((s) => s.date >= m.start_at); if (i >= 0) S.step = i; }
  $("stepRange").value = S.step;
  $("lcTxt").textContent = `${m.lc} ${unitWord()}`;
  updateStepLabel();
  if (m.job && m.job.running) pollJob();
  await refreshAll();
}
function syncChips() { $("kwChips").querySelectorAll(".chip").forEach((c) => c.classList.toggle("on", +c.dataset.i === S.kw)); }
function syncH() { $("hSeg").querySelectorAll("button").forEach((b) => b.classList.toggle("on", +b.dataset.h === S.h)); }

function updateStepLabel() {
  const s = S.meta.steps[S.step];
  $("stepLabel").innerHTML = s
    ? `Bước <b>${S.step + 1}</b>/${S.meta.steps.length} · dữ liệu đến <b>${fmtDate(s.date)}</b>`
    : "—";
}

let detailTimer = null;
function debounceDetail() { clearTimeout(detailTimer); detailTimer = setTimeout(loadDetail, 120); }

async function refreshAll() {
  document.querySelectorAll(".hTxt").forEach((e) => (e.textContent = `${S.h} ${unitWord()}`));
  S.series = await api(`/api/${S.ds}/series?kw=${S.kw}&loc=${S.loc}&h=${S.h}`);
  await loadDetail();
  drawRolling();
  if (S.view === "trend") { drawRegimes(); drawMae(); }
}

async function loadDetail() {
  if (!S.meta.steps.length) return;
  S.detail = await api(`/api/${S.ds}/step/${S.step}?kw=${S.kw}&loc=${S.loc}&h=${S.h}`);
  drawAllDetail();
}

function drawAllDetail() {
  if (S.view === "overview") { drawMap(); drawLocCard(); drawSentences(); markRollingStep(); }
  if (S.view === "how") { drawForecast(); drawDecomp(); drawLatent(); drawMdl(); drawW(); }
  if (S.view === "trend") { drawDiffMap(); drawCells(); markTrendStep(); }
}

function setView(v) {
  S.view = v;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.view === v));
  document.querySelectorAll(".pane").forEach((p) => p.classList.toggle("hidden", p.id !== `view-${v}`));
  if (!S.detail) return;
  drawAllDetail();
  if (v === "overview") drawRolling();
  if (v === "trend") { drawRegimes(); drawMae(); }
}

/* ============================================================ playback */
const PLAY = "M7 5v14l12-7z", PAUSE = "M6 5h4v14H6zM14 5h4v14h-4z";
function togglePlay() { S.playing ? stopPlay() : startPlay(); }
function startPlay() {
  if (S.step >= S.meta.steps.length - 1) S.step = 0;
  $("playIcon").setAttribute("d", PAUSE);
  const tick = async () => {
    if (!S.playing) return;
    if (S.step >= S.meta.steps.length - 1) { stopPlay(); return; }
    S.step += 1; $("stepRange").value = S.step; updateStepLabel();
    await loadDetail();
    S.playing = setTimeout(tick, 650);
  };
  S.playing = setTimeout(tick, 0);
}
function stopPlay() { if (S.playing) clearTimeout(S.playing); S.playing = null; $("playIcon").setAttribute("d", PLAY); }

/* ============================================================= refresh */
async function startRefresh() {
  $("refreshBtn").disabled = true;
  await api(`/api/${S.ds}/refresh`, { method: "POST" });
  pollJob();
}
function pollJob() {
  $("jobLog").classList.remove("hidden");
  $("refreshBtn").disabled = true;
  $("refreshBtn").textContent = "Đang cập nhật…";
  clearInterval(S.jobTimer);
  const ds = S.ds;
  S.jobTimer = setInterval(async () => {
    const j = await api(`/api/${ds}/status`);
    $("jobLog").textContent = (j.log || []).slice(-12).join("\n") + (j.error ? `\nLỗi: ${j.error}` : "");
    $("jobLog").scrollTop = 1e9;
    if (!j.running) {
      clearInterval(S.jobTimer);
      $("refreshBtn").disabled = false;
      if (!j.error) setTimeout(() => $("jobLog").classList.add("hidden"), 5000);
      if (ds === S.ds) loadDataset(ds);
    }
  }, 1500);
}

/* ================================================================= map */
function geo() {
  if (S.meta && S.meta.map_view === "world") {
    return { scope: "world", resolution: 50, projection: { type: "natural earth" },
      showland: true, landcolor: "#f1f5f9", showocean: true, oceancolor: "#ffffff",
      showcountries: true, countrycolor: "#cbd5e1", countrywidth: 0.6, coastlinecolor: "#cbd5e1",
      showframe: false, lataxis: { range: [-50, 75] }, bgcolor: "rgba(0,0,0,0)" };
  }
  return {
    scope: "world", resolution: 50, projection: { type: "mercator" },
    lonaxis: { range: [95.5, 116.5] }, lataxis: { range: [7.6, 23.8] },
    showland: true, landcolor: "#f1f5f9", showocean: true, oceancolor: "#ffffff",
    showcountries: true, countrycolor: "#cbd5e1", countrywidth: 0.8, coastlinecolor: "#cbd5e1", coastlinewidth: 0.8,
    showlakes: false, showframe: false, bgcolor: "rgba(0,0,0,0)",
  };
}

function drawMap() {
  const d = S.detail; if (!d) return;
  const m = S.meta, kwl = m.keywords[S.kw].label, pts = d.map;
  const sel = (i) => i === S.loc;
  let color, showscale = true, cmin, cmax, colorscale = VALUE_SCALE;
  if (S.mapMode === "group") {
    const g = GC(); color = pts.map((p) => g[p.group % g.length]); showscale = false;
    $("mapTitle").textContent = "Nhóm vùng do D-Tracker tự gom";
    $("mapSub").textContent = `Các tỉnh cùng màu có diễn biến giống nhau trong cửa sổ hiện tại (W_loc).`;
  } else {
    color = pts.map((p) => (S.mapMode === "now" ? p.now : p.forecast));
    const all = pts.flatMap((p) => [p.now, p.forecast]);
    cmin = Math.min(...all); cmax = Math.max(...all);
    $("mapTitle").textContent = S.mapMode === "now" ? `${kwl} · ${fmtDate(d.window[1])}` : `${kwl} dự báo · ${fmtDate(d.horizon_date)}`;
    $("mapSub").textContent = S.mapMode === "now" ? (m.freq === "H" ? `Giá trị giờ cuối cùng của cửa sổ (${m.unit}).` : `Giá trị cuối cửa sổ (${m.unit}).`)
      : `Dự báo trước ${d.horizon} ${unitWord()} (${m.unit}).`;
  }
  const text = pts.map((p) => `<b>${p.name}</b><br>Hiện tại: ${fmt(p.now)} ${m.unit}<br>Dự báo +${d.horizon}: ${fmt(p.forecast)}`
    + (p.actual_h != null ? `<br>Thực tế +${d.horizon}: ${fmt(p.actual_h)}` : "") + `<br>Nhóm vùng ${p.group + 1}`);
  const trace = {
    type: "scattergeo", lat: pts.map((p) => p.lat), lon: pts.map((p) => p.lon), text, hoverinfo: "text", mode: "markers",
    marker: {
      size: pts.map((_, i) => (sel(i) ? 19 : 12)), color, colorscale, cmin, cmax, showscale, opacity: 0.95,
      colorbar: { thickness: 8, len: 0.55, x: 0.98, outlinewidth: 0, tickfont: { size: 10.5 }, title: { text: m.unit, side: "right", font: { size: 11 } } },
      line: { color: pts.map((_, i) => (sel(i) ? "#0f172a" : "#ffffff")), width: pts.map((_, i) => (sel(i) ? 2.2 : 1.2)) },
    },
  };
  const el = $("mapPlot");
  Plotly.react(el, [trace], layout({ geo: geo(), margin: { l: 0, r: 0, t: 0, b: 0 }, hovermode: "closest", dragmode: false }), PCFG);
  if (!el._bound) {
    el.on("plotly_click", (ev) => { if (ev.points[0].curveNumber !== 0) return; S.loc = ev.points[0].pointIndex; $("locSel").value = S.loc; refreshAll(); });
    el._bound = true;
  }
}

function pm25Category(v) {
  const c = [[9, "Tốt", "#d1fae5", "#065f46"], [35.4, "Trung bình", "#fef9c3", "#854d0e"], [55.4, "Kém (nhóm nhạy cảm)", "#ffedd5", "#9a3412"],
             [125.4, "Có hại", "#fee2e2", "#991b1b"], [225.4, "Rất có hại", "#f3e8ff", "#6b21a8"], [1e9, "Nguy hại", "#4c0519", "#ffe4e6"]];
  return c.find((x) => v <= x[0]);
}

function drawLocCard() {
  const d = S.detail, m = S.meta, p = d.map[S.loc], loc = m.locations[S.loc];
  $("locName").textContent = loc.name;
  $("locRegion").textContent = `${loc.region} · ${m.keywords[S.kw].label}`;
  const unit = `<small>${m.unit}</small>`;
  $("stNow").innerHTML = `${fmt(p.now)}${unit}`;
  $("stNowD").textContent = fmtDate(d.window[1]);
  $("stFcK").textContent = `Dự báo +${d.horizon} ${unitWord()}`;
  $("stFc").innerHTML = `${fmt(p.forecast)}${unit}`;
  $("stFcD").textContent = p.actual_h != null ? `thực tế ${fmt(p.actual_h)}` : fmtDate(d.horizon_date);
  const base = Math.abs(p.now);
  const chg = (p.forecast - p.now) / Math.max(base, 1e-9) * 100;
  $("stChg").innerHTML = base < 1e-6 || Math.abs(chg) > 999
    ? `<span class="${p.forecast > p.now ? "up" : "down"}">${p.forecast > p.now ? "▲" : "▼"}</span> <small>từ mức gần 0</small>`
    : `<span class="${chg > 0 ? "up" : "down"}">${chg > 0 ? "▲" : "▼"} ${fmt(Math.abs(chg), 0)}%</span>`;
  const badge = $("aqiBadge");
  if (m.keywords[S.kw].id === "pm2_5") {
    const c = pm25Category(p.now);
    badge.textContent = `PM2.5${m.freq === "H" ? " (giờ)" : ""}: ${c[1]}`; badge.style.background = c[2]; badge.style.color = c[3];
    badge.title = "Phân loại theo ngưỡng PM2.5 trung bình 24 giờ của US EPA (2024)";
    badge.classList.remove("hidden");
  } else badge.classList.add("hidden");
  drawMiniForecast();
}

function sentenceIcon(s) {
  if (/lan từ/.test(s)) return ["flow", "→"];
  if (/ tăng /.test(s)) return ["up", "▲"];
  if (/ giảm /.test(s)) return ["down", "▼"];
  return ["flat", "–"];
}
function drawSentences() {
  const d = S.detail;
  $("insightSub").textContent = `Regime #${d.regime + 1}${d.switched ? " (vừa đổi)" : ""} · ${d.ranks[0]} nhóm đại lượng, ${d.ranks[1]} nhóm vùng · ${d.n_outliers} điểm bất thường`;
  $("sentences").innerHTML = d.sentences.map((s) => { const [c, i] = sentenceIcon(s); return `<li><span class="ic ${c}">${i}</span><span>${s}</span></li>`; }).join("");
}

/* ============================================================ series */
function seriesTraces(d, { trend = false, legend = true } = {}) {
  const s = d.series, n = s.n_window, known = n + d.future_known;
  const tr = [
    { x: s.dates.slice(0, known), y: s.actual.slice(0, known), name: "Thực tế", mode: "lines", line: { color: "#94a3b8", width: 1.4 } },
    { x: s.dates.slice(0, n), y: s.fit, name: "D-Tracker khớp", mode: "lines", line: { color: css("--g0"), width: 2 } },
    { x: s.dates.slice(n - 1), y: [s.fit[n - 1]].concat(s.forecast), name: "Dự báo", mode: "lines", line: { color: css("--accent"), width: 2.6 } },
  ];
  if (trend) tr.push({ x: s.dates, y: s.trend, name: "Xu hướng X_d", mode: "lines", line: { color: css("--g1"), width: 1.6, dash: "dot" } });
  tr.forEach((t) => (t.showlegend = legend));
  return tr;
}
function cutShapes(d) {
  const x = d.series.dates[d.series.n_window - 1];
  const x1 = d.series.dates[d.series.dates.length - 1];
  return [{ type: "rect", x0: x, x1, yref: "paper", y0: 0, y1: 1, fillcolor: "#0d9488", opacity: 0.05, line: { width: 0 } },
          { type: "line", x0: x, x1: x, yref: "paper", y0: 0, y1: 1, line: { color: "#94a3b8", width: 1, dash: "dot" } }];
}
function drawMiniForecast() {
  const d = S.detail;
  plot("miniForecast", seriesTraces(d, { legend: false }), layout({ shapes: cutShapes(d), margin: { l: 36, r: 4, t: 4, b: 22 } }));
}

function regimeShapes() {
  const g = GC();
  return S.meta.regimes.map((r) => ({ type: "rect", xref: "x", yref: "paper", x0: r.start, x1: r.end, y0: 0, y1: 1,
    fillcolor: g[r.id % g.length], opacity: 0.06, line: { width: 0 }, layer: "below" }));
}
function stepLine() {
  const st = S.meta.steps[S.step];
  return st ? [{ type: "line", x0: st.date, x1: st.date, yref: "paper", y0: 0, y1: 1, line: { color: "#0f172a", width: 1.2 } }] : [];
}
function drawRolling() {
  if (S.view !== "overview" || !S.series) return;
  const s = S.series, g = GC();
  plot("rollingPlot", [
    { x: s.dates, y: s.values, name: "Thực tế", mode: "lines", line: { color: "#94a3b8", width: 1.1 } },
    { x: s.rolling.map((r) => r.date), y: s.rolling.map((r) => r.value), name: `Dự báo trước ${S.h} ${unitWord()}`,
      mode: "markers", marker: { size: 6, color: s.rolling.map((r) => g[r.regime % g.length]), line: { color: "#fff", width: 0.8 } },
      text: s.rolling.map((r) => fmtDate(r.made_at)), hovertemplate: "%{y:.1f} · dự báo lúc %{text}<extra></extra>" },
  ], layout({ shapes: regimeShapes().concat(stepLine()), yaxis: { title: { text: S.meta.unit, font: { size: 11 } } } }));
}
function markRollingStep() {
  if ($("rollingPlot").data) Plotly.relayout($("rollingPlot"), { shapes: regimeShapes().concat(stepLine()) });
}

/* ================================================================ how */
function drawForecast() {
  const d = S.detail;
  $("fcSub").textContent = `${S.meta.locations[S.loc].name} · ${S.meta.keywords[S.kw].label} · cửa sổ ${fmtDate(d.window[0])} → ${fmtDate(d.window[1])}`;
  plot("fcPlot", seriesTraces(d, { trend: true }), layout({ shapes: cutShapes(d) }));
}
function drawDecomp() {
  const d = S.detail, s = d.series, n = s.n_window, known = n + d.future_known;
  const notes = [];
  if (d.ranks[2] === 0) notes.push("MDL chọn d<sub>s</sub> = 0 nên không có lớp mùa vụ ở bước này.");
  if (!d.n_outliers) notes.push("Không có điểm bất thường nào đáng để lưu riêng.");
  $("decompSub").innerHTML = "Cộng ba lớp lại sẽ ra đường “D-Tracker khớp”. " + notes.join(" ");
  plot("decompPlot", [
    { x: s.dates.slice(0, known), y: s.actual.slice(0, known), name: "Thực tế", line: { color: "#94a3b8", width: 1.2 }, yaxis: "y" },
    { x: s.dates, y: s.trend, name: "Xu hướng X_d", line: { color: css("--g2"), width: 2.2 }, yaxis: "y" },
    { x: s.dates, y: s.seasonal, name: "Mùa vụ X_s", line: { color: css("--g1"), width: 1.6 }, yaxis: "y2" },
    { x: s.dates.slice(0, n), y: s.outlier, name: "Bất thường X_o", type: "bar", marker: { color: css("--g4") }, yaxis: "y3" },
  ], layout({
    xaxis: { anchor: "y3" },
    yaxis: { domain: [0.46, 1], title: { text: "mức", font: { size: 11 } } },
    yaxis2: { domain: [0.24, 0.4], gridcolor: "#eef1f5", zeroline: true, zerolinecolor: "#e2e8f0", title: { text: "mùa vụ", font: { size: 11 } } },
    yaxis3: { domain: [0, 0.18], gridcolor: "#eef1f5", zeroline: true, zerolinecolor: "#e2e8f0", title: { text: "bất thường", font: { size: 11 } } },
    shapes: cutShapes(d), legend: { y: -0.1 }, bargap: 0.2,
  }));
}
function drawLatent() {
  const d = S.detail, g = GC(), dl = d.ranks[1];
  plot("latentPlot", d.latent.values.map((v, i) => ({ x: d.latent.dates, y: v, name: d.latent.labels[i], mode: "lines",
    line: { color: g[(i % dl) % g.length], width: 2, dash: Math.floor(i / dl) % 2 ? "dot" : "solid" } })),
  layout({ shapes: cutShapes(d) }));
}
function drawMdl() {
  const d = S.detail, keep = d.cost_keep, sw = d.cost_switch;
  const lo = Math.min(keep, sw), hi = Math.max(keep, sw), span = Math.max(1, hi - lo);
  const w = (c) => 35 + 65 * (c - lo) / span;
  const row = (label, c, col) => `<div class="row"><span>${label}</span><div class="track"><div class="fill" style="width:${w(c)}%;background:${col}"></div></div><span class="num">${fmt(c, 0)} bit</span></div>`;
  $("mdlBox").innerHTML = row("Giữ regime hiện tại", keep, css("--accent")) + row("Chuyển sang mô hình mới", sw, css("--g1"))
    + `<div class="verdict ${d.switched ? "switch" : "keep"}">${d.switched ? "Chuyển regime: mô hình mới mô tả dữ liệu với ít bit hơn." : "Giữ regime: mô hình hiện tại vẫn mô tả dữ liệu tốt."}</div>`;
  $("rankBox").innerHTML = `<div class="lbl">Lịch sử số nhóm (d<sub>k</sub>, d<sub>l</sub>, d<sub>s</sub>)</div><div class="tags">`
    + S.meta.rank_log.map(([dt, r]) => `<span class="tag">${fmtDate(dt)} · (${r.join(", ")})</span>`).join("") + "</div>";
}
function heat(id, z, y, x) {
  plot(id, [{ type: "heatmap", z, x, y, zmin: 0, zmax: 1, xgap: 2, ygap: 2,
    colorscale: [[0, "#f8fafc"], [0.5, "#99f6e4"], [1, "#0f766e"]], showscale: false,
    hovertemplate: "%{y} · %{x}: %{z:.2f}<extra></extra>" }],
  layout({ margin: { l: 34, r: 4, t: 4, b: 10 }, xaxis: { tickangle: -45, automargin: true, showline: false }, yaxis: { autorange: "reversed", showgrid: false }, hovermode: "closest" }));
}
function drawW() {
  const d = S.detail, m = S.meta;
  heat("wkeyPlot", d.Wkey, d.key_groups.map((g) => `K${g.id + 1}`), m.keywords.map((k) => k.label));
  heat("wlocPlot", d.Wloc, d.loc_groups.map((g) => `L${g.id + 1}`), m.locations.map((l) => l.name));
}

/* ============================================================== trend */
/* quadratic arc bending to the right of the travel direction, so A→B and B→A do not overlap */
function arcPoints(s, t, bend = 0.22, n = 24) {
  const [y0, x0] = s, [y1, x1] = t;
  const mx = (x0 + x1) / 2, my = (y0 + y1) / 2, dx = x1 - x0, dy = y1 - y0;
  const cx = mx + bend * dy, cy = my - bend * dx;
  const out = [];
  for (let i = 0; i <= n; i++) {
    const u = 0.04 + 0.86 * i / n, a = (1 - u) * (1 - u), b = 2 * u * (1 - u), c = u * u;  // stop short of the hub circles
    out.push([a * y0 + b * cy + c * y1, a * x0 + b * cx + c * x1]);
  }
  return out;
}
function drawDiffMap() {
  const d = S.detail, g = GC(), pts = d.map;
  const traces = [{
    type: "scattergeo", lat: pts.map((p) => p.lat), lon: pts.map((p) => p.lon), mode: "markers", hoverinfo: "text",
    text: pts.map((p) => `${p.name} · nhóm ${p.group + 1}`), showlegend: false,
    marker: { size: 11, color: pts.map((p) => g[p.group % g.length]), opacity: 0.9, line: { width: 1.2, color: "#fff" } },
  }];
  const maxF = Math.max(1e-9, ...d.arrows.map((a) => a.flux));
  d.arrows.forEach((a) => {
    const s = d.centroids[a.src], t = d.centroids[a.dst];
    if (!s || !t) return;
    const kg = d.key_groups[a.key_group].label, col = g[a.src % g.length];
    const arc = arcPoints(s, t);
    traces.push({ type: "scattergeo", lat: arc.map((p) => p[0]), lon: arc.map((p) => p[1]), mode: "lines+markers", showlegend: false,
      line: { width: 1.5 + 4.5 * a.flux / maxF, color: col }, opacity: 0.9,
      marker: { size: arc.map((_, i) => (i === arc.length - 1 ? 14 : 0)), symbol: "triangle-up", angleref: "previous", color: col },
      hoverinfo: "text", text: `${kg}: nhóm ${a.src + 1} → nhóm ${a.dst + 1}` });
  });
  d.centroids.forEach((c, j) => { if (c) traces.push({ type: "scattergeo", lat: [c[0]], lon: [c[1]], mode: "markers+text",
    text: [`L${j + 1}`], textposition: "middle right", textfont: { size: 13, color: "#0f172a" },
    marker: { size: 22, color: "#ffffff", line: { width: 2, color: g[j % g.length] } }, showlegend: false, hoverinfo: "skip" }); });
  plot("diffMap", traces, layout({ geo: geo(), margin: { l: 0, r: 0, t: 0, b: 0 }, hovermode: "closest", dragmode: false }));

  $("arrowList").innerHTML = d.arrows.length
    ? d.arrows.slice(0, 5).map((a) => `<li><span class="ic flow">→</span><span><b>${d.key_groups[a.key_group].label}</b>:
       L${a.src + 1} (${d.loc_groups[a.src].label}) → L${a.dst + 1} (${d.loc_groups[a.dst].label})
       <br><small>${fmt(100 * a.rel, 1)}% mức nhóm đích mỗi ${unitWord()}</small></span></li>`).join("")
    : `<li><span class="ic flat">–</span><span>Không có dòng lan truyền đáng kể ở bước này.</span></li>`;
}
function drawCells() {
  const d = S.detail, g = GC();
  $("cellsSub").textContent = `Thay đổi của lớp xu hướng X_d trong ${S.meta.lf} ${unitWord()} tới (đã gồm khuếch tán, chưa gồm mùa vụ).`;
  const rows = d.cells.slice().sort((a, b) => Math.abs(b.pct) - Math.abs(a.pct)).map((c) => `
    <tr><td>${d.key_groups[c.key_group].label}</td>
    <td><span class="dot" style="background:${g[c.loc_group % g.length]}"></span>L${c.loc_group + 1} · ${d.loc_groups[c.loc_group].label}</td>
    <td class="num">${c.growth >= 0 ? "+" : ""}${fmt(c.growth, 3)}</td>
    <td class="num ${c.pct > 0 ? "up" : "down"}">${c.pct > 0 ? "▲" : "▼"} ${fmt(Math.abs(c.pct), 0)}%</td></tr>`).join("");
  $("cellsTable").innerHTML = `<table><thead><tr><th>Nhóm đại lượng</th><th>Nhóm vùng</th><th>Tốc độ a</th><th>Xu hướng</th></tr></thead><tbody>${rows}</tbody></table>`;
}
function drawRegimes() {
  const g = GC(), R = S.meta.regimes;
  $("regimeSub").textContent = `${R.length} regime do MDL phát hiện. Mỗi thanh là một khoảng thời gian dùng chung một mô hình.`;
  plot("regimePlot", R.map((r) => ({ type: "bar", orientation: "h", y: [""], base: [r.start],
    x: [new Date(r.end) - new Date(r.start) + STEP_MS()], marker: { color: g[r.id % g.length], line: { color: "#fff", width: 1 } },
    hovertemplate: `Regime #${r.id + 1}<br>${fmtDate(r.start)} → ${fmtDate(r.end)}<br>(dk, dl, ds) = (${r.ranks.join(", ")})<extra></extra>` })),
  layout({ barmode: "overlay", xaxis: { type: "date" }, yaxis: { visible: false }, showlegend: false, hovermode: "closest",
    margin: { l: 8, r: 8, t: 8, b: 30 }, shapes: stepLine(), bargap: 0.25 }));
}
function drawMae() {
  const st = S.meta.steps.filter((s) => s.mae != null);
  const ok = st.filter((s) => s.known === S.meta.lf);
  const mean = (a) => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);
  const a = mean(ok.map((s) => s.mae)), b = mean(ok.map((s) => s.naive_mae));
  const win = ok.filter((s) => s.mae < s.naive_mae).length;
  $("maeSub").innerHTML = `MAE trên toàn tensor (thang [0, 1]) cho ${S.meta.lf} ${unitWord()} sau mỗi bước. Trung bình: <b>D-Tracker ${fmt(a, 3)}</b> · giữ nguyên giá trị cuối ${fmt(b, 3)} · tốt hơn ở ${win}/${ok.length} bước.`;
  plot("maePlot", [
    { x: st.map((s) => s.date), y: st.map((s) => s.naive_mae), name: "Giữ nguyên giá trị cuối", mode: "lines", line: { color: "#cbd5e1", width: 1.5 } },
    { x: st.map((s) => s.date), y: st.map((s) => s.mae), name: "D-Tracker", mode: "lines", line: { color: css("--accent"), width: 2 } },
  ], layout({ shapes: stepLine() }));
}
function markTrendStep() {
  if ($("regimePlot").data) Plotly.relayout($("regimePlot"), { shapes: stepLine() });
  if ($("maePlot").data) Plotly.relayout($("maePlot"), { shapes: stepLine() });
}

init().catch((e) => { $("mapTitle").textContent = "Lỗi khởi động"; $("mapSub").textContent = e.message; });
