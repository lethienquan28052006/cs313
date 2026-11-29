/* Không khí Việt Nam × D-Tracker – giao diện demo (vanilla JS + Plotly, chạy offline). */
"use strict";

let R = null;                                    // results.json
const S = { pol: 0, prov: 0, h: 13, win: 0, model: "stream", kgroup: 0, cModel: "latest" };
const $ = (id) => document.getElementById(id);
const cssv = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const SERIES = () => [1, 2, 3, 4, 5].map((i) => cssv(`--series-${i}`));
const KEYCOL = ["#6250d6", "#e34948", "#008300"];
const fmt = (v, d = 1) => (v == null || isNaN(v) ? "—" : Number(v).toLocaleString("vi-VN", { maximumFractionDigits: d, minimumFractionDigits: d }));
const dfmt = (s) => { const [y, m, d] = s.split("-"); return `${d}/${m}/${y}`; };
const cfgPlot = { displaylogo: false, responsive: true, modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d"] };

function baseLayout(extra = {}) {
  const t = cssv("--text-secondary"), g = cssv("--grid");
  return Object.assign({
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: getComputedStyle(document.body).fontFamily, size: 12, color: t },
    margin: { l: 52, r: 14, t: 10, b: 40 }, hovermode: "x unified",
    hoverlabel: { bgcolor: cssv("--surface-1"), bordercolor: cssv("--border"), font: { color: cssv("--text-primary") } },
    xaxis: { gridcolor: g, zeroline: false, linecolor: g },
    yaxis: { gridcolor: g, zeroline: false, linecolor: g },
    legend: { orientation: "h", y: -0.18, x: 0, font: { size: 11 } },
  }, extra);
}
const isDark = () => getComputedStyle(document.documentElement).colorScheme === "dark";
const SEQ = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"];
// giá trị nhỏ luôn "chìm" vào nền: sáng trên nền sáng, tối trên nền tối
const seqScale = () => (isDark() ? [...SEQ].reverse() : SEQ).map((c, i) => [i / 4, c]);
const divScale = () => [[0, cssv("--neg")], [0.5, cssv("--mid")], [1, cssv("--pos")]];
const plot = (id, data, layout) => Plotly.react(id, data, layout, cfgPlot);
const onClick = (id, fn) => { const el = $(id); if (!el.dataset.click) { el.dataset.click = 1; el.on("plotly_click", fn); } };

// ------------------------------------------------------------------ data helpers
const series = (k, j) => R.raw.map((row) => row[k][j]);
const provName = (j) => R.provinces[j].name;
const provLabel = (j) => { const p = R.provinces[j]; return p.new && p.new !== p.name ? `${p.name} (→ ${p.new})` : p.name; };
const northToSouth = () => R.provinces.map((p, j) => j).sort((a, b) => R.provinces[b].lat - R.provinces[a].lat);

function groupInfo(Wloc, Wkey) {
  const L = Wloc.length, dl = Wloc[0].length, dk = Wkey[0].length;
  const loc = [];
  for (let g = 0; g < dl; g++) {
    const col = Wloc.map((r) => r[g]), sum = col.reduce((a, b) => a + b, 0) || 1, mx = Math.max(...col) || 1;
    const lat = col.reduce((a, w, j) => a + w * R.provinces[j].lat, 0) / sum;
    const lon = col.reduce((a, w, j) => a + w * R.provinces[j].lon, 0) / sum;
    const top = col.map((w, j) => [w, j]).sort((a, b) => b[0] - a[0]);
    const short = (n) => n.replace("TP. Hồ Chí Minh", "TP.HCM");
    loc.push({ lat, lon, label: `L${g + 1} · ${short(provName(top[0][1]))}, ${short(provName(top[1][1]))}`,
      top: top.slice(0, 5).map(([, j]) => provName(j)), norm: col.map((w) => w / mx) });
  }
  const key = [];
  for (let i = 0; i < dk; i++) {
    const col = Wkey.map((r) => r[i]), mx = Math.max(...col) || 1;
    const top = col.map((w, k) => [w, R.pollutants[k]]).filter(([w]) => w >= 0.25 * mx).sort((a, b) => b[0] - a[0]).map(([, n]) => n);
    key.push({ label: `K${i + 1}: ${top.join(", ")}`, top });
  }
  const member = Wloc.map((r) => r.indexOf(Math.max(...r)));
  loc.forEach((g, gi) => {                       // thành phần vùng của nhóm (theo nhóm trội của từng tỉnh)
    const cnt = {};
    member.forEach((m, j) => { if (m === gi) { const r = R.provinces[j].region; cnt[r] = (cnt[r] || 0) + 1; } });
    g.n = Object.values(cnt).reduce((a, b) => a + b, 0);
    g.regions = Object.entries(cnt).sort((a, b) => b[1] - a[1]).map(([r, c]) => `${c} ${r}`).join(", ");
  });
  return { loc, key, member, L };
}

