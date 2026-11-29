#!/usr/bin/env bash
# =============================================================================
#  Không khí Việt Nam × D-Tracker – chạy toàn bộ demo bằng một lệnh
#
#  ./run_demo.sh                 dùng dữ liệu + kết quả có sẵn, chỉ mở giao diện
#  ./run_demo.sh --run           chạy lại mô hình (full, ~3-6 phút) rồi mở giao diện
#  ./run_demo.sh --run --quick   chạy lại bản rút gọn (~1 phút) để tập dượt
#  ./run_demo.sh --refresh-data  tải lại dữ liệu CAMS/FIRMS mới nhất, chạy mô hình, mở giao diện
#  ./run_demo.sh --port 8080     đổi cổng web (mặc định 8000)
#  ./run_demo.sh --jobs 4        giới hạn số tiến trình (máy ~8 GB RAM)
# =============================================================================
set -euo pipefail

ENV_NAME="dtracker-vn-air"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

RUN=0; QUICK=""; REFRESH=0; PORT=8000; JOBS=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --run) RUN=1 ;;
    --quick) QUICK="--quick" ;;
    --refresh-data) REFRESH=1; RUN=1 ;;
    --port) PORT="$2"; shift ;;
    --jobs) JOBS="$2"; shift ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Tùy chọn không hợp lệ: $1"; exit 1 ;;
  esac
  shift
done
say() { printf "\n\033[1;36m==> %s\033[0m\n" "$*"; }

say "1/4 Tìm conda"
if ! command -v conda >/dev/null 2>&1; then
  for d in "$HOME/miniforge3" "$HOME/mambaforge" "$HOME/miniconda3" "$HOME/anaconda3" "/opt/conda"; do
    [[ -f "$d/etc/profile.d/conda.sh" ]] && { source "$d/etc/profile.d/conda.sh"; break; }
  done
fi
command -v conda >/dev/null 2>&1 || { echo "Không tìm thấy conda. Cài Miniforge: https://github.com/conda-forge/miniforge" >&2; exit 1; }
eval "$(conda shell.bash hook)"

say "2/4 Môi trường '$ENV_NAME'"
if conda env list | awk '{print $1}' | grep -qx "$ENV_NAME"; then
  echo "đã có -> dùng lại"
else
  conda env create -q -f environment.yml
fi
conda activate "$ENV_NAME"
python --version

say "3/4 Dữ liệu và mô hình"
if [[ "$REFRESH" == "1" || ! -f ../../data/processed/vn_air.csv.gz ]]; then
  python src/fetch_data.py
fi
if [[ "$RUN" == "1" || ! -f web/data/results.json ]]; then
  export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONWARNINGS=ignore
  python src/run_pipeline.py $QUICK --jobs "$JOBS"
else
  echo "dùng kết quả có sẵn trong web/data/results.json (thêm --run để chạy lại)"
fi

say "4/4 Mở giao diện tại http://127.0.0.1:$PORT"
python src/serve.py --port "$PORT"
