/* D-Tracker demo front-end. Plain JS + Plotly, no build step. */
"use strict";

Plotly.setPlotConfig({ topojsonURL: "/static/vendor/topojson/" });

const S = { ds: null, meta: null, kw: 0, loc: 0, h: 7, step: 0, detail: null, series: null,
            view: "overview", mapMode: "now", eval: null, evalMetric: "mae", playing: null, jobTimer: null, journeyPhase: 0, journeyReady: false,
            snapshotAvailable: null, freshTimer: null, freshChecking: false, interactionSerial: 0,
            matrixMode: "A", matrixFollow: true, matrixRegimeId: null, matrixData: null, matrixSerial: 0 };
const $ = (id) => document.getElementById(id);
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const GC = () => [0, 1, 2, 3, 4, 5].map((i) => css(`--g${i}`));
const unitWord = () => ({ "5m": "mốc 5 phút", H: "giờ", D: "ngày" }[S.meta.freq] || "tuần");
const STEP_MS = () => ({ "5m": 3e5, H: 36e5, D: 864e5 }[S.meta.freq] || 6048e5);
const valueUnit = () => S.meta && S.meta.map_view === "network" ? (S.kw === 2 ? "lượt" : "USDT") : (S.meta ? S.meta.unit : "");
const groupWord = () => S.meta && S.meta.map_view === "network" ? "nhóm coin" : "nhóm vùng";
const fmt = (x, d = 1) => (x == null || Number.isNaN(x) ? "–" : Number(x).toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d }));
const rawFmt = (x) => {
  if (x == null || Number.isNaN(x)) return "–";
  if (!S.meta || S.meta.map_view !== "network") return fmt(x);
  const magnitude = Math.abs(Number(x));
  if (magnitude > 0 && magnitude < 1) return Number(x).toLocaleString("vi-VN", { maximumSignificantDigits: 8 });
  if (magnitude < 1000) return fmt(x, 4);
  return fmt(x);
};
const fmtDate = (s) => {
  if (!s) return "–";
  const [day, time] = s.split("T"); const [y, m, d] = day.split("-");
  return time ? `${S.meta && S.meta.freq === "5m" ? time.slice(0, 5) : time.slice(0, 2) + "h"} ${d}/${m}` : `${d}/${m}/${y}`;
};
const VALUE_SCALE = [[0, "#ecfdf5"], [0.25, "#fde68a"], [0.5, "#fb923c"], [0.75, "#ef4444"], [1, "#7f1d1d"]];
const DS_SHORT = { aq_hourly: "Theo giờ", aq_daily: "Theo ngày", vn_air: "Theo tuần", device: "Thiết bị", pythonlib: "Thư viện Python", programming: "Lập trình", chatapp: "Mạng xã hội", crypto: "Crypto · 5m", covid: "COVID", ecommerce: "Mua sắm", disease: "Dịch bệnh" };
async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

function layout(extra = {}) {
  const grid = css("--plot-grid") || "#e7edf5";
  const base = {
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: css("--muted") || "#5d6c86", size: 12, family: "ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif" },
    margin: { l: 46, r: 10, t: 7, b: 32 },
    xaxis: { gridcolor: grid, showgrid: false, zeroline: false, linecolor: grid, ticks: "", automargin: true,
             tickformat: ({ W: "%m/%Y", H: "%d/%m\n%Hh", "5m": "%d/%m\n%H:%M" }[S.meta && S.meta.freq] || "%d/%m\n%Y"),
             hoverformat: S.meta && S.meta.freq === "5m" ? "%H:%M %d/%m/%Y" : S.meta && S.meta.freq === "H" ? "%Hh %d/%m/%Y" : "%d/%m/%Y" },
    yaxis: { gridcolor: grid, zeroline: false, ticks: "", automargin: true },
    legend: { orientation: "h", y: -0.16, x: 0, font: { size: 12 } },
    hovermode: "x unified",
    hoverlabel: { bgcolor: "#ffffff", bordercolor: grid, font: { color: css("--ink") || "#101a38", size: 12.5 } },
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
    `<button data-ds="${d.id}" title="${d.subtitle}" role="tab" aria-selected="false">${DS_SHORT[d.id] || d.short}${d.ready ? "" : " (chưa có)"}</button>`).join("");
  $("dsSwitch").querySelectorAll("button").forEach((b) => (b.onclick = () => loadDataset(b.dataset.ds)));
  document.querySelectorAll(".tab").forEach((b) => (b.onclick = () => setView(b.dataset.view)));
  document.querySelectorAll("#mapMode button").forEach((b) => {
    b.setAttribute("aria-pressed", String(b.classList.contains("on")));
    b.onclick = () => {
      S.interactionSerial += 1;
      S.mapMode = b.dataset.m;
      document.querySelectorAll("#mapMode button").forEach((x) => {
        x.classList.toggle("on", x === b);
        x.setAttribute("aria-pressed", String(x === b));
      });
      drawMap();
    };
  });
  $("locSel").onchange = (e) => { S.loc = +e.target.value; refreshAll(); };
  $("stepRange").oninput = (e) => { S.interactionSerial += 1; resetMatrixFollow(); S.step = +e.target.value; resetJourney(); updateStepLabel(); debounceDetail(); };
  $("playBtn").onclick = togglePlay;
  $("journeyPrev").onclick = () => moveJourneyStep(-1);
  $("journeyAction").onclick = advanceJourney;
  $("fullHistory").addEventListener("toggle", drawFullHistory);
  $("groupTrends").addEventListener("toggle", () => { S.interactionSerial += 1; drawGroupTrend(); });
  $("regimeMatrixSelect").onchange = (event) => {
    S.interactionSerial += 1;
    S.matrixFollow = false;
    S.matrixRegimeId = +event.target.value;
    loadRegimeMatrices();
  };
  document.querySelectorAll("#matrixMode button").forEach((button) => {
    button.onclick = () => {
      S.interactionSerial += 1;
      S.matrixMode = button.dataset.matrixMode;
      document.querySelectorAll("#matrixMode button").forEach((other) => {
        other.classList.toggle("on", other === button);
        other.setAttribute("aria-pressed", String(other === button));
      });
      renderRegimeMatrix();
    };
  });
  $("matrixDKey").onchange = () => { S.interactionSerial += 1; renderRegimeMatrix(); };
  $("refreshBtn").onclick = startRefresh;
  window.addEventListener("resize", () => fitStatValues(true), { passive: true });
  // ?ds=<id> opens a dataset directly, so a shared link can point at one demo
  const wanted = new URLSearchParams(window.location.search).get("ds");
  const first = list.find((d) => d.ready && d.id === wanted)
    || list.find((d) => d.ready && d.id === "aq_hourly") || list.find((d) => d.ready) || list[0];
  document.querySelectorAll("#evalMetric button").forEach((b) => {
    b.onclick = () => {
      S.evalMetric = b.dataset.metric;
      document.querySelectorAll("#evalMetric button").forEach((x) => {
        x.classList.toggle("on", x === b);
        x.setAttribute("aria-pressed", String(x === b));
      });
      drawEval();
    };
  });
  if (first) loadDataset(first.id);
  if (!S.freshTimer) S.freshTimer = setInterval(pollCryptoSnapshot, 30000);
}

function updateFreshnessBadge(error = null) {
  const m = S.meta, badge = $("liveBadge");
  if (!m) return;
  if (!m.live) {
    badge.className = "pill replay";
    badge.textContent = "REPLAY · Lịch sử";
    badge.title = "Phát lại dữ liệu lịch sử, không phải dữ liệu trực tiếp";
    return;
  }
  badge.className = `pill ${error ? "stale" : "live"}`;
  badge.textContent = `${error ? "STALE" : "LIVE"} · ${fmtDate(m.last_date)}`;
  badge.title = error
    ? `Snapshot tốt gần nhất đến ${fmtDate(m.last_date)} · cập nhật mới thất bại: ${error}`
    : `Dữ liệu hoàn chỉnh gần nhất đến ${fmtDate(m.last_date)}`;
}