function currentInterp() {
  if (S.model === "stream") {
    const w = R.windows[S.win];
    return { ...w, start: w.t - R.config.lc, label: `cửa sổ kết thúc ${dfmt(w.date)}` };
  }
  if (S.model === "latest") return { ...R.latest.interp, start: R.latest.start, label: "mô hình mới nhất" };
  const r = R.regimes[+S.model];
  return { ...r.interp, start: r.start, label: `regime ${+S.model + 1}` };
}

// ------------------------------------------------------------------ init
async function init() {
  try {
    const res = await fetch("data/results.json", { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    R = await res.json();
  } catch (e) {
    $("loading").classList.add("error");
    $("loading").innerHTML = `<b>Chưa có kết quả.</b> Hãy chạy <code>python src/run_pipeline.py</code> (hoặc <code>./run_demo.sh</code>) rồi tải lại trang.<br><small>${e}</small>`;
    return;
  }
  if (typeof Plotly === "undefined") {
    $("loading").classList.add("error");
    $("loading").innerHTML = "Thiếu <code>web/vendor/plotly.min.js</code>. Chạy <code>python src/serve.py</code> (tự sao chép) hoặc <code>./run_demo.sh</code>.";
    return;
  }
  try { if ((await fetch("vendor/world_50m.json", { method: "HEAD" })).ok) cfgPlot.topojsonURL = "vendor/"; } catch (_) { /* dùng CDN */ }
  $("loading").remove();
  S.pol = Math.max(0, R.pollutants.indexOf("PM2.5"));
  S.prov = Math.max(0, R.provinces.findIndex((p) => p.geo === "VN-HN"));
  S.win = R.windows.length - 1;
  fillSelects();
  bindTabs();
  renderOverview();
  $("meta").textContent = `Chạy lúc ${R.meta.created} · chế độ ${R.meta.mode} · ${fmt(R.meta.runtime_s, 0)} giây`;
}

function opts(sel, items, value) {
  sel.innerHTML = items.map(([v, t]) => `<option value="${v}">${t}</option>`).join("");
  sel.value = String(value);
}

function fillSelects() {
  const pols = R.pollutants.map((p, k) => [k, R.pollutant_label[p]]);
  const provs = northToSouth().map((j) => [j, provLabel(j)]);
  for (const id of ["d-pol", "c-pol", "p-pol"]) { opts($(id), pols, S.pol); $(id).onchange = (e) => { S.pol = +e.target.value; syncAndRender(); }; }
  for (const id of ["d-prov", "c-prov", "p-prov"]) { opts($(id), provs, S.prov); $(id).onchange = (e) => { S.prov = +e.target.value; syncAndRender(); }; }
  opts($("p-h"), R.config.horizons.map((h) => [h, `${h} tuần`]), S.h = R.config.horizons[R.config.horizons.length - 1]);
  $("p-h").onchange = (e) => { S.h = +e.target.value; renderForecast(); };

  const models = [["stream", "Theo cửa sổ streaming (thanh trượt)"], ...R.regimes.map((r, i) => [i, `Regime ${i + 1} (từ ${dfmt(r.date)})`]), ["latest", "Mới nhất (dùng để dự báo tiến)"]];
  opts($("f-model"), models, S.model);
  $("f-model").onchange = (e) => { S.model = e.target.value; S.kgroup = 0; renderDiffusion(); };
  opts($("c-model"), models.slice(1), S.cModel);
  $("c-model").onchange = (e) => { S.cModel = e.target.value; renderDecomp(); };
  const win = $("f-win");
  win.max = R.windows.length - 1; win.value = S.win;
  win.oninput = () => { S.win = +win.value; S.model = "stream"; $("f-model").value = "stream"; renderDiffusion(); };
  let timer = null;
  $("f-play").onclick = () => {
    if (timer) { clearInterval(timer); timer = null; $("f-play").textContent = "▶ Chạy"; return; }
    $("f-play").textContent = "❚❚ Dừng"; S.model = "stream"; $("f-model").value = "stream";
    if (S.win >= R.windows.length - 1) S.win = 0;
    timer = setInterval(() => {
      S.win += 1; win.value = S.win; renderDiffusion();
      if (S.win >= R.windows.length - 1) { clearInterval(timer); timer = null; $("f-play").textContent = "▶ Chạy"; }
    }, 700);
  };
}

function syncAndRender() {
  for (const id of ["d-pol", "c-pol", "p-pol"]) $(id).value = S.pol;
  for (const id of ["d-prov", "c-prov", "p-prov"]) $(id).value = S.prov;
  renderActive();
}

let active = "overview";
function bindTabs() {
  document.querySelectorAll("#tabs button").forEach((b) => b.onclick = () => {
    document.querySelectorAll("#tabs button").forEach((x) => x.classList.toggle("active", x === b));
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.id === b.dataset.tab));
    active = b.dataset.tab; renderActive();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  $("theme").onclick = () => {
    const dark = document.documentElement.dataset.theme
      ? document.documentElement.dataset.theme === "dark"
      : matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("theme", document.documentElement.dataset.theme); } catch (_) { /* ignore */ }
    renderActive();
  };
}
function renderActive() {
  ({ overview: renderOverview, data: renderData, diffusion: renderDiffusion, decomp: renderDecomp, forecast: renderForecast, method: renderMethod })[active]();
}

// ------------------------------------------------------------------ overview
function renderOverview() {
  const m = R.metrics, H = String(R.config.horizons[R.config.horizons.length - 1]);
  const base = Object.keys(m).filter((k) => !k.startsWith("D-Tracker"));
  const bestBase = base.reduce((a, b) => (m[a][H].MAE < m[b][H].MAE ? a : b));
  const dt = m["D-Tracker"][H].MAE, bb = m[bestBase][H].MAE;
  const [dk, dl, ds] = R.selected_rank;
  $("kpis").innerHTML = [
    [`${R.meta.T}×${R.meta.K}×${R.meta.L}`, "Tensor tuần × chất × tỉnh", `${dfmt(R.dates[0])} → ${dfmt(R.dates[R.dates.length - 1])}`],
    [`(${dk}, ${dl}, ${ds})`, "MDL chọn (d<sub>k</sub>, d<sub>l</sub>, d<sub>s</sub>)", `${R.mdl_grid.length} tổ hợp đã thử`],
    [`${R.regimes.length}`, "Regime phát hiện", R.switches.length ? `chuyển lúc ${R.switches.map((s) => dfmt(R.dates[s])).join(", ")}` : "không chuyển regime"],
    [fmt(dt, 4), `MAE D-Tracker, h = ${H} tuần`, `${bestBase}: ${fmt(bb, 4)} (${dt <= bb ? "D-Tracker tốt hơn" : "baseline tốt hơn"} ${fmt(Math.abs(1 - dt / bb) * 100, 0)}%)`],
    [`${fmt(R.meta.runtime_s / 60, 1)} phút`, "Thời gian chạy toàn bộ", `${R.windows.length} bước streaming, CPU`],
  ].map(([v, l, s]) => `<div class="kpi"><div class="v">${v}</div><div class="l">${l}</div><div class="s">${s}</div></div>`).join("");

  const it = R.latest.interp, gi = groupInfo(it.Wloc, it.Wkey), F = [];
  F.push(`MDL gom ${R.meta.L} tỉnh thành <b>${gi.loc.length} nhóm vùng ẩn</b>: ` + gi.loc.map((g) => `<b>${g.label}…</b> (${g.n} tỉnh: ${g.regions})`).join("; ") + ".");
  F.push(`Các chất được gom thành <b>${gi.key.length} nhóm</b>: ` + gi.key.map((k) => `<b>${k.label}</b>`).join("; ") + ".");
  let best = null;
  it.flux.forEach((M, i) => M.forEach((row, j) => row.forEach((v, mm) => { if (!best || v > best.v) best = { v, i, j, m: mm }; })));
  if (best && best.v > 0) F.push(`Dòng khuếch tán mạnh nhất (cửa sổ mới nhất): <b>${gi.loc[best.m].label} → ${gi.loc[best.j].label}</b> cho nhóm ${gi.key[best.i].label.split(":")[0]}.`);
  let amax = null, amin = null;
  it.A.forEach((row, i) => row.forEach((v, j) => { if (!amax || v > amax.v) amax = { v, i, j }; if (!amin || v < amin.v) amin = { v, i, j }; }));
  F.push(`Tốc độ A: xấu đi nhanh nhất ở <b>${gi.loc[amax.j].label}</b> (${gi.key[amax.i].label.split(":")[0]}, A = ${fmt(amax.v, 2)}); cải thiện nhanh nhất ở <b>${gi.loc[amin.j].label}</b> (A = ${fmt(amin.v, 2)}).`);
  const o = R.outliers[0];
  if (o) F.push(`Tuần bất thường nhất so với trend + seasonal: <b>${o.pollutant} tại ${o.province}, tuần ${dfmt(o.date)}</b> (${fmt(o.value)} µg/m³, z = ${fmt(o.z)}${o.fires_vn != null ? `; cả nước có ${fmt(o.fires_vn, 0)} điểm cháy vệ tinh tuần đó, ${o.fires || 0} trong tỉnh` : ""}). MDL ${R.outliers.some((r) => r.mdl) ? "chọn một số ô làm outlier thưa" : "không mã hóa ô nào thành outlier: các đợt cao vẫn chưa đủ lớn để bù chi phí mô tả"}.`);
  // mùa vụ: PM2.5 trung bình theo tháng, Bắc Bộ vs Nam Bộ
  const k = R.pollutants.indexOf("PM2.5");
  if (k >= 0) {
    const mon = (reg) => { const s = Array(12).fill(0), c = Array(12).fill(0);
      R.dates.forEach((d, t) => { const mm = +d.slice(5, 7) - 1; R.provinces.forEach((p, j) => { if (p.region === reg) { s[mm] += R.raw[t][k][j]; c[mm]++; } }); });
      return s.map((v, i) => v / (c[i] || 1)); };
    const n = mon("Bắc Bộ"), s = mon("Nam Bộ"), pk = n.indexOf(Math.max(...n)), lo = n.indexOf(Math.min(...n));
    F.push(`Mùa vụ rõ: PM2.5 trung bình ở Bắc Bộ cao nhất vào <b>tháng ${pk + 1}</b> (${fmt(n[pk])} µg/m³), thấp nhất tháng ${lo + 1} (${fmt(n[lo])}); Nam Bộ dao động ít hơn (${fmt(Math.min(...s))}–${fmt(Math.max(...s))}).`);
  }
  F.push(`Độ chính xác (h = ${H} tuần): D-Tracker MAE ${fmt(dt, 4)} so với baseline tốt nhất (${bestBase}) ${fmt(bb, 4)}. Bỏ diffusion: ${fmt(m["D-Tracker (bỏ diffusion)"][H].MAE, 4)}.`);
  $("findings").innerHTML = F.map((f) => `<li>${f}</li>`).join("");
}

// ------------------------------------------------------------------ data tab
function renderData() {
  const k = S.pol, pol = R.pollutants[k], ord = northToSouth();
  const mean = R.provinces.map((p, j) => series(k, j).reduce((a, b) => a + b, 0) / R.dates.length);
  plot("d-map", [{
    type: "scattergeo", lat: R.provinces.map((p) => p.lat), lon: R.provinces.map((p) => p.lon),
    text: R.provinces.map((p, j) => `${provLabel(j)}: ${fmt(mean[j])} µg/m³`), hoverinfo: "text",
    marker: { size: R.provinces.map((p, j) => (j === S.prov ? 20 : 13)), color: mean, colorscale: seqScale(),
      line: { color: R.provinces.map((p, j) => (j === S.prov ? cssv("--text-primary") : cssv("--surface-1"))), width: 2 },
      colorbar: { title: { text: "µg/m³", side: "right" }, thickness: 10, len: 0.6 } },
  }], geoLayout());
  onClick("d-map", (e) => { const p = e.points[0]; if (p.curveNumber === 0) { S.prov = p.pointIndex; syncAndRender(); } });

  plot("d-heat", [{
    type: "heatmap", x: R.dates, y: ord.map(provName), z: ord.map((j) => series(k, j)), colorscale: seqScale(),
    hovertemplate: "%{y}<br>tuần %{x}<br>%{z:.1f} µg/m³<extra></extra>", colorbar: { thickness: 10, title: { text: "µg/m³", side: "right" } },
  }], baseLayout({ margin: { l: 110, r: 10, t: 6, b: 30 }, hovermode: "closest", yaxis: { autorange: "reversed", tickfont: { size: 10 } } }));
  onClick("d-heat", (e) => { S.prov = northToSouth()[e.points[0].pointIndex[0]]; syncAndRender(); });

  $("d-line-title").textContent = `${R.pollutant_label[pol]} – ${provName(S.prov)} (µg/m³, trung bình tuần)`;
  plot("d-line", [
    { x: R.dates, y: series(k, S.prov), name: provName(S.prov), line: { color: cssv("--series-1"), width: 2 } },
    { x: R.dates, y: R.dates.map((d, t) => R.provinces.reduce((a, p, j) => a + R.raw[t][k][j], 0) / R.provinces.length), name: "Trung bình cả nước", line: { color: cssv("--text-muted"), width: 1.5, dash: "dot" } },
  ], baseLayout({ yaxis: { title: { text: "µg/m³" }, gridcolor: cssv("--grid") } }));
}

function geoLayout(extra = {}) {
  return Object.assign(baseLayout({ margin: { l: 0, r: 0, t: 0, b: 0 }, hovermode: "closest", showlegend: false }), {
    geo: {
      projection: { type: "mercator" }, lataxis: { range: [8.2, 23.6] }, lonaxis: { range: [101.8, 110.6] },
      showland: true, landcolor: cssv("--surface-2"), showocean: true, oceancolor: cssv("--surface-1"),
      showcountries: true, countrycolor: cssv("--border"), coastlinecolor: cssv("--text-muted"),
      showframe: false, bgcolor: "rgba(0,0,0,0)", resolution: 50,
    },
  }, extra);
}

// ------------------------------------------------------------------ diffusion tab
function renderDiffusion() {
  const it = currentInterp(), gi = groupInfo(it.Wloc, it.Wkey), col = SERIES();
  $("f-win").value = S.win;
  const w = R.windows[S.win];
  $("f-win-out").textContent = S.model === "stream"
    ? `${S.win + 1}/${R.windows.length} · đến ${dfmt(w.date)}${w.switch ? " · ⚑ chuyển regime" : ""}`
    : it.label;
  if (S.kgroup >= gi.key.length) S.kgroup = 0;
  opts($("f-kgroup"), gi.key.map((k, i) => [i, k.label]), S.kgroup);
  $("f-kgroup").onchange = (e) => { S.kgroup = +e.target.value; renderDiffusion(); };
  const i = S.kgroup;

  // map: provinces coloured by dominant group + centroid + arrows
  const traces = gi.loc.map((g, gIdx) => {
    const js = gi.member.map((m, j) => (m === gIdx ? j : -1)).filter((j) => j >= 0);
    return {
      type: "scattergeo", name: g.label, lat: js.map((j) => R.provinces[j].lat), lon: js.map((j) => R.provinces[j].lon),
      text: js.map((j) => `${provLabel(j)}<br>${g.label}…<br>W_loc = ${fmt(it.Wloc[j][gIdx], 2)}`), hoverinfo: "text",
      marker: { size: js.map((j) => 8 + 12 * g.norm[j]), color: col[gIdx % 5], opacity: 0.9, line: { color: cssv("--surface-1"), width: 1.5 } },
    };
  });
  plot("f-map", traces, geoLayout({ showlegend: true, legend: { x: 0.02, y: 0.02, bgcolor: cssv("--surface-1"), font: { size: 11 } } }));

  // W_key
  plot("f-wkey", gi.key.map((k, kk) => ({ type: "bar", name: k.label.split(":")[0], x: R.pollutants, y: it.Wkey.map((r) => r[kk]),
    marker: { color: KEYCOL[kk % 3], line: { color: cssv("--surface-1"), width: 2 } } })),
    baseLayout({ barmode: "group", bargap: 0.25, hovermode: "closest", legend: { orientation: "h", y: 1.15 }, margin: { l: 40, r: 10, t: 24, b: 30 } }));

  // A heatmap (diverging, 0 = neutral)
  const amax = Math.max(0.05, ...it.A.flat().map(Math.abs));
  plot("f-A", [{ type: "heatmap", z: it.A, x: gi.loc.map((g) => g.label), y: gi.key.map((k) => k.label.split(":")[0]),
    zmin: -amax, zmax: amax, colorscale: divScale(), text: it.A.map((r) => r.map((v) => fmt(v, 2))), texttemplate: "%{text}",
    hovertemplate: "%{y} @ %{x}<br>A = %{z:.3f}<extra></extra>", colorbar: { thickness: 8 } }],
    baseLayout({ hovermode: "closest", margin: { l: 40, r: 10, t: 6, b: 50 }, yaxis: { autorange: "reversed" } }));

  // sơ đồ mạng giữa các nhóm tỉnh: nút = nhóm, mũi tên = dòng khuếch tán (m -> j)
  const F = it.flux[i], fmax = Math.max(0, ...F.flat()), n = gi.loc.length;
  const pos = gi.loc.map((_, g) => n === 2 ? [g === 0 ? -1 : 1, 0]
    : [Math.cos(Math.PI / 2 + 2 * Math.PI * g / n), Math.sin(Math.PI / 2 + 2 * Math.PI * g / n)]);
  const ann = [];
  F.forEach((row, j) => row.forEach((v, m) => {
    if (j === m || fmax <= 0 || v < 0.03 * fmax) return;
    const [x0, y0] = pos[m], [x1, y1] = pos[j], dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy);
    const ox = -dy / L * 0.12, oy = dx / L * 0.12, sh = 0.22;           // lệch sang bên để 2 chiều không chồng nhau
    ann.push({ x: x1 - dx / L * sh + ox, y: y1 - dy / L * sh + oy, ax: x0 + dx / L * sh + ox, ay: y0 + dy / L * sh + oy,
      xref: "x", yref: "y", axref: "x", ayref: "y", showarrow: true, arrowhead: 2, arrowsize: 1,
      arrowwidth: 1.5 + 7 * v / fmax, arrowcolor: cssv("--text-secondary"), opacity: 0.85, text: "" });
    ann.push({ x: (x0 + x1) / 2 + ox * 2.2, y: (y0 + y1) / 2 + oy * 2.2, text: fmt(v, 3), showarrow: false,
      font: { size: 11, color: cssv("--text-primary") }, bgcolor: cssv("--surface-1") });
  }));
  if (!ann.length) ann.push({ x: 0, y: -1.25, text: "Không có dòng khuếch tán đáng kể cho nhóm chất này", showarrow: false, font: { color: cssv("--text-muted") } });
  plot("f-flux", [{ x: pos.map((p_) => p_[0]), y: pos.map((p_) => p_[1]), mode: "markers+text", text: gi.loc.map((g) => `<b>L${g.label.slice(1, 2)}</b>`),
    textfont: { color: "#fff", size: 13 }, hovertext: gi.loc.map((g) => `${g.label}…<br>${g.n} tỉnh (${g.regions})`), hoverinfo: "text",
    marker: { size: gi.loc.map((g) => 34 + 0.5 * g.n), color: gi.loc.map((_, g) => col[g % 5]), line: { color: cssv("--surface-1"), width: 3 } } },
    { x: pos.map((p_) => p_[0]), y: pos.map((p_) => p_[1] - 0.42), mode: "text", text: gi.loc.map((g) => g.label.split("· ")[1] + "…"), hoverinfo: "skip",
      textfont: { size: 11, color: cssv("--text-secondary") } }],
    baseLayout({ showlegend: false, hovermode: "closest", annotations: ann, margin: { l: 10, r: 10, t: 10, b: 10 },
      xaxis: { visible: false, range: [-1.7, 1.7] }, yaxis: { visible: false, range: n === 2 ? [-1.1, 0.8] : [-1.6, 1.4], scaleanchor: "x" } }));

  // latent trajectories
  const x = R.dates.slice(it.start, it.start + R.config.lc);
  plot("f-V", gi.loc.map((g, gIdx) => ({ x, y: it.V.map((v) => v[i][gIdx]), name: g.label, line: { color: col[gIdx % 5], width: 2 } })),
    baseLayout({ yaxis: { title: { text: `V(t), ${gi.key[i].label.split(":")[0]}` }, gridcolor: cssv("--grid") } }));
}

