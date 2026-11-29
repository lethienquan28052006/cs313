"""Simple forecasting baselines evaluated on exactly the same windows as D-Tracker."""
import warnings

import numpy as np


def naive(Xc, lf):
    """Repeat the last observed week."""
    return np.repeat(Xc[-1:], lf, axis=0)


def seasonal_naive(Xhist, lf, period=52):
    """Value of the same week one year earlier (needs >= period weeks of history)."""
    return Xhist[len(Xhist) - period: len(Xhist) - period + lf].copy()


def ets_damped(Xc, lf):
    """Holt's damped-trend exponential smoothing, one model per (keyword, country) series."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    T, k, l = Xc.shape
    out = np.zeros((lf, k, l))
    for i in range(k):
        for j in range(l):
            y = Xc[:, i, j]
            if np.ptp(y) < 1e-9:
                out[:, i, j] = y[-1]
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                try:
                    fit = ExponentialSmoothing(y, trend="add", damped_trend=True,
                                               initialization_method="estimated").fit()
                    out[:, i, j] = fit.forecast(lf)
                except Exception:
                    out[:, i, j] = y[-1]
    return out
