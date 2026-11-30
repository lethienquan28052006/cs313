"""DOM contracts for the static D-Tracker interface (no network or browser)."""
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "web" / "static"
INDEX_HTML = STATIC / "index.html"
APP_JS = STATIC / "app.js"


class DocumentParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.classes = set()
        self.details_ids = set()
        self.disclosed_ids = set()
        self._details_depth = 0
        self.views = set()
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if element_id := attrs.get("id"):
            self.ids.add(element_id)
            if self._details_depth:
                self.disclosed_ids.add(element_id)
            if tag == "details":
                self.details_ids.add(element_id)
        if tag == "details":
            self._details_depth += 1
        self.classes.update(attrs.get("class", "").split())
        if view := attrs.get("data-view"):
            self.views.add(view)
        if tag == "script" and attrs.get("src"):
            self.assets.append(attrs["src"])
        if tag == "link" and attrs.get("href"):
            self.assets.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "details":
            self._details_depth -= 1


def parse_document():
    parser = DocumentParser()
    parser.feed(INDEX_HTML.read_text(encoding="utf-8"))
    return parser


def test_js_id_targets_exist():
    """Removing a selector target would break dynamic rendering at runtime."""
    ids = set(re.findall(r'\$\("([A-Za-z][\w-]*)"\)', APP_JS.read_text(encoding="utf-8")))
    assert ids <= parse_document().ids


def test_source_and_disclosure_landmarks():
    """Progressive disclosure must retain accessible truth and all three views."""
    document = parse_document()
    required_ids = {
        "liveBadge", "refreshBtn", "heroTitle", "heroContext",
        "moreInsights", "sentencesMore", "moreFlows", "arrowListMore",
        "jobDetails", "jobStatus",
        "maeValue", "maeCompare", "insightMeta", "forecastWindow",
        "cellsExplain", "regimeExplain",
    }
    assert required_ids <= document.ids
    assert {"insightMeta", "forecastWindow", "cellsExplain", "regimeExplain"} <= document.disclosed_ids
    assert {"moreInsights", "moreFlows", "jobDetails"} <= document.details_ids
    assert document.views == {"overview", "how", "trend", "eval"}
    assert {".ambient-light", ".hero", ".stage", ".control-dock", ".playback-dock", ".explain"} <= {
        f".{name}" for name in document.classes
    }


def test_walkthrough_controls_and_full_history_disclosure():
    """Forecast controls and input-window caption exist; full history stays disclosed."""
    document = parse_document()
    required = {"journeyPrev", "journeyAction", "journeyWindow", "journeyStep",
                "journeyCompare", "journeyMetrics", "journeyPlot", "fullHistory", "rollingPlot"}
    assert required <= document.ids
    assert "fullHistory" in document.details_ids
    assert "rollingPlot" in document.disclosed_ids


def test_removed_source_footer_and_legacy_forecast_copy():
    """User-requested copy removals must not remove the forecast/history functionality."""
    document = parse_document()
    assert {"dsSource", "fullSource", "dataNotes", "dataNoteText", "journeyPhase"}.isdisjoint(document.ids)
    page = INDEX_HTML.read_text(encoding="utf-8")
    assert "<footer>" not in page
    assert "WALK-FORWARD REPLAY" not in page
    assert "Một bước dự báo" not in page
    assert "Đường xám là dữ liệu thật" not in page
    assert "<h2>Dự báo</h2>" in page


def test_crypto_group_trend_progressive_disclosure_landmarks():
    """Crypto-only group comparison is optional and must not replace the walk-forward view."""
    document = parse_document()
    assert {"groupTrends", "groupTrendSub", "groupTrendPlot"} <= document.ids
    assert "groupTrends" in document.details_ids
    assert "groupTrendPlot" in document.disclosed_ids


def test_crypto_snapshot_notice_is_a_separate_optional_action():
    document = parse_document()
    assert "snapshotNotice" in document.ids
    assert "snapshotNotice" not in document.disclosed_ids


def test_dataset_meta_responses_reject_stale_loads():
    """A delayed dataset meta response must not overwrite a newer selection."""
    source = APP_JS.read_text(encoding="utf-8")
    assert "let datasetLoadSerial = 0;" in source
    assert "const loadSerial = ++datasetLoadSerial;" in source
    assert source.count("if (loadSerial !== datasetLoadSerial || S.ds !== ds) return;") >= 2


def test_regime_matrix_controls_and_scroll_container_exist():
    """Read-only regime matrices have explicit selectors and no page-wide table overflow."""
    document = parse_document()
    required = {"regimeMatrixSelect", "matrixMode", "matrixDKey", "matrixMeta",
                "matrixNote", "matrixTable", "matrixTableScroll"}
    assert required <= document.ids
    page = INDEX_HTML.read_text(encoding="utf-8")
    assert 'data-matrix-mode="A"' in page and 'data-matrix-mode="D"' in page


def test_offline_favicon_and_no_remote_ui_dependencies():
    """A missing icon or remote UI asset would produce errors/offline failures."""
    assert (STATIC / "favicon.svg").is_file()
    assert "/static/favicon.svg" in parse_document().assets
    assert all(asset.startswith(("/", "data:")) for asset in parse_document().assets)


def test_normal_text_color_tokens_meet_contrast_on_page_background():
    """Compute the WCAG contrast ratio, rather than merely checking color strings."""
    def luminance(hex_color):
        channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    css = (STATIC / "style.css").read_text(encoding="utf-8")
    tokens = dict(re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{6})\s*;", css))
    background = luminance(tokens["--bg"])
    ratios = {}
    for name in ("--ink", "--ink-2", "--muted", "--faint", "--accent", "--up", "--down"):
        foreground = luminance(tokens[name])
        ratios[name] = (max(foreground, background) + 0.05) / (min(foreground, background) + 0.05)
    assert all(ratio >= 4.5 for ratio in ratios.values()), ratios