// ------------------------------------------------------------------ decomposition tab
function decompSource() {
  return S.cModel === "latest" ? R.latest.decomposition : R.regimes[+S.cModel].decomposition;
}
function renderDecomp() {
  const d = decompSource(), k = S.pol, j = S.prov, n = d.trend.length;
  const x = R.dates.slice(d.start, d.start + n);
  const act = x.map((_, t) => R.raw[d.start + t][k][j]);
  const tr = d.trend.map((r) => r[k][j]), se = d.seasonal.map((r) => r[k][j]), ou = d.outlier.map((r) => r[k][j]);
  const oi = ou.map((v, t) => (v > 0 ? t : -1)).filter((t) => t >= 0);
  const col = SERIES(), unit = "µg/m³", pol = R.pollutants[k];
  plot("c-main", [
    { x, y: act, name: "Thực tế", line: { color: cssv("--text-muted"), width: 1.5 } },
    { x, y: tr, name: "Trend", line: { color: col[0], width: 2.5 } },
    { x, y: tr.map((v, t) => v + se[t]), name: "Trend + seasonal", line: { color: col[1], width: 2 } },
    { x: oi.map((t) => x[t]), y: oi.map((t) => tr[t] + se[t] + ou[t]), name: "Outlier", mode: "markers",
      marker: { size: 9, color: cssv("--text-primary"), symbol: "x" } },
  ], baseLayout({ yaxis: { title: { text: `${pol} (${unit})` }, gridcolor: cssv("--grid") } }));
  const small = (id, y, c, mode = "lines") => plot(id, [{ x, y, mode, type: mode === "bar" ? "bar" : "scatter", line: { color: c, width: 2 }, marker: { color: c } }],
    baseLayout({ showlegend: false, margin: { l: 44, r: 8, t: 6, b: 30 } }));
  small("c-trend", tr, col[0]); small("c-seas", se, col[1]);
  const rs = act.map((v, t) => v - tr[t] - se[t]);
  plot("c-out", [{ type: "bar", x, y: rs, marker: { color: rs.map((v) => (v >= 0 ? cssv("--pos") : cssv("--neg"))) }, hovertemplate: "%{x}<br>%{y:.1f} µg/m³<extra></extra>" },
    { x: oi.map((t) => x[t]), y: oi.map((t) => rs[t]), mode: "markers", marker: { symbol: "x", size: 10, color: cssv("--text-primary") } }],
    baseLayout({ showlegend: false, hovermode: "closest", margin: { l: 44, r: 8, t: 6, b: 30 } }));

  $("c-table").innerHTML = `<thead><tr><th>Tuần</th><th>Tỉnh/thành</th><th>Chất</th><th>Giá trị (µg/m³)</th><th>Phần dư</th><th>z</th><th>MDL</th><th>Điểm cháy trong tỉnh</th><th>Điểm cháy cả nước</th></tr></thead><tbody>` +
    R.outliers.slice(0, 20).map((o, r) => `<tr data-r="${r}"><td class="l">${dfmt(o.date)}</td><td class="l">${o.province}</td><td class="l">${o.pollutant}</td><td>${fmt(o.value)}</td><td>+${fmt(o.excess)}</td><td>${fmt(o.z)}</td><td>${o.mdl ? "✓ outlier" : "—"}</td><td>${o.fires == null ? (o.fires_vn == null ? "—" : 0) : o.fires}</td><td>${o.fires_vn == null ? "—" : fmt(o.fires_vn, 0)}</td></tr>`).join("") + "</tbody>";
  $("c-table").querySelectorAll("tbody tr").forEach((tr_) => tr_.onclick = () => {
    const o = R.outliers[+tr_.dataset.r];
    S.pol = R.pollutants.indexOf(o.pollutant); S.prov = R.provinces.findIndex((p) => p.geo === o.geo);
    const inLatest = o.t >= R.latest.start;
    S.cModel = inLatest ? "latest" : String(R.regimes.map((g, i) => [g.start, i]).filter(([s]) => s <= o.t && o.t < s + R.config.lc).pop()?.[1] ?? 0);
    $("c-model").value = S.cModel; syncAndRender();
  });
}