let datasetLoadSerial = 0;
async function loadDataset(ds) {
  const loadSerial = ++datasetLoadSerial;
  resetJourney();
  stopPlay();
  resetMatrixFollow();
  S.snapshotAvailable = null;
  $("snapshotNotice").hidden = true;
  S.ds = ds;
  S.eval = null;
  $("dsSwitch").querySelectorAll("button").forEach((b) => {
    const active = b.dataset.ds === ds;
    b.classList.toggle("on", active);
    b.setAttribute("aria-selected", String(active));
  });
  try {
    const meta = await api(`/api/${ds}/meta`);
    if (loadSerial !== datasetLoadSerial || S.ds !== ds) return;
    S.meta = meta;
  } catch (e) {
    if (loadSerial !== datasetLoadSerial || S.ds !== ds) return;
    $("mapTitle").textContent = "Chưa có dữ liệu";
    $("mapSub").textContent = e.message;
    return;
  }
  const m = S.meta;
  updateFreshnessBadge(m.job && m.job.error);
  $("refreshBtn").textContent = refreshActionLabel();
  const isNetwork = m.map_view === "network";
  document.querySelector("#view-overview .map-card .card-kicker").textContent =
    `${m.locations.length} ${isNetwork ? "COIN" : "ĐỊA ĐIỂM"} · ${m.keywords.length} ĐẠI LƯỢNG`;
  document.querySelector("#mapMode button[data-m='group']").textContent = isNetwork ? "Nhóm coin" : "Nhóm vùng";
  document.querySelector("#locSel").closest("label").querySelector("span").textContent = isNetwork ? "Coin" : "Địa điểm";
  document.querySelector(".location-card .card-kicker").textContent = isNetwork ? "COIN ĐANG CHỌN" : "ĐỊA ĐIỂM ĐANG CHỌN";
  document.querySelector("#view-trend .map-card .sub").textContent = isNetwork ? "Nhóm coin và tín hiệu lan truyền theo mô hình" : "Nhóm vùng và luồng đang hoạt động";
  document.querySelector("#view-trend .map-card .explain p").textContent = isNetwork
    ? "Cột trên Tổng quan là chủ đề cố định; màu là nhóm Wloc tự học. Mũi tên chỉ xuất hiện khi flux đang dương. Đây là lan truyền tín hiệu được mô hình ước lượng, không phải dòng tiền thật."
    : "Màu chấm là nhóm vùng; vòng tròn L1, L2… đặt ở tỉnh tiêu biểu nhất của nhóm. Mũi tên là dòng khuếch tán đang hoạt động ở cuối cửa sổ.";
  const wlocCard = $("wlocPlot").closest(".card");
  wlocCard.querySelector("h2").textContent = isNetwork ? "Nhóm coin" : "Nhóm vùng";
  wlocCard.querySelector(".explain p").textContent = isNetwork
    ? "Ô càng đậm thì coin càng thuộc nhóm. Đây là nhóm tự học, độc lập với nhãn Core/Layer-1/AI/Meme/DeFi cố định."
    : "Mô hình tự gom các địa phương có diễn biến giống nhau. Ô càng đậm thì địa phương càng thuộc nhóm đó.";
  $("groupTrends").hidden = !isNetwork;
  $("groupTrends").open = false;
  if ($("groupTrendPlot").data) Plotly.purge("groupTrendPlot");

  $("kwChips").innerHTML = m.keywords.map((k, i) => `<button class="chip" data-i="${i}" aria-pressed="false">${k.label}</button>`).join("");
  $("kwChips").querySelectorAll(".chip").forEach((c) => (c.onclick = () => { S.kw = +c.dataset.i; syncChips(); refreshAll(); }));
  $("locSel").innerHTML = m.locations.map((l, i) => `<option value="${i}">${l.name}</option>`).join("");
  const hs = m.horizons.length ? m.horizons
    : ({ H: [1, 6, 24, 48], D: m.lf > 14 ? [1, 7, 14, 21] : [1, 3, 7, 14] }[m.freq] || [1, 4, 8, 13]);
  const H = hs.filter((x) => x <= m.lf);
  $("hSeg").innerHTML = H.map((h) => `<button data-h="${h}" aria-pressed="false">${h} ${unitWord()}</button>`).join("");
  $("hSeg").querySelectorAll("button").forEach((b) => (b.onclick = () => { S.h = +b.dataset.h; syncH(); refreshAll(); }));

  S.kw = 0;
  S.loc = ds === "device" ? 0 : Math.max(0, m.locations.findIndex((l) => /Hà Nội|Cả nước|Việt Nam/.test(l.name)));
  S.h = H.includes(m.default_h) ? m.default_h : H[Math.min(2, H.length - 1)];
  syncChips(); syncH();
  $("locSel").value = S.loc;
  $("stepRange").max = Math.max(0, m.steps.length - 1);
  S.step = m.steps.length - 1;
  if (m.start_at) { const i = m.steps.findIndex((s) => s.date >= m.start_at); if (i >= 0) S.step = i; }
  $("stepRange").value = S.step;
  $("lcTxt").textContent = `${m.lc} ${unitWord()}`;
  updateStepLabel();
  if (m.job && m.job.running) pollJob();
  if (S.view === "eval") loadEval();
  await refreshAll();
}
function syncChips() {
  $("kwChips").querySelectorAll(".chip").forEach((c) => {
    const active = +c.dataset.i === S.kw;
    c.classList.toggle("on", active);
    c.setAttribute("aria-pressed", String(active));
  });
}
function syncH() {
  $("hSeg").querySelectorAll("button").forEach((b) => {
    const active = +b.dataset.h === S.h;
    b.classList.toggle("on", active);
    b.setAttribute("aria-pressed", String(active));
  });
}
function syncHeroContext() {
  if (!S.meta) return;
  const m = S.meta;
  const keyword = m.keywords[S.kw] ? m.keywords[S.kw].label : "—";
  const place = m.map_view === "network" ? "coin" : m.map_view === "world" ? "quốc gia" : "địa điểm";
  $("heroContext").textContent = `${keyword} · ${m.locations.length} ${place} · dự báo ${S.h} ${unitWord()}`;
}

function updateStepLabel() {
  const s = S.meta.steps[S.step];
  $("stepLabel").innerHTML = s
    ? `Bước <b>${S.step + 1}</b>/${S.meta.steps.length} · <b>${fmtDate(s.date)}</b>`
    : "—";
  const max = Math.max(1, S.meta.steps.length - 1);
  const progress = s ? Math.max(0, Math.min(100, S.step / max * 100)) : 0;
  $("stepRange").style.setProperty("--timeline-progress", `${progress}%`);
}

function journeyIdentity() { return `${S.ds}:${S.step}:${S.kw}:${S.loc}:${S.h}`; }
function resetMatrixFollow() {
  S.matrixFollow = true;
  S.matrixRegimeId = null;
  S.matrixData = null;
  S.matrixSerial += 1;
  $("regimeMatrixSelect").innerHTML = "";
  $("matrixDKey").innerHTML = "";
  $("matrixDKey").disabled = true;
  $("matrixDKeyWrap").hidden = S.matrixMode !== "D";
  $("matrixMeta").textContent = "Đang tải regime...";
  $("matrixNote").textContent = "Dữ liệu đọc từ regime.model, không phải window_model được fit lại tại bước.";
  $("matrixTable").innerHTML = "";
}

function resetJourney() {
  S.journeyPhase = 0;
  S.journeyReady = false;
  if (S.playing) stopPlay();
  S.detail = null;
  S.series = null;
  ["journeyAction", "journeyPrev", "playBtn"].forEach((id) => { $(id).disabled = true; });
  $("journeyWindow").textContent = "";
  $("journeyStep").textContent = "Đang tải dữ kiện…";
  ["journeyPlot", "miniForecast", "mapPlot", "rollingPlot", "groupTrendPlot"].forEach((id) => {
    if ($(id).data) Plotly.purge(id);
    if (id === "mapPlot") $(id)._bound = false;
  });
  ["stNow", "stFc", "stChg", "stNowD", "stFcD"].forEach((id) => { $(id).textContent = "–"; });
  $("journeyCompare").hidden = true;
}
function resetPlaybackStepView() {
  S.journeyReady = false;
  S.detail = null;
  ["journeyAction", "journeyPrev"].forEach((id) => { $(id).disabled = true; });
  $("journeyWindow").textContent = "";
  $("journeyStep").textContent = "Đang tải dữ kiện…";
  if ($("journeyPlot").data) Plotly.purge("journeyPlot");
  $("journeyCompare").hidden = true;
}
function journeyError(identity, error) {
  if (identity !== journeyIdentity()) return;
  $("journeyStep").textContent = `Không tải được dữ liệu · ${error.message}`;
}
function advanceJourney() {
  if (!S.journeyReady || !S.detail || !S.meta.steps.length) return;
  S.interactionSerial += 1;
  if (S.playing) stopPlay();
  if (S.journeyPhase < 2) {
    S.journeyPhase += 1;
    drawMap();
    drawLocCard();
    drawJourney();
  } else if (S.step < S.meta.steps.length - 1) {
    moveJourneyStep(1);
  } else {
    moveJourneyStep(-S.step);
  }
}
function moveJourneyStep(delta) {
  if (!S.journeyReady || !S.detail || !S.meta.steps.length) return;
  const next = Math.max(0, Math.min(S.meta.steps.length - 1, S.step + delta));
  if (next === S.step) return;
  S.interactionSerial += 1;
  resetMatrixFollow();
  if (S.playing) stopPlay();
  S.step = next;
  $("stepRange").value = S.step;
  resetJourney();
  updateStepLabel();
  debounceDetail();
}

