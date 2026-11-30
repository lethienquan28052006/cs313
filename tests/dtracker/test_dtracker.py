import numpy as np

from dtracker import DTrackerModel, DTrackerStream, StreamConfig, estimate
from dtracker.mdl import sparsify
from dtracker.ode import flux, simulate
from tests.dtracker.synthetic import make


def test_ode_pure_growth_matches_exponential():
    w0 = np.array([[1.0, 2.0]])
    A = np.array([[0.05, -0.03]])
    out = simulate(w0, A, np.zeros((1, 2, 2)), 20)
    np.testing.assert_allclose(out[-1][0], w0[0] * np.exp(A[0] * 19), rtol=1e-6)


def test_diffusion_flows_from_high_to_low_only():
    D = np.zeros((1, 2, 2))
    D[0, 1, 0] = 0.1  # 0 -> 1
    D[0, 0, 1] = 0.1  # 1 -> 0
    w = np.array([[1.0, 0.0]])
    f = flux(w, D)
    assert f[0, 1, 0] > 0 and f[0, 0, 1] == 0
    out = simulate(w, np.zeros((1, 2)), D, 30)
    # the receiver rises towards the source; the source itself is not drained (Eq. 3)
    assert 0.3 < out[-1, 0, 1] < 1.0 and out[-1, 0, 0] == 1.0


def _groups(W):
    return [frozenset(np.nonzero(np.argmax(W, axis=0) == g)[0]) for g in range(W.shape[0])]


def test_estimate_recovers_groups_and_forecasts():
    X, truth = make(seed=0)
    m = estimate(X[:84], 2, 3, 1, 7)
    assert set(_groups(m.Wloc)) == set(_groups(truth["Wloc"]))
    assert set(_groups(m.Wkey)) == set(_groups(truth["Wkey"]))
    fc = m.forecast(14)
    mae = np.abs(fc - X[84:]).mean()
    naive = np.abs(X[83] - X[84:]).mean()
    assert mae < 0.04 and mae < naive / 3


def test_sparsify_keeps_spike_only():
    rng = np.random.default_rng(0)
    R = 0.01 * rng.standard_normal((50, 3, 4))
    R[10, 1, 2] = 1.0
    Xo = sparsify(R, 50)
    assert Xo[10, 1, 2] == 1.0
    assert np.count_nonzero(Xo) <= 3


def test_serialisation_roundtrip():
    X, _ = make(seed=1)
    m = estimate(X[:84], 2, 3, 1, 7, n_iter=1)
    m2 = DTrackerModel.from_dict(m.to_dict())
    np.testing.assert_allclose(m.predict(98), m2.predict(98))


def test_stream_detects_regime_change():
    X1, _ = make(T=84, seed=2)
    X2, _ = make(T=84, seed=3)
    X2 = X2[:, ::-1, ::-1] * 0.5 + 0.3       # different groups and levels
    X = np.concatenate([X1, X2])
    cfg = StreamConfig(lc=42, lf=7, period=7, dt=14, rank_grid_dk=(2,), rank_grid_dl=(3,),
                       rank_grid_ds=(1,), n_iter=2, rank_update=False)
    st = DTrackerStream(cfg).extend(X)
    switches = [s.t for s in st.steps if s.switched]
    assert any(84 <= t <= 84 + 42 for t in switches)
    assert all(s.forecast.shape == (7, 6, 10) for s in st.steps)


def test_stream_resumes_and_always_forecasts_from_newest_point():
    X, _ = make(T=120, seed=4)
    cfg = StreamConfig(lc=42, lf=7, period=7, dt=14, rank_grid_dk=(2,), rank_grid_dl=(3,),
                       rank_grid_ds=(1,), n_iter=1, rank_update=False)
    s = DTrackerStream(cfg)
    s.extend(X[:100])
    assert s.state.steps[-1].t == 100           # last step pulled to the newest point
    n = len(s.state.steps)
    s.extend(X)                                  # live update: 20 new observations
    assert [r.t for r in s.state.steps[n:]] == [114, 120]


def test_time_scale_matches_fine_integration():
    from dtracker.ode import simulate_scaled
    w0 = np.array([[0.5, 0.1, 0.3]])
    A = np.array([[0.01, -0.005, 0.0]])
    D = np.zeros((1, 3, 3)); D[0, 1, 0] = 0.02
    # one coarse unit = 6 steps: rates per unit are 6x the per-step rates
    fine = simulate(w0, A, D, 61)
    coarse = simulate_scaled(w0, A * 6, D * 6, 61, time_scale=6)
    assert coarse.shape == fine.shape
    np.testing.assert_allclose(coarse, fine, atol=2e-3)


def test_window_time_bounds_match_reference_code():
    from dtracker.model import rate_bounds
    # legacy: one ODE unit per step
    assert rate_bounds(104) == (0.3, 1.0)
    # reference code: the window is t in [0, 1] with a in [-2, 2], d in [0, 1]
    a, d = rate_bounds(104, window_time=True)
    assert np.isclose(a, 2.0 / 103) and np.isclose(d, 1.0 / 103)
    a6, _ = rate_bounds(336, time_scale=6, window_time=True)
    assert np.isclose(a6, 2.0 * 6 / 335)


def test_window_time_keeps_long_forecasts_bounded():
    X, _ = make(seed=1)
    m = estimate(X[:84], 2, 3, 1, 7, n_iter=2, window_time=True)
    a_max = 2.0 / 83
    assert np.abs(m.A).max() <= a_max + 1e-12
    assert (m.D <= 1.0 / 83 + 1e-12).all()
    # latent levels can grow at most e^(a_max * steps) beyond the window
    lat = m.latent(84 + 60)
    growth = lat[-1].max() / max(lat[83].max(), 1e-9)
    assert growth <= np.exp(a_max * 60) * 1.01
    cfg = StreamConfig(lc=84, lf=14, period=7, window_time=True)
    assert cfg.window_time