// ------------------------------------------------------------------ forecast tab
function renderForecast() {
  const k = S.pol, j = S.prov, h = S.h, col = SERIES();
  const tx = R.windows.map((w) => R.dates[w.t + h - 1]);
  const traces = [
    { x: R.dates, y: series(k, j), name: "Thực tế", line: { color: cssv("--text-muted"), width: 1.5 } },
    { x: tx, y: R.windows.map((w) => w.forecast[h - 1][k][j]), name: "D-Tracker", mode: "lines+markers", line: { color: col[0], width: 2.5 }, marker: { size: 8 } },
  ];
  const names = Object.keys(R.baselines_h), cmap = { "Seasonal naive": col[1], Naive: col[2], "ETS (Holt damped)": col[3], "D-Tracker (bỏ diffusion)": col[4] };
  for (const nm of names) {
    traces.push({ x: tx, y: R.baselines_h[nm][h].map((W) => W[k][j]), name: nm, mode: "lines+markers",
      line: { color: cmap[nm], width: 1.5, dash: nm.startsWith("D-Tracker") ? "dot" : "solid" }, marker: { size: 8 },
      visible: nm === "Seasonal naive" || nm === "Naive" ? true : "legendonly" });
  }
  const f = R.latest.forward;
  traces.push({ x: [R.dates[R.dates.length - 1], ...f.dates], y: [series(k, j).at(-1), ...f.dtracker.map((r) => r[k][j])], name: "D-Tracker – dự báo tiến",
    line: { color: col[0], width: 2.5, dash: "dash" } });
  traces.push({ x: f.dates, y: f.seasonal_naive.map((r) => r[k][j]), name: "Seasonal naive – dự báo tiến", line: { color: col[1], width: 1.5, dash: "dash" }, visible: "legendonly" });
  const shapes = R.switches.map((s) => ({ type: "line", x0: R.dates[s], x1: R.dates[s], yref: "paper", y0: 0, y1: 1, line: { color: cssv("--regime"), width: 2, dash: "dot" } }));
  shapes.push({ type: "rect", x0: f.dates[0], x1: f.dates.at(-1), yref: "paper", y0: 0, y1: 1, fillcolor: cssv("--accent-soft"), opacity: 0.35, line: { width: 0 }, layer: "below" });
  shapes.push({ type: "rect", x0: R.dates[0], x1: R.dates[R.config.lc - 1], yref: "paper", y0: 0, y1: 1, fillcolor: cssv("--surface-2"), opacity: 0.6, line: { width: 0 }, layer: "below" });
  plot("p-main", traces, baseLayout({ shapes, yaxis: { title: { text: `${R.pollutants[k]} – ${provName(j)} (µg/m³)` }, gridcolor: cssv("--grid") },
    annotations: [{ x: R.dates[Math.floor(R.config.lc / 2)], y: 1, yref: "paper", text: "cửa sổ khởi tạo", showarrow: false, font: { size: 11, color: cssv("--text-muted") } },
      { x: f.dates[6], y: 1, yref: "paper", text: "dự báo tiến", showarrow: false, font: { size: 11, color: cssv("--text-muted") } }] }));

  // metrics table
  const m = R.metrics, H = R.config.horizons.map(String), cols = [...H.flatMap((x) => [[x, "MAE"], [x, "RMSE"]]), ["all", "MAE"]];
  const best = cols.map(([hh, met]) => Math.min(...Object.values(m).map((v) => v[hh][met])));
  $("p-table").innerHTML = `<thead><tr><th>Phương pháp</th>${cols.map(([hh, met]) => `<th>${hh === "all" ? "TB 1–" + R.config.lf : "h=" + hh} ${met}</th>`).join("")}</tr></thead><tbody>` +
    Object.entries(m).map(([nm, v]) => `<tr><td class="l ${nm === "D-Tracker" ? "dt" : ""}">${nm}</td>${cols.map(([hh, met], c) =>
      `<td class="${v[hh][met] === best[c] ? "best" : ""}">${v[hh][met].toFixed(4)}</td>`).join("")}</tr>`).join("") + "</tbody>";

  // MDL keep vs switch
  const wx = R.windows.map((w) => R.dates[w.t - 1]);
  plot("p-mdl", [
    { x: wx, y: R.windows.map((w) => w.cost_keep / 1e3), name: "Giữ mô hình cũ", line: { color: col[2], width: 2 } },
    { x: wx, y: R.windows.map((w) => w.cost_switch / 1e3), name: "Chuyển regime", line: { color: cssv("--regime"), width: 2 } },
    { x: R.windows.filter((w) => w.switch).map((w) => R.dates[w.t - 1]), y: R.windows.filter((w) => w.switch).map((w) => w.cost_switch / 1e3),
      name: "Đã chuyển", mode: "markers", marker: { size: 11, symbol: "star", color: cssv("--regime") } },
  ], baseLayout({ yaxis: { title: { text: "Tổng chi phí MDL (kbit)" }, gridcolor: cssv("--grid") }, margin: { l: 56, r: 10, t: 6, b: 30 }, legend: { orientation: "h", y: 1.18 } }));

  plot("p-time", [{ type: "bar", x: wx, y: R.windows.map((w) => w.seconds), marker: { color: R.windows.map((w) => (w.switch ? cssv("--regime") : col[0])) },
    hovertemplate: "%{x}<br>%{y:.1f} giây<extra></extra>" }],
    baseLayout({ showlegend: false, hovermode: "closest", yaxis: { title: { text: "giây / bước" }, gridcolor: cssv("--grid") }, margin: { l: 56, r: 10, t: 6, b: 30 } }));
}