let detailTimer = null;
function debounceDetail() { clearTimeout(detailTimer); detailTimer = setTimeout(refreshAll, 120); }

async function refreshAll() {
  S.interactionSerial += 1;
  resetJourney();
  syncHeroContext();
  const identity = journeyIdentity();
  document.querySelectorAll(".hTxt").forEach((e) => (e.textContent = `${S.h} ${unitWord()}`));
  try {
    const series = await api(`/api/${S.ds}/series?kw=${S.kw}&loc=${S.loc}&h=${S.h}`);
    if (identity !== journeyIdentity()) return;
    S.series = series;
    await loadDetail();
    if (identity !== journeyIdentity()) return;
    drawRolling();
    if (S.view === "trend") { drawRegimes(); drawMae(); }
  } catch (error) {
    journeyError(identity, error);
  }
}

async function loadDetail() {
  if (!S.meta || !S.meta.steps.length) return;
  const identity = journeyIdentity();
  try {
    const detail = await api(`/api/${S.ds}/step/${S.step}?kw=${S.kw}&loc=${S.loc}&h=${S.h}`);
    if (identity !== journeyIdentity()) return;
    S.detail = detail;
    S.journeyReady = true;
    drawAllDetail();
  } catch (error) {
    journeyError(identity, error);
  }
}

function drawAllDetail() {
  if (S.view === "overview") { drawMap(); drawLocCard(); drawSentences(); markRollingStep(); drawJourney(); drawGroupTrend(); }
  if (S.view === "how") { drawForecast(); drawDecomp(); drawLatent(); drawMdl(); drawW(); loadRegimeMatrices(); }
  if (S.view === "trend") { drawDiffMap(); drawCells(); markTrendStep(); }
}

function setView(v) {
  S.interactionSerial += 1;
  S.view = v;
  document.body.dataset.view = v;
  document.querySelectorAll(".tab").forEach((b) => {
    const active = b.dataset.view === v;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
    if (active) $("heroTitle").textContent = b.dataset.title;
  });
  document.querySelectorAll(".pane").forEach((p) => p.classList.toggle("hidden", p.id !== `view-${v}`));
  if (v === "eval") { loadEval(); return; }
  if (!S.detail) return;
  drawAllDetail();
  if (v === "overview") drawRolling();
  if (v === "trend") { drawRegimes(); drawMae(); }
}

/* ============================================================ playback */
const PLAY = "M7 5v14l12-7z", PAUSE = "M6 5h4v14H6zM14 5h4v14h-4z";
function togglePlay() { S.interactionSerial += 1; S.playing ? stopPlay() : startPlay(); }
function syncPlaybackState() {
  const playing = Boolean(S.playing);
  document.body.classList.toggle("is-playing", playing);
  $("playBtn").setAttribute("aria-label", playing ? "Tạm dừng" : "Phát lại");
  $("playBtn").setAttribute("aria-pressed", String(playing));
}
function startPlay() {
  if (!S.journeyReady || !S.detail || !S.meta.steps.length) return;
  if (S.step >= S.meta.steps.length - 1) { S.step = 0; resetMatrixFollow(); }
  S.journeyPhase = 2;
  drawMap();
  drawLocCard();
  drawJourney();
  $("playIcon").setAttribute("d", PAUSE);
  const tick = async () => {
    if (!S.playing) return;
    const run = S.playing;
    if (S.step >= S.meta.steps.length - 1) { stopPlay(); return; }
    resetMatrixFollow();
    S.step += 1; $("stepRange").value = S.step; updateStepLabel();
    resetPlaybackStepView();
    await loadDetail();
    if (!S.playing || S.playing !== run) return;
    S.playing = setTimeout(tick, 650);
    syncPlaybackState();
  };
  S.playing = setTimeout(tick, 0);
  updateStepLabel();
  syncPlaybackState();
}
function stopPlay() {
  if (S.playing) clearTimeout(S.playing);
  S.playing = null;
  $("playIcon").setAttribute("d", PLAY);
  syncPlaybackState();
}

/* ============================================================= refresh */
function refreshActionLabel() {
  if (S.ds === "crypto" && S.snapshotAvailable) return "Nạp snapshot mới";
  return S.meta && !S.meta.live ? "Chạy lại stream" : "Cập nhật dữ liệu";
}
function showRefreshError(error) {
  clearInterval(S.jobTimer);
  S.jobTimer = null;
  const message = error && error.message ? error.message : String(error);
  updateFreshnessBadge(message);
  $("jobDetails").open = true;
  $("jobLog").classList.remove("hidden");
  $("jobStatus").textContent = "Cập nhật thất bại · xem chi tiết";
  $("jobLog").textContent = `Lỗi: ${message}`;
  $("refreshBtn").disabled = false;
  $("refreshBtn").textContent = refreshActionLabel();
}
async function refreshCryptoSnapshot() {
  if (S.ds !== "crypto" || !S.snapshotAvailable) return false;
  const snapshot = S.snapshotAvailable, serial = S.interactionSerial;
  try {
    const meta = await api("/api/crypto/meta");
    if (S.ds !== "crypto" || serial !== S.interactionSerial || snapshot !== S.snapshotAvailable) return false;
    S.meta = meta;
    resetMatrixFollow();
    S.step = meta.steps.length - 1;
    $("stepRange").max = Math.max(0, meta.steps.length - 1);
    $("stepRange").value = S.step;
    S.snapshotAvailable = null;
    $("snapshotNotice").hidden = true;
    updateFreshnessBadge(meta.job && meta.job.error);
    $("refreshBtn").textContent = refreshActionLabel();
    updateStepLabel();
    await refreshAll();
    return true;
  } catch (error) {
    showRefreshError(error);
    return false;
  }
}
async function offerCryptoSnapshot(snapshot) {
  if (S.ds !== "crypto" || !S.meta || !snapshot || snapshot === S.meta.last_date) return;
  const atLatest = S.step === S.meta.steps.length - 1;
  if (S.view === "overview" && atLatest && S.journeyReady && S.detail && S.journeyPhase === 0 && !S.playing) {
    S.snapshotAvailable = snapshot;
    await refreshCryptoSnapshot();
    return;
  }
  S.snapshotAvailable = snapshot;
  $("snapshotNotice").textContent = `Có snapshot mới · ${fmtDate(snapshot)}`;
  $("snapshotNotice").hidden = false;
  $("refreshBtn").disabled = false;
  $("refreshBtn").textContent = refreshActionLabel();
}
async function pollCryptoSnapshot() {
  if (S.freshChecking || S.ds !== "crypto" || !S.meta) return;
  S.freshChecking = true;
  try {
    const job = await api("/api/crypto/status");
    if (S.ds !== "crypto" || !S.meta) return;
    S.meta.job = job;
    updateFreshnessBadge(job.error);
    if (!job.running) await offerCryptoSnapshot(job.snapshot);
  } catch (error) {
    if (S.ds === "crypto") updateFreshnessBadge(error.message);
  } finally {
    S.freshChecking = false;
  }
}
async function startRefresh() {
  S.interactionSerial += 1;
  if (S.ds === "crypto" && S.snapshotAvailable) {
    $("refreshBtn").disabled = true;
    $("refreshBtn").textContent = "Đang nạp snapshot…";
    await refreshCryptoSnapshot();
    $("refreshBtn").disabled = false;
    $("refreshBtn").textContent = refreshActionLabel();
    return;  // completed snapshot already exists; do not POST another fit
  }
  $("refreshBtn").disabled = true;
  $("jobDetails").open = true;
  $("jobStatus").textContent = "Đang chuẩn bị…";
  try {
    await api(`/api/${S.ds}/refresh`, { method: "POST" });
    pollJob();
  } catch (error) {
    showRefreshError(error);
  }
}
function pollJob() {
  $("jobLog").classList.remove("hidden");
  $("jobDetails").open = true;
  $("jobStatus").textContent = "Đang xử lý dữ liệu…";
  $("refreshBtn").disabled = true;
  $("refreshBtn").textContent = "Đang cập nhật…";
  clearInterval(S.jobTimer);
  const ds = S.ds;
  S.jobTimer = setInterval(async () => {
    let j;
    try {
      j = await api(`/api/${ds}/status`);
    } catch (error) {
      showRefreshError(error);
      return;
    }
    $("jobLog").textContent = (j.log || []).slice(-12).join("\n") + (j.error ? `\nLỗi: ${j.error}` : "");
    $("jobLog").scrollTop = 1e9;
    $("jobStatus").textContent = j.error ? "Có lỗi — xem chi tiết" : (j.running ? "Đang xử lý dữ liệu…" : "Cập nhật hoàn tất");
    if (j.error) {
      $("jobDetails").open = true;
      if (ds === S.ds) updateFreshnessBadge(j.error);
    }
    if (!j.running) {
      clearInterval(S.jobTimer);
      S.jobTimer = null;
      $("refreshBtn").disabled = false;
      $("refreshBtn").textContent = refreshActionLabel();
      if (!j.error) setTimeout(() => {
        $("jobLog").classList.add("hidden");
        $("jobDetails").open = false;
      }, 5000);
      if (ds === S.ds) {
        if (ds === "crypto") await offerCryptoSnapshot(j.snapshot);
        else loadDataset(ds);
      }
    }
  }, 1500);
}

