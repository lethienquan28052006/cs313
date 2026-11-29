"""Minimum Description Length costs (same definitions as the official D-Tracker code).

Total cost  <X; M> = Cost_M(M)  +  Cost_E(X | M)
  Cost_M : bits to describe the non-zero model parameters
           (every non-zero value: log of its index positions + 32 bits for the float)
  Cost_E : bits to encode the reconstruction error with a Gaussian code
           (-log2 p(residual)), i.e. how badly the model explains the data.
A larger model only wins if it reduces Cost_E by more than it adds to Cost_M -> this is
how D-Tracker picks (dk, dl, ds) and decides when a new regime starts, without
user-tuned thresholds ("parameter-free").
"""
import numpy as np
from scipy.stats import norm

FLOAT_COST = 32
# Code gốc chặn xác suất ở 1e-10 trong Cost_E. Khi đó một ô lệch 10σ chỉ tốn ~33 bit < chi phí mã hóa
# một outlier (~42 bit) nên outlier đơn lẻ gần như không bao giờ được chọn. Demo dùng log-density chính xác.
CLIP_PROB = False
TOL = 1e-3


def _nnz(a):
    return int(np.count_nonzero(np.abs(a) > TOL))


def _cost_array(a):
    if a is None or a.size == 0:
        return 0.0
    return _nnz(a) * (sum(np.log(s) for s in a.shape if s > 1) + FLOAT_COST)


def cost_M(model):
    c = _cost_array(model.A) + _cost_array(model.V0) + _cost_array(model.Wkey) + _cost_array(model.Wloc)
    if model.diffusion:
        c += _cost_array(model.D)
    if model.ds > 0:
        St = model.Sp if getattr(model, "periodic", False) else model.Stime   # chỉ mã hóa một chu kỳ
        c += _cost_array(St) + _cost_array(model.Skey) + _cost_array(model.Sloc)
    c += _cost_array(model.Xo)
    return float(c)


def cost_E(X, Y):
    diff = (np.asarray(X) - np.asarray(Y)).ravel()
    sd = diff.std()
    if sd < 1e-12:
        return 0.0
    if CLIP_PROB:   # đúng như code gốc: xác suất bị chặn ở 1e-10 -> mỗi ô tốn tối đa ~33 bit
        prob = norm.pdf(diff, loc=diff.mean(), scale=sd)
        return float(-np.log2(np.maximum(prob, 1e-10)).sum())
    # công thức Gaussian chính xác (paper): với phần dư cực lớn, chi phí tăng theo z², nên MDL
    # mới có thể "mua" một ô outlier (≈ 42 bit/ô) khi ô đó lệch đủ xa
    return float(-norm.logpdf(diff, loc=diff.mean(), scale=sd).sum() / np.log(2))


def cost_DB(models):
    return float(sum(cost_M(m) for m in models))
