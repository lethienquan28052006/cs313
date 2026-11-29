#!/usr/bin/env bash
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -euo pipefail

experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo="$experiment/D-Tracker"
output="$experiment/result/table3"
summary="$experiment/results/table3_official.csv"

if [[ ${1:-} == --help ]]; then
  printf 'Usage: %s [device pythonlib vod chatapp programming covid]\n' "$0"
  printf 'Run setup_conda.sh first. With no arguments, run all six datasets.\n'
  exit 0
fi
if [[ ! -f "$repo/src/main.py" || ! -f "$repo/src/accuracy.py" ]]; then
  printf 'Run %s/setup_conda.sh to prepare the local D-Tracker checkout.\n' "$experiment" >&2
  exit 1
fi
if ! conda run -n D-tracker python --version >/dev/null 2>&1; then
  printf 'Run %s/setup_conda.sh first.\n' "$experiment" >&2
  exit 1
fi
if (( $# == 0 )); then
  set -- device pythonlib vod chatapp programming covid
fi

export MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p "$output" "$(dirname -- "$summary")"
exec 9>"$output/.lock"
flock -n 9
cd "$repo/src"

write_table() {
  local logs=()
  local log
  for log in "$output"/*-accuracy.log; do
    [[ -f "$log" ]] && logs+=("$log")
  done
  # CS313 result format. Values use the paper's MAE/RMSE × 100 scale.
  awk '
    BEGIN {
      print "dataset,method,horizon,metric,value"
      count = split("D-Tracker DISMO FluxCube PatchTST Autoformer DeepAR LaST CoST", methods)
    }
    FILENAME != "-" {
      dataset = FILENAME
      sub(/^.*\//, "", dataset)
      sub(/-accuracy\.log$/, "", dataset)
      if (/^lf=/) horizon = substr($0, 4)
      if (/^MAE: /) mae[dataset, horizon] = 100 * $2
      if (/^RMSE: /) rmse[dataset, horizon] = 100 * $2
      next
    }
    {
      key = $1 SUBSEP $2
      if (key in mae && key in rmse) {
        printf "%s,D-Tracker (official reproduction),%s,MAE,%.8f\n", $1, $2, mae[key]
        printf "%s,D-Tracker (official reproduction),%s,RMSE,%.8f\n", $1, $2, rmse[key]
      }
      for (i = 1; i <= count; i++) {
        printf "%s,%s (paper),%s,MAE,%s\n", $1, methods[i], $2, $(2 * i + 1)
        printf "%s,%s (paper),%s,RMSE,%s\n", $1, methods[i], $2, $(2 * i + 2)
      }
    }
  ' "${logs[@]}" - > "$summary.tmp" <<'PUBLISHED'
device 13 0.84 1.82 1.08 2.18 3.86 7.2 1.39 3.2 1.21 2.03 2.14 2.99 1.91 4.0 1.63 3.45
device 26 0.90 1.95 1.19 2.45 3.85 7.26 1.54 3.19 1.31 2.13 2.21 3.16 2.07 4.31 1.8 3.79
device 39 0.97 2.18 1.22 2.6 3.97 7.63 1.21 2.76 1.34 2.22 2.37 3.34 2.37 5.83 1.74 3.77
pythonlib 13 0.27 1.42 0.47 1.74 0.86 3.57 0.89 4.26 0.49 1.45 2.01 3.84 0.71 2.54 0.4 2.46
pythonlib 26 0.32 1.54 0.52 1.96 0.93 3.68 0.95 4.17 0.47 1.35 2.01 3.84 0.86 2.8 0.45 2.76
pythonlib 39 0.37 1.78 0.57 2.22 1.09 4.08 0.83 3.33 0.42 1.52 2.01 3.86 0.92 2.99 0.47 3.08
vod 13 0.53 1.58 0.56 1.64 2.83 6.96 0.95 2.17 0.56 1.33 1.77 2.23 2.91 13.26 2.98 14.29
vod 26 0.59 1.83 0.66 1.91 2.83 6.95 0.84 1.82 0.74 1.63 1.88 2.42 2.53 11.42 2.36 11.17
vod 39 0.63 2.02 0.78 2.22 2.79 6.84 1.69 2.57 1.13 2.07 1.98 2.61 1.55 5.5 3.27 15.18
chatapp 13 0.28 0.83 0.47 1.16 1.47 4.06 0.47 0.81 0.84 1.34 1.85 2.35 2.66 13.16 1.76 7.3
chatapp 26 0.34 1.01 0.48 1.21 1.48 4.02 0.74 1.13 0.81 1.43 2.16 3.04 2.34 9.91 2.09 9.11
chatapp 39 0.41 1.24 0.5 1.27 1.47 3.93 0.88 1.53 0.54 1.41 1.93 2.61 2.18 8.59 2.18 7.48
programming 13 0.31 0.97 0.94 2.25 1.38 3.34 0.41 1.47 0.37 0.85 1.98 3.63 0.74 1.94 0.4 1.5
programming 26 0.35 1.14 1.12 2.68 1.42 3.33 0.5 1.97 0.41 0.93 2.03 3.65 0.8 2.13 0.47 1.73
programming 39 0.40 1.32 1.36 3.19 1.51 3.44 0.51 2.5 0.54 1.08 2.01 3.55 0.81 2.13 0.49 1.79
covid 7 0.47 1.40 1.12 2.87 1.95 2.75 1.6 5.55 1.1 2.39 4.6 5.41 2.39 7.91 1.23 7.07
covid 14 0.70 2.42 1.33 3.94 1.97 2.85 2.04 7.64 1.18 2.97 2.3 3.88 2.1 6.78 1.45 8.5
covid 21 0.98 3.65 1.58 5.83 1.98 3.08 2.24 17.3 1.25 3.25 2.61 4.4 1.74 5.71 1.72 9.14
PUBLISHED
  mv -- "$summary.tmp" "$summary"
}

for dataset; do
  case "$dataset" in
    device|pythonlib|vod|chatapp|programming)
      lc=104; lf=39; horizons=13/26/39; season=52; stl=26
      start_date=2010-01-01; first=312; end=636; maxdk=4 ;;
    covid)
      # The bundled COVID tensor has two channels. Rank three crashes upstream.
      lc=56; lf=21; horizons=7/14/21; season=7; stl=7
      start_date=2020-01-01; first=400; end=969; maxdk=2 ;;
    *) printf 'Unknown dataset: %s\n' "$dataset" >&2; exit 2 ;;
  esac

  common=(--dataset "$dataset" --lc "$lc" --stl_period "$stl" --stl 1 --rankupdate 1 --outlier 1)
  fitted="$repo/result/$dataset/lc=$lc/stl=$stl/rankupdate=1/ablation_s=0/ablation_d=0/outlier=1/stl=1"

  if [[ ! -e "$fitted" ]]; then
    conda run -n D-tracker --no-capture-output python \
      -c 'import numpy as np, runpy, sys; np.random.seed(0); sys.argv[0] = "main.py"; runpy.run_path("main.py", run_name="__main__")' \
      "${common[@]}" --lf "$lf" --start_date "$start_date" --end_date 2022-12-31 \
      --seasonal_period "$season" --init 1 --maxdk "$maxdk" --maxdl 4 --maxds 4 \
      2>&1 | tee "$output/$dataset-fit.log"
  elif [[ ! -f "$fitted/log/X.npy" ]]; then
    printf 'Archive the unfinished fit before retrying: %s\n' "$fitted" >&2
    exit 1
  fi

  conda run -n D-tracker --no-capture-output python accuracy.py "${common[@]}" --lf "$horizons" \
    --start_timestep "$first" --end_timestep "$end" | tee "$output/$dataset-accuracy.log"
  write_table
done

printf 'Table 3 comparison: %s\n' "$summary"