/* ================================================================= map */
function geo() {
  if (S.meta && S.meta.map_view === "world") {
    return { scope: "world", resolution: 50, projection: { type: "natural earth" },
      showland: true, landcolor: "#e9eff5", showocean: true, oceancolor: "rgba(255,255,255,0)",
      showcountries: true, countrycolor: "#b9c8d8", countrywidth: 0.6, coastlinecolor: "#b9c8d8",
      showframe: false, lataxis: { range: [-50, 75] }, bgcolor: "rgba(0,0,0,0)" };
  }
  return {
    scope: "world", resolution: 50, projection: { type: "mercator" },
    lonaxis: { range: [95.5, 116.5] }, lataxis: { range: [7.6, 23.8] },
    showland: true, landcolor: "#e9eff5", showocean: true, oceancolor: "rgba(255,255,255,0)",
    showcountries: true, countrycolor: "#b9c8d8", countrywidth: 0.8, coastlinecolor: "#b9c8d8", coastlinewidth: 0.8,
    showlakes: false, showframe: false, bgcolor: "rgba(0,0,0,0)",
  };
}

function networkAxes(d) {
  const nodes = d.network.nodes, xs = nodes.map((p) => p.x), ys = nodes.map((p) => p.y);
  const top = Math.max(...ys) + 0.8;
  return {
    xaxis: { visible: false, range: [-0.65, d.network.narratives.length - 0.35], fixedrange: true },
    yaxis: { visible: false, range: [Math.min(...ys) - 0.8, top + 0.65], fixedrange: true },
    annotations: d.network.narratives.map((n) => ({ x: n.x, y: top, text: `<b>${n.label}</b>`, showarrow: false,
      font: { size: 12, color: css("--ink") } })),
  };
}

function drawCryptoMap() {
  const d = S.detail, m = S.meta, nodes = d.network.nodes, pts = d.map;
  const g = GC();
  let color, showscale = true, cmin, cmax, colorscale = VALUE_SCALE;
  if (S.mapMode === "group") {
    color = pts.map((p) => g[p.group % g.length]); showscale = false;
    $("mapTitle").textContent = "Nhóm coin tự động · cột là chủ đề";
    $("mapSub").textContent = "Màu = Wloc tự học · Core/L1/AI/Meme/DeFi là nhãn cố định";
  } else {
    color = pts.map((p) => S.mapMode === "now" ? p.now : p.forecast);
    const all = pts.flatMap((p) => [p.now, p.forecast]);
    cmin = Math.min(...all); cmax = Math.max(...all);
    $("mapTitle").textContent = `${m.keywords[S.kw].label} · ${S.mapMode === "now" ? fmtDate(d.window[1]) : "dự báo " + fmtDate(d.horizon_date)}`;
    $("mapSub").textContent = `${S.mapMode === "now" ? "Cuối cửa sổ" : "+" + d.horizon + " " + unitWord()} · ${valueUnit()}`;
  }
  const text = pts.map((p, i) => `<b>${nodes[i].id} · ${nodes[i].narrative}</b><br>Hiện tại: ${rawFmt(p.now)} ${valueUnit()}<br>Dự báo +${d.horizon}: ${rawFmt(p.forecast)} ${valueUnit()}`
    + (S.journeyPhase >= 2 && p.actual_h != null ? `<br>Thực tế +${d.horizon}: ${rawFmt(p.actual_h)} ${valueUnit()}` : "")
    + `<br>Nhóm Wloc L${p.group + 1} · ${d.loc_groups[p.group].label}`);
  const el = $("mapPlot");
  Plotly.react(el, [{
    x: nodes.map((p) => p.x), y: nodes.map((p) => p.y), type: "scatter", mode: "markers+text",
    text: nodes.map((p) => p.id), textposition: "top center", textfont: { size: 10, color: css("--ink") },
    hoverinfo: "text", hovertext: text, showlegend: false,
    marker: { size: pts.map((_, i) => i === S.loc ? 22 : 15), color, colorscale, cmin, cmax, showscale, opacity: 0.95,
      colorbar: { thickness: 8, len: 0.55, x: 1, outlinewidth: 0, title: { text: valueUnit(), side: "right", font: { size: 11 } } },
      line: { color: pts.map((_, i) => i === S.loc ? css("--accent") : "#ffffff"), width: pts.map((_, i) => i === S.loc ? 5 : 1.2) } },
  }], layout({ ...networkAxes(d), margin: { l: 15, r: 25, t: 12, b: 15 }, hovermode: "closest", dragmode: false }), PCFG);
  if (!el._bound) {
    el.on("plotly_click", (ev) => { const loc = ev.points[0].pointIndex; S.loc = loc; $("locSel").value = loc; refreshAll(); });
    el._bound = true;
  }
}

