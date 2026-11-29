#!/usr/bin/env bash
[ -n "${BASH_VERSION:-}" ] || exec bash "$0" "$@"
set -e

experiment=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo="$experiment/D-Tracker"
if [[ ! -e "$repo" ]]; then
  git clone --no-checkout https://github.com/Higashiguchi-Shingo/D-Tracker.git "$repo"
  git -C "$repo" checkout --detach 11c181d7cc279cc51f786bb661be4de9c5029b08
fi

if ! conda run -n D-tracker python --version >/dev/null 2>&1; then
  conda create -n D-tracker -y --override-channels -c defaults \
    python=3.11.13 numpy=1.26.4 blas=1.0=mkl mkl=2023.1.0 pip
fi

conda run -n D-tracker python -m pip install \
  scipy==1.14.1 pandas==2.2.3 matplotlib==3.9.2 seaborn==0.13.2 \
  tensorly==0.9.0 scikit-learn==1.5.2 statsmodels==0.14.4 lmfit==1.3.2 psutil==6.1.0 \
  asteval==1.0.10 uncertainties==3.2.3 dill==0.4.1 patsy==1.0.3 \
  joblib==1.6.0 threadpoolctl==3.8.0 pyparsing==3.2.3 Pillow==11.0.0 \
  python-dateutil==2.9.0.post0 pytz==2023.4 tzdata==2025.2
conda run -n D-tracker python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.5.1+cpu'
conda run -n D-tracker python -m pip check