// ------------------------------------------------------------------ method tab
function renderMethod() {
  const rows = [...R.mdl_grid].sort((a, b) => a.cost_T - b.cost_T);
  const sel = R.selected_rank.join(",");
  plot("m-grid", [{ type: "bar", x: rows.map((r) => `(${r.dk},${r.dl},${r.ds})`), y: rows.map((r) => r.cost_T / 1e3),
    marker: { color: rows.map((r) => ([r.dk, r.dl, r.ds].join(",") === sel ? cssv("--accent") : cssv("--mid"))) },
    customdata: rows.map((r) => [r.cost_M / 1e3, r.cost_E / 1e3]),
    hovertemplate: "(dk,dl,ds) = %{x}<br>Tổng = %{y:.1f} kbit<br>Mô hình = %{customdata[0]:.1f} · Sai số = %{customdata[1]:.1f}<extra></extra>" }],
    baseLayout({ showlegend: false, hovermode: "closest", yaxis: { title: { text: "Chi phí MDL (kbit)" }, gridcolor: cssv("--grid") }, margin: { l: 56, r: 10, t: 6, b: 50 } }));
}

try { const t = localStorage.getItem("theme"); if (t) document.documentElement.dataset.theme = t; } catch (_) { /* ignore */ }
window.addEventListener("DOMContentLoaded", init);