function drawMap() {
  const d = S.detail; if (!d) return;
  if (S.meta.map_view === "network") { drawCryptoMap(); return; }
  const m = S.meta, kwl = m.keywords[S.kw].label, pts = d.map;
  const sel = (i) => i === S.loc;
  let color, showscale = true, cmin, cmax, colorscale = VALUE_SCALE;
  if (S.mapMode === "group") {
    const g = GC(); color = pts.map((p) => g[p.group % g.length]); showscale = false;
    $("mapTitle").textContent = "Nhóm vùng tự động";
    $("mapSub").textContent = "Cùng màu = cùng diễn biến · W_loc";
  } else {
    color = pts.map((p) => (S.mapMode === "now" ? p.now : p.forecast));
    const all = pts.flatMap((p) => [p.now, p.forecast]);
    cmin = Math.min(...all); cmax = Math.max(...all);
    $("mapTitle").textContent = S.mapMode === "now" ? `${kwl} · ${fmtDate(d.window[1])}` : `${kwl} dự báo · ${fmtDate(d.horizon_date)}`;
    $("mapSub").textContent = S.mapMode === "now" ? `Cuối cửa sổ · ${m.unit}`
      : `+${d.horizon} ${unitWord()} · ${m.unit}`;
  }
  const text = pts.map((p) => `<b>${p.name}</b><br>Hiện tại: ${rawFmt(p.now)} ${m.unit}<br>Dự báo +${d.horizon}: ${rawFmt(p.forecast)}`
    + (S.journeyPhase >= 2 && p.actual_h != null ? `<br>Thực tế +${d.horizon}: ${rawFmt(p.actual_h)}` : "") + `<br>Nhóm vùng ${p.group + 1}`);
  const trace = {
    type: "scattergeo", lat: pts.map((p) => p.lat), lon: pts.map((p) => p.lon), text, hoverinfo: "text", mode: "markers",
    marker: {
      size: pts.map((_, i) => (sel(i) ? 20 : 12)), color, colorscale, cmin, cmax, showscale, opacity: 0.95,
      colorbar: { thickness: 8, len: 0.55, x: 0.98, outlinewidth: 0, tickfont: { size: 11 }, title: { text: m.unit, side: "right", font: { size: 11 } } },
      line: { color: pts.map((_, i) => (sel(i) ? "rgba(8,127,158,.48)" : "#ffffff")), width: pts.map((_, i) => (sel(i) ? 6 : 1.2)) },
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

function fitStatValues(reset = false) {
  ["stNow", "stFc", "stChg"].forEach((id) => {
    const el = $(id);
    el.style.fontSize = "";
    el.style.lineHeight = "";
    if (reset || !el.dataset.baseFontSize) {
      el.dataset.baseFontSize = parseFloat(getComputedStyle(el).fontSize);
    }
    const size = Number(el.dataset.baseFontSize);
    el.style.fontSize = `${size}px`;
    el.style.lineHeight = `${size * 1.12}px`;
    if (el.clientWidth <= 0) return;
    // A fresh node has no previous painted width that could masquerade as this text.
    const probe = el.cloneNode(true);
    probe.removeAttribute("id");
    probe.setAttribute("aria-hidden", "true");
    probe.style.cssText += `;position:fixed;left:-10000px;top:0;visibility:hidden;pointer-events:none;width:${el.clientWidth}px;`;
    el.parentElement.appendChild(probe);
    const measured = probe.scrollWidth;
    probe.remove();
    if (measured > el.clientWidth) {
      el.style.fontSize = `${Math.max(12, size * (el.clientWidth - 1) / measured)}px`;
    }
  });
}

function drawLocCard() {
  const d = S.detail, m = S.meta, p = d.map[S.loc], loc = m.locations[S.loc];
  $("locName").textContent = loc.name;
  $("locRegion").textContent = `${loc.region} · ${m.keywords[S.kw].label}`;
  const unit = `<small>${valueUnit()}</small>`;
  $("stNow").innerHTML = `${rawFmt(p.now)}${unit}`;
  $("stNowD").textContent = fmtDate(d.window[1]);
  $("stFcK").textContent = `Dự báo +${d.horizon} ${unitWord()}`;
  $("stFc").innerHTML = `${rawFmt(p.forecast)}${unit}`;
  $("stFcD").textContent = S.journeyPhase >= 2 && p.actual_h != null ? `thực tế ${rawFmt(p.actual_h)}` : fmtDate(d.horizon_date);
  const base = Math.abs(p.now);
  const chg = (p.forecast - p.now) / Math.max(base, 1e-9) * 100;
  $("stChg").innerHTML = base < 1e-6 || Math.abs(chg) > 999
    ? `<span class="${p.forecast > p.now ? "up" : "down"}">${p.forecast > p.now ? "▲" : "▼"}</span> <small>từ mức gần 0</small>`
    : `<span class="${chg > 0 ? "up" : "down"}">${chg > 0 ? "▲" : "▼"} ${fmt(Math.abs(chg), 0)}%</span>`;
  fitStatValues();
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
  $("insightSub").textContent = `Regime #${d.regime + 1}${d.switched ? " · vừa đổi" : ""} · ${d.ranks[1]} ${groupWord()}`;
  $("insightMeta").textContent = `${d.ranks[0]} nhóm đại lượng · ${d.ranks[1]} ${groupWord()} · ${d.n_outliers} điểm bất thường`;
  const item = (s) => { const [c, i] = sentenceIcon(s); return `<li><span class="ic ${c}">${i}</span><span>${s}</span></li>`; };
  $("sentences").innerHTML = d.sentences.slice(0, 1).map(item).join("");
  $("sentencesMore").innerHTML = d.sentences.slice(1).map(item).join("");
  $("moreInsights").hidden = false;
  $("moreInsights").querySelector("summary").textContent = d.sentences.length > 1
    ? `Chi tiết · ${d.sentences.length - 1} nhận định`
    : "Chi tiết mô hình";
}

/* ============================================================ series */
function seriesTraces(d, { trend = false, legend = true, revealFuture = true, showFit = true, showForecast = true } = {}) {
  const s = d.series, n = s.n_window, h = d.horizon, end = n + h;
  const known = revealFuture ? n + Math.min(d.future_known, h) : n;
  const tr = [
    { x: s.dates.slice(0, known), y: s.actual.slice(0, known), name: revealFuture ? "Thực tế" : "Dữ kiện đã biết", mode: "lines", line: { color: "#7b8ba3", width: 1.4 } },
  ];
  if (showFit) tr.push({ x: s.dates.slice(0, n), y: s.fit, name: "D-Tracker khớp", mode: "lines", line: { color: css("--g0"), width: 2 } });
  if (showForecast) tr.push({ x: s.dates.slice(n - 1, end), y: [s.fit[n - 1]].concat(s.forecast.slice(0, h)), name: "Dự báo đã tính", mode: "lines", line: { color: css("--accent"), width: 2.6 } });
  if (trend) tr.push({ x: s.dates.slice(0, end), y: s.trend.slice(0, end), name: "Xu hướng X_d", mode: "lines", line: { color: css("--g1"), width: 1.6, dash: "dot" } });
  tr.forEach((t) => (t.showlegend = legend));
  return tr;
}
function cutShapes(d) {
  const x = d.series.dates[d.series.n_window - 1];
  const x1 = d.horizon_date;
  return [{ type: "rect", x0: x, x1, yref: "paper", y0: 0, y1: 1, fillcolor: css("--accent"), opacity: 0.055, line: { width: 0 } },
          { type: "line", x0: x, x1: x, yref: "paper", y0: 0, y1: 1, line: { color: "#7b8ba3", width: 1, dash: "dot" } }];
}
function journeyInputContext(d) {
  const empty = { x: [], y: [], count: 0 };
  if (!S.series || !Array.isArray(S.series.dates) || !Array.isArray(S.series.values)) return empty;
  const inputIndex = S.series.dates.indexOf(d.window[0]);
  if (inputIndex <= 0) return empty;
  const quota = Math.min(24, Math.max(1, Math.floor(d.series.n_window * 0.1)));
  const count = Math.min(quota, inputIndex);
  return {
    x: S.series.dates.slice(inputIndex - count, inputIndex + 1),
    y: S.series.values.slice(inputIndex - count, inputIndex + 1),
    count,
  };
}
function journeyInputShapes(d) {
  const [x0, x1] = d.window;
  return [
    { type: "rect", x0, x1, yref: "paper", y0: 0, y1: 1, fillcolor: css("--g0"), opacity: 0.07, line: { width: 0 } },
    { type: "line", x0, x1: x0, yref: "paper", y0: 0, y1: 1, line: { color: css("--g0"), width: 1.2, dash: "dot" } },
  ];
}

function journeyComparison(d) {
  const s = d.series, n = s.n_window, k = Math.max(0, Math.min(d.horizon, d.future_known));
  const prediction = s.forecast.slice(0, k), actual = s.actual.slice(n, n + k), last = s.actual[n - 1];
  const mean = (values) => values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;
  return {
    known: k, horizon: d.horizon, prediction, actual,
    mae: mean(prediction.map((value, i) => Math.abs(value - actual[i]))),
    baseline: mean(actual.map((value) => Math.abs(last - value))),
  };
}
function drawJourney() {
  const d = S.detail, phase = S.journeyPhase;
  if (!S.journeyReady || !d) return;
  $("journeyAction").disabled = false;
  $("playBtn").disabled = false;
  $("journeyStep").textContent = `Bước ${S.step + 1}/${S.meta.steps.length} · ${S.meta.keywords[S.kw].label} · ${S.meta.locations[S.loc].name} · học đến ${fmtDate(d.window[1])}`;
  $("journeyAction").textContent = phase === 0 ? "Xem dự báo đã tính →" : phase === 1 ? "Đối chiếu thực tế →"
    : S.step < S.meta.steps.length - 1 ? "Bước tiếp →" : "Về bước đầu ↺";
  $("journeyPrev").disabled = S.step === 0;
  const context = journeyInputContext(d);
  const traces = seriesTraces(d, { revealFuture: phase >= 2, showFit: phase >= 1, showForecast: phase >= 1 });
  if (context.count > 0) traces.unshift({ x: context.x, y: context.y, name: "Lịch sử trước input window", mode: "lines", line: { color: "#a2adba", width: 1.3 }, showlegend: true });
  $("journeyWindow").textContent = `Input window: ${fmtDate(d.window[0])} → ${fmtDate(d.window[1])} · ${d.series.n_window} ${unitWord()} · thêm ${context.count} ${unitWord()} lịch sử`;
  plot("journeyPlot", traces, layout({ shapes: journeyInputShapes(d).concat(cutShapes(d)) }));
  $("journeyCompare").hidden = phase < 2;
  if (phase < 2) return;
  const result = journeyComparison(d), unit = valueUnit();
  $("journeyMetrics").textContent = result.mae == null ? "–" : rawFmt(result.mae);
  $("journeySummary").textContent = result.known === 0
    ? `Chưa có dữ liệu thực tế sau ${fmtDate(d.window[1])}. Chỉ hiện dự báo đã tính, không chấm MAE.`
    : `${result.known}/${result.horizon} ${unitWord()} có thực tế · D-Tracker ${rawFmt(result.mae)} · giữ giá trị cuối ${rawFmt(result.baseline)} ${unit}.`;
}
function drawMiniForecast() {
  const d = S.detail;
  plot("miniForecast", seriesTraces(d, { legend: false, revealFuture: S.journeyPhase >= 2,
    showFit: S.journeyPhase >= 1, showForecast: S.journeyPhase >= 1 }), layout({ shapes: cutShapes(d), margin: { l: 36, r: 4, t: 4, b: 22 } }));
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
function drawFullHistory() {
  if (S.view !== "overview" || !S.series) return;
  const s = S.series, g = GC();
  plot("rollingPlot", [
    { x: s.dates, y: s.values, name: "Thực tế", mode: "lines", line: { color: "#7b8ba3", width: 1.1 } },
    { x: s.rolling.map((r) => r.date), y: s.rolling.map((r) => r.value), name: `Dự báo trước ${S.h} ${unitWord()}`,
      mode: "markers", marker: { size: 6, color: s.rolling.map((r) => g[r.regime % g.length]), line: { color: "#fff", width: 0.8 } },
      text: s.rolling.map((r) => fmtDate(r.made_at)),
      hovertemplate: S.meta.map_view === "network" ? "%{y:.10g} · dự báo lúc %{text}<extra></extra>" : "%{y:.1f} · dự báo lúc %{text}<extra></extra>" },
  ], layout({ shapes: regimeShapes().concat(stepLine()), yaxis: { title: { text: valueUnit(), font: { size: 11 } } } }));
}
function drawRolling() { if (( $("fullHistory") || {}).open) drawFullHistory(); }
async function drawGroupTrend() {
  if (S.view !== "overview" || !S.meta || S.meta.map_view !== "network" || !$("groupTrends").open || !S.journeyReady || !S.detail) return;
  const identity = journeyIdentity(), d = S.detail, learned = d.map[S.loc].group;
  const label = d.loc_groups[learned].label;
  $("groupTrendSub").textContent = `Nhóm Wloc L${learned + 1} · ${label} · chỉ giá thật trước ${fmtDate(d.window[1])}, mỗi đường bắt đầu từ 100.`;
  try {
    const result = await api(`/api/${S.ds}/group_series?i=${S.step}&loc=${S.loc}&lookback=72`);
    if (identity !== journeyIdentity() || !$("groupTrends").open) return;
    const g = GC();
    $("groupTrendSub").textContent = `${result.series.length} coin cùng nhóm Wloc L${result.group + 1} · giá thật trước cutoff, mỗi đường bắt đầu từ 100 · không phải dự báo.`;
    plot("groupTrendPlot", result.series.map((item, i) => ({
      x: result.dates, y: item.rebased, name: S.meta.locations[item.loc].id, mode: "lines",
      line: { color: g[i % g.length], width: item.loc === S.loc ? 3 : 1.7 },
      text: item.raw.map((value) => `${S.meta.locations[item.loc].id}<br>Giá thật: ${rawFmt(value)} USDT`),
      hovertemplate: "%{text}<br>Mốc so sánh: %{y:.2f}<extra></extra>",
    })), layout({ shapes: stepLine(), yaxis: { title: { text: "Mốc 100", font: { size: 11 } } }, margin: { l: 48, r: 8, t: 5, b: 28 } }));
  } catch (error) {
    if (identity === journeyIdentity()) $("groupTrendSub").textContent = `Không tải được xu hướng nhóm · ${error.message}`;
  }
}
function markRollingStep() {
  if ($("rollingPlot").data) Plotly.relayout($("rollingPlot"), { shapes: regimeShapes().concat(stepLine()) });
}

/* ================================================================ how */
function drawForecast() {
  const d = S.detail;
  $("fcSub").textContent = `${S.meta.locations[S.loc].name} · ${S.meta.keywords[S.kw].label} · dự báo +${d.horizon} ${unitWord()} → ${fmtDate(d.horizon_date)}`;
  $("forecastWindow").textContent = `Cửa sổ dữ liệu: ${fmtDate(d.window[0])} → ${fmtDate(d.window[1])}`;
  plot("fcPlot", seriesTraces(d, { trend: true }), layout({ shapes: cutShapes(d) }));
}
function drawDecomp() {
  const d = S.detail, s = d.series, n = s.n_window, known = n + d.future_known;
  const notes = [];
  if (d.ranks[2] === 0) notes.push("MDL chọn d<sub>s</sub> = 0 nên không có lớp mùa vụ ở bước này.");
  if (!d.n_outliers) notes.push("Không có điểm bất thường nào đáng để lưu riêng.");
  $("decompSub").innerHTML = "X<sub>d</sub> + X<sub>s</sub> + X<sub>o</sub>";
  $("decompSub").closest(".card-head").querySelector(".explain p").innerHTML =
    "X ≈ xu hướng X<sub>d</sub> + mùa vụ X<sub>s</sub> + bất thường X<sub>o</sub>. Cộng ba lớp lại sẽ ra đường “D-Tracker khớp”. " + notes.join(" ");
  plot("decompPlot", [
    { x: s.dates.slice(0, known), y: s.actual.slice(0, known), name: "Thực tế", line: { color: "#7b8ba3", width: 1.2 }, yaxis: "y" },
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
  $("mdlBox").innerHTML = row("Giữ hiện tại", keep, css("--accent")) + row("Mô hình mới", sw, css("--g1"))
    + `<div class="verdict ${d.switched ? "switch" : "keep"}">${d.switched ? "ĐỔI REGIME · mô hình mới dùng ít bit hơn" : "GIỮ REGIME · mô hình hiện tại dùng ít bit hơn"}</div>`;
  $("rankBox").innerHTML = `<div class="lbl">Lịch sử số nhóm (d<sub>k</sub>, d<sub>l</sub>, d<sub>s</sub>)</div><div class="tags">`
    + S.meta.rank_log.map(([dt, r]) => `<span class="tag">${fmtDate(dt)} · (${r.join(", ")})</span>`).join("") + "</div>";
}
const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
function matrixFmt(value) {
  const x = Number(value);
  if (!Number.isFinite(x)) return "–";
  if (x === 0) return "0";
  if (Math.abs(x) < 1e-3) return x.toExponential(4);
  return x.toLocaleString("vi-VN", { maximumSignificantDigits: 10 });
}
function matrixGroupCell(groups, index, prefix) {
  const group = groups[index];
  return `${prefix}${index + 1}<small>${escapeHtml(group.label)}</small>`;
}

function renderRegimeMatrix() {
  const data = S.matrixData;
  $("matrixDKeyWrap").hidden = S.matrixMode !== "D";
  if (!data) return;
  if (S.matrixMode === "D") {
    const i = Math.max(0, Math.min(data.ranks[0] - 1, +$("matrixDKey").value || 0));
    const head = data.loc_groups.map((_, j) => `<th>${matrixGroupCell(data.loc_groups, j, "L")}</th>`).join("");
    const body = data.loc_groups.map((_, source) => {
      const cells = data.loc_groups.map((_, destination) => {
        const value = data.D[i][destination][source];
        return `<td data-cell="D:${i}:${destination}:${source}" data-value="${value}" title="D[${i}][${destination}][${source}] = ${value}">${matrixFmt(value)}</td>`;
      }).join("");
      return `<tr><th>${matrixGroupCell(data.loc_groups, source, "Nguồn L")}</th>${cells}</tr>`;
    }).join("");
    $("matrixTable").innerHTML = `<thead><tr><th>Nguồn j' ↓<br>Đích j →</th>${head}</tr></thead><tbody>${body}</tbody>`;
    $("matrixNote").textContent = `i = K${i + 1} (${data.key_groups[i].label}) · dòng = nguồn j' · cột = đích j · giá trị = D[i][j][j']. Đây là hệ số mô hình, không phải dòng tiền thật.`;
    return;
  }
  const head = data.loc_groups.map((_, j) => `<th>${matrixGroupCell(data.loc_groups, j, "L")}</th>`).join("");
  const body = data.A.map((row, i) => {
    const cells = row.map((value, j) => `<td data-cell="A:${i}:${j}" data-value="${value}" title="A[${i}][${j}] = ${value}">${matrixFmt(value)}</td>`).join("");
    return `<tr><th>${matrixGroupCell(data.key_groups, i, "K")}</th>${cells}</tr>`;
  }).join("");
  $("matrixTable").innerHTML = `<thead><tr><th>K<sub>i</sub> \\ L<sub>j</sub></th>${head}</tr></thead><tbody>${body}</tbody>`;
  $("matrixNote").textContent = `A[i][j] = phản ứng/tốc độ riêng của nhóm đại lượng Ki tại ${groupWord()} Lj. Hệ số có thể âm hoặc dương; bảng này lấy từ regime.model.`;
}

async function loadRegimeMatrices() {
  if (S.view !== "how" || !S.meta || !S.detail) return;
  const ds = S.ds, id = S.matrixFollow ? S.detail.regime : (S.matrixRegimeId ?? S.detail.regime);
  const previous = +$("matrixDKey").value || 0;
  S.matrixRegimeId = id;
  const serial = ++S.matrixSerial;
  $("regimeMatrixSelect").innerHTML = S.meta.regimes.map((r) => `<option value="${r.id}">#${r.id + 1} · ${fmtDate(r.start)}</option>`).join("");
  $("regimeMatrixSelect").value = id;
  S.matrixData = null;
  $("matrixTable").innerHTML = "";
  $("matrixDKey").innerHTML = "";
  $("matrixDKey").disabled = true;
  $("matrixMeta").textContent = `Đang tải regime #${id + 1}...`;
  $("matrixNote").textContent = "Đang tải hệ số và nhãn nhóm từ regime.model; nội dung của regime trước đã được xóa.";
  renderRegimeMatrix();
  try {
    const data = await api(`/api/${ds}/regime/${id}`);
    if (serial !== S.matrixSerial || ds !== S.ds) return;
    if (S.matrixFollow && (!S.detail || id !== S.detail.regime)) return;
    S.matrixData = data;
    $("matrixDKey").innerHTML = data.key_groups.filter((_, i) => i < data.ranks[0]).map((group, i) =>
      `<option value="${i}">K${i + 1} · ${escapeHtml(group.label)}</option>`).join("");
    $("matrixDKey").value = Math.min(previous, data.ranks[0] - 1);
    $("matrixDKey").disabled = false;
    $("matrixMeta").textContent = `Regime #${data.id + 1} · ${fmtDate(data.start)} → ${fmtDate(data.end)} · (dk, dl, ds) = (${data.ranks.join(", ")})`;
    renderRegimeMatrix();
  } catch (error) {
    if (serial === S.matrixSerial && ds === S.ds) {
      $("matrixMeta").textContent = `Không tải được regime #${id + 1}.`;
      $("matrixNote").textContent = `Không tải được ma trận regime · ${error.message}`;
    }
  }
}

function heat(id, z, y, x) {
  plot(id, [{ type: "heatmap", z, x, y, zmin: 0, zmax: 1, xgap: 2, ygap: 2,
    colorscale: [[0, "#f5f8fc"], [0.5, "#a6ecf5"], [1, "#5b56b8"]], showscale: false,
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
function drawCryptoDiffMap() {
  const d = S.detail, g = GC(), nodes = d.network.nodes, hubs = d.network.hubs;
  const traces = [{
    x: nodes.map((p) => p.x), y: nodes.map((p) => p.y), type: "scatter", mode: "markers+text",
    text: nodes.map((p) => p.id), textposition: "top center", textfont: { size: 9, color: css("--muted") },
    hoverinfo: "text", hovertext: nodes.map((p, i) => `${p.name}<br>${p.narrative}<br>Nhóm Wloc L${d.map[i].group + 1}`), showlegend: false,
    marker: { size: 10, color: d.map.map((p) => g[p.group % g.length]), opacity: 0.65, line: { color: "#ffffff", width: 1 } },
  }];
  const maxF = Math.max(1e-9, ...d.arrows.map((a) => a.flux));
  d.arrows.forEach((a) => {
    const source = hubs[a.src], destination = hubs[a.dst];
    if (!source || !destination || source.x == null || destination.x == null) return;
    const col = g[a.src % g.length];
    const arc = arcPoints([source.y, source.x], [destination.y, destination.x]);
    traces.push({ x: arc.map((p) => p[1]), y: arc.map((p) => p[0]), type: "scatter", mode: "lines+markers", showlegend: false,
      line: { width: 1.5 + 4.5 * a.flux / maxF, color: col }, opacity: 0.9,
      marker: { size: arc.map((_, i) => i === arc.length - 1 ? 14 : 0), symbol: "triangle-right", angleref: "previous", color: col },
      hoverinfo: "text", hovertext: `${d.key_groups[a.key_group].label}: L${a.src + 1} → L${a.dst + 1}<br>Tín hiệu mô hình, không phải dòng tiền thật` });
  });
  hubs.forEach((hub, j) => {
    if (!hub || hub.x == null) return;
    traces.push({ x: [hub.x], y: [hub.y], type: "scatter", mode: "markers+text", text: [`L${j + 1}`], textposition: "middle right",
      textfont: { size: 13, color: css("--ink") }, marker: { size: 24, color: "#ffffff", line: { width: 4, color: g[j % g.length] } },
      showlegend: false, hoverinfo: "text", hovertext: `${d.loc_groups[j].label}` });
  });
  plot("diffMap", traces, layout({ ...networkAxes(d), margin: { l: 15, r: 25, t: 12, b: 15 }, hovermode: "closest", dragmode: false }));
  renderFlowList();
}

function drawDiffMap() {
  const d = S.detail;
  if (S.meta.map_view === "network") { drawCryptoDiffMap(); return; }
  const g = GC(), pts = d.map;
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
    text: [`L${j + 1}`], textposition: "middle right", textfont: { size: 13, color: css("--ink") },
    marker: { size: 23, color: "#ffffff", line: { width: 4, color: g[j % g.length] } }, showlegend: false, hoverinfo: "skip" }); });
  plot("diffMap", traces, layout({ geo: geo(), margin: { l: 0, r: 0, t: 0, b: 0 }, hovermode: "closest", dragmode: false }));
  renderFlowList();
}

function renderFlowList() {
  const d = S.detail;
  const item = (a) => `<li><span class="ic flow">→</span><span><b>${d.key_groups[a.key_group].label}</b>:
     L${a.src + 1} (${d.loc_groups[a.src].label}) → L${a.dst + 1} (${d.loc_groups[a.dst].label})
     <br><small>${S.meta.map_view === "network" ? `F/w = ${fmt(100 * a.rel, 1)}% · cường độ mô hình tại cuối cửa sổ` : `${fmt(100 * a.rel, 1)}% mức nhóm đích mỗi ${unitWord()}`}</small></span></li>`;
  $("arrowList").innerHTML = d.arrows.length
    ? d.arrows.slice(0, 3).map(item).join("")
    : `<li><span class="ic flat">–</span><span>Không có dòng lan truyền đáng kể ở bước này.</span></li>`;
  $("arrowListMore").innerHTML = d.arrows.slice(3).map(item).join("");
  $("moreFlows").hidden = d.arrows.length < 4;
}
function drawCells() {
  const d = S.detail, g = GC();
  $("cellsSub").textContent = `Xu hướng ${S.meta.lf} ${unitWord()} tới · đã gồm khuếch tán`;
  const rows = d.cells.slice().sort((a, b) => Math.abs(b.pct) - Math.abs(a.pct)).map((c) => `
    <tr><td>${d.key_groups[c.key_group].label}</td>
    <td><span class="dot" style="background:${g[c.loc_group % g.length]}"></span>L${c.loc_group + 1} · ${d.loc_groups[c.loc_group].label}</td>
    <td class="num">${c.growth >= 0 ? "+" : ""}${fmt(c.growth, 3)}</td>
    <td class="num ${c.pct > 0 ? "up" : "down"}">${c.pct > 0 ? "▲" : "▼"} ${fmt(Math.abs(c.pct), 0)}%</td></tr>`).join("");
  $("cellsTable").innerHTML = `<table><thead><tr><th>Nhóm đại lượng</th><th>${groupWord()}</th><th>Tốc độ a</th><th>Xu hướng</th></tr></thead><tbody>${rows}</tbody></table>`;
}
function drawRegimes() {
  const g = GC(), R = S.meta.regimes;
  $("regimeSub").textContent = `${R.length} regime do MDL phát hiện`;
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
  $("maeSub").textContent = `MAE · ${S.meta.lf} ${unitWord()} sau mỗi bước · thang [0, 1]`;
  const compare = $("maeCompare");
  compare.className = "";
  if (!ok.length || !Number.isFinite(a) || !Number.isFinite(b)) {
    $("maeValue").textContent = "–";
    compare.textContent = "Chưa đủ dữ liệu thực tế để chấm điểm";
  } else {
    $("maeValue").textContent = fmt(a, 3);
    compare.className = a < b ? "good" : (a > b ? "warn" : "");
    const relation = b > 1e-12
      ? `${a < b ? "Giảm" : (a > b ? "Tăng" : "Ngang")}${a === b ? "" : ` ${fmt(Math.abs((a - b) / b * 100), 0)}%`} sai số`
      : `Baseline ${fmt(b, 3)}`;
    compare.textContent = `${relation} · baseline ${fmt(b, 3)} · tốt hơn ${win}/${ok.length} bước`;
  }
  plot("maePlot", [
    { x: st.map((s) => s.date), y: st.map((s) => s.naive_mae), name: "Giữ nguyên giá trị cuối", mode: "lines", line: { color: "#bcc9d9", width: 1.6 } },
    { x: st.map((s) => s.date), y: st.map((s) => s.mae), name: "D-Tracker", mode: "lines", line: { color: css("--accent"), width: 2.4 } },
  ], layout({ shapes: stepLine() }));
}
function markTrendStep() {
  if ($("regimePlot").data) Plotly.relayout($("regimePlot"), { shapes: stepLine() });
  if ($("maePlot").data) Plotly.relayout($("maePlot"), { shapes: stepLine() });
}

init().catch((e) => { $("mapTitle").textContent = "Lỗi khởi động"; $("mapSub").textContent = e.message; });

/* ================================================================ evaluation */
const EVAL_COLORS = { dtracker: "#2563eb", ablation: ["#8b5cf6", "#f59e0b", "#14b8a6"], baseline: ["#94a3b8", "#64748b", "#cbd5e1"] };

async function loadEval() {
  const ds = S.ds;
  if (!ds) return;
  if (!S.eval || S.eval.dataset !== ds) {
    try {
      const ev = await api(`/api/${ds}/eval`);
      if (S.ds !== ds) return;
      S.eval = ev;
    } catch (error) {
      S.eval = { dataset: ds, available: false, methods: [], error: error.message };
    }
  }
  drawEval();
}

function evalColor(m, counters) {
  if (m.kind === "dtracker") return EVAL_COLORS.dtracker;
  const list = EVAL_COLORS[m.kind] || EVAL_COLORS.baseline;
  counters[m.kind] = (counters[m.kind] || 0) + 1;
  return list[(counters[m.kind] - 1) % list.length];
}

function drawEval() {
  if (S.view !== "eval" || !S.eval) return;
  const ev = S.eval, metric = S.evalMetric;
  $("evalEmpty").hidden = ev.available;
  $("evalBody").hidden = !ev.available;
  if (!ev.available) {
    $("evalEmpty").textContent = ev.error
      ? `Không tải được kết quả đánh giá: ${ev.error}`
      : `Bộ dữ liệu này chưa có kết quả baseline/ablation. Chạy: python -m web.evaluate ${ev.dataset}`;
    return;
  }
  const hs = ev.horizons.map(String);
  const unit = S.meta ? unitWord() : "tuần";
  $("evalSub").textContent = `${ev.n_steps} bước stream · cửa sổ ${ev.lc} ${unit} · dữ liệu ${fmtDate(ev.window[0])} – ${fmtDate(ev.window[1])}`;
  const counters = {};
  const traces = ev.methods.map((m) => {
    const color = evalColor(m, counters);
    return {
      x: ev.horizons, y: hs.map((h) => m[metric][h]), name: m.label, mode: "lines+markers",
      line: { color, width: m.kind === "dtracker" ? 3.2 : 1.8, dash: m.kind === "baseline" ? "dot" : "solid" },
      marker: { size: m.kind === "dtracker" ? 8 : 6, color },
      hovertemplate: `%{y:.4f}<extra>${m.label}</extra>`,
    };
  });
  plot("evalPlot", traces, layout({
    xaxis: { title: { text: `Tầm dự báo h (${unit})` }, tickvals: ev.horizons, tickformat: "d", hoverformat: "d" },
    // log scale: one exploding ablation must not flatten every other line
    yaxis: { title: { text: `${metric.toUpperCase()} (thang log)` }, type: "log" },
    legend: { orientation: "h", y: -0.28, x: 0, font: { size: 11.5 } },
    margin: { l: 56, r: 10, t: 7, b: 40 }, hovermode: "x unified",
  }));
  const best = {};
  hs.forEach((h) => {
    const vals = ev.methods.map((m) => m[metric][h]).filter((v) => v != null);
    best[h] = Math.min(...vals);
  });
  const kindLabel = { dtracker: "D-Tracker", ablation: "Ablation", baseline: "Baseline" };
  $("evalTable").innerHTML =
    `<thead><tr><th>Phương pháp</th>${hs.map((h) => `<th>h = ${h}</th>`).join("")}</tr></thead><tbody>` +
    ev.methods.map((m) => `<tr class="kind-${m.kind}"><th>${m.label}<small>${kindLabel[m.kind] || m.kind}${m.regimes ? ` · ${m.regimes} regime` : ""}</small></th>` +
      hs.map((h) => {
        const v = m[metric][h];
        return `<td class="${v != null && v === best[h] ? "best" : ""}">${v == null ? "–" : v.toFixed(4)}</td>`;
      }).join("") + "</tr>").join("") + "</tbody>";
  $("evalNotes").innerHTML = evalNotes(ev, metric).map((t) => `<li>${t}</li>`).join("");
}

function evalNotes(ev, metric) {
  const by = Object.fromEntries(ev.methods.map((m) => [m.id, m]));
  const full = by.dtracker;
  if (!full) return [];
  const hs = ev.horizons.map(String);
  const avg = (m) => {
    const v = hs.map((h) => m[metric][h]).filter((x) => x != null);
    return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
  };
  const f = avg(full), notes = [];
  const pct = (x) => `${x > 0 ? "+" : ""}${fmt(100 * x, 1)}%`;
  const describe = {
    no_diffusion: "Tắt khuếch tán (D = 0): mỗi nhóm quốc gia tự tăng/giảm, không nhận mức quan tâm từ nhóm khác.",
    no_seasonal: "Tắt mùa vụ (d_s = 0): bỏ thành phần CP lặp theo năm như mùa cúm, mùa sốt xuất huyết.",
    no_rank_update: "Tắt RankUpdate: giữ nguyên số nhóm chọn lúc đầu cho cả stream.",
    naive: "Giữ nguyên tuần cuối: baseline mạnh ở tầm ngắn vì mức quan tâm thay đổi chậm.",
    seasonal_naive: "Lặp lại cùng tuần năm trước: baseline mạnh khi mùa vụ đều đặn.",
    window_mean: "Trung bình 2 năm gần nhất: dự báo phẳng.",
  };
  for (const m of ev.methods) {
    if (m.id === "dtracker") continue;
    const a = avg(m);
    if (a == null || f == null) continue;
    const rel = (a - f) / f;
    const verdict = rel > 0.005 ? `sai số cao hơn D-Tracker ${pct(rel)}` : rel < -0.005 ? `sai số thấp hơn D-Tracker ${pct(-rel).replace("+", "")}` : "ngang D-Tracker";
    notes.push(`<b>${m.label}</b> — ${verdict} (${metric.toUpperCase()} trung bình các tầm ${fmt(a, 4)} so với ${fmt(f, 4)}). ${describe[m.id] || ""}`);
  }
  return notes;
}
