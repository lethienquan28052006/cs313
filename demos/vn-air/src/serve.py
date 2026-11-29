"""Phục vụ giao diện web của demo (chỉ dùng thư viện chuẩn).

    python src/serve.py                    -> http://127.0.0.1:8000
    python src/serve.py --host 0.0.0.0     -> cho máy khác cùng mạng LAN truy cập
Tự sao chép plotly.min.js từ gói Python `plotly` vào web/vendor/ nếu chưa có (giao diện chạy offline).
"""
import argparse
import functools
import http.server
import shutil
import webbrowser
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"


def ensure_topojson():
    """Bản đồ nền (đường bờ biển/biên giới) của Plotly; tải một lần để giao diện chạy offline."""
    dst = WEB / "vendor" / "world_50m.json"
    if dst.exists():
        return
    try:
        import urllib.request
        dst.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve("https://cdn.plot.ly/world_50m.json", dst)
        print("Đã tải bản đồ nền", dst.relative_to(WEB.parent))
    except Exception as e:  # không có mạng: giao diện sẽ thử lấy từ CDN khi mở trang
        print("Không tải được bản đồ nền (sẽ dùng CDN khi có mạng):", e)


def ensure_plotly():
    dst = WEB / "vendor" / "plotly.min.js"
    if dst.exists():
        return
    try:
        import plotly
    except ImportError:
        raise SystemExit("Thiếu gói `plotly`. Kích hoạt env: conda activate dtracker-vn-air")
    src = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
    dst.parent.mkdir(exist_ok=True)
    shutil.copy(src, dst)
    print("Đã sao chép", dst.relative_to(WEB.parent))


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    """Không cache: chạy lại pipeline rồi F5 là thấy kết quả mới ngay."""

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):  # bớt log mỗi request
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--no-open", action="store_true", help="không tự mở trình duyệt")
    args = ap.parse_args()
    ensure_plotly()
    ensure_topojson()
    if not (WEB / "data" / "results.json").exists():
        print("CẢNH BÁO: chưa có web/data/results.json -> chạy `python src/run_pipeline.py` trước.")
    handler = functools.partial(NoCacheHandler, directory=str(WEB))
    with http.server.ThreadingHTTPServer((args.host, args.port), handler) as srv:
        url = f"http://{'127.0.0.1' if args.host == '0.0.0.0' else args.host}:{args.port}"
        print(f"Giao diện demo: {url}   (Ctrl+C để dừng)")
        if not args.no_open:
            try:
                webbrowser.open(url)
            except Exception:
                pass
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            print("\nĐã dừng.")


if __name__ == "__main__":
    main()
