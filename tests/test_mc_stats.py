"""Checks of kairos.mc_stats against closed forms."""
import numpy as np
from scipy import stats

from kairos import mc_stats as ms


def test_zero_failure_upper_bound_is_rule_of_three():
    # 0 in n: exact one-sided 95 % bound 1 - 0.05^(1/n), about 3/n
    n = 2000
    assert np.isclose(ms.upper_bound(0, n), 1 - 0.05 ** (1 / n))
    assert abs(ms.upper_bound(0, n) * n - 3.0) < 0.01


def test_clopper_pearson_contains_estimate():
    lo, hi = ms.clopper_pearson(184, 2000)
    assert lo < 184 / 2000 < hi


def test_reweighting_recovers_tail_probability():
    # samples drawn with sigma 1; re-weight to sigma 0.6 and estimate P(x < -1) against the closed form
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, 200_000)
    w = ms.normal_weights(x, 1.0, 0.6)
    p, ess = ms.weighted_prob(x < -1.0, w)
    assert abs(p - stats.norm.cdf(-1 / 0.6)) < 2e-3
    assert ess > 0.5 * len(x)


def test_identity_weights():
    x = np.linspace(-2, 2, 11)
    assert np.allclose(ms.normal_weights(x, 0.5, 0.5), 1.0)


def test_variance_shares_linear_model():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(20_000, 2))
    y = 3 * X[:, 0] + 1 * X[:, 1]
    b, share, r2 = ms.variance_shares(X, y)
    assert np.allclose(b, [3, 1], atol=1e-9) and np.isclose(r2, 1.0)
    assert np.allclose(share, [0.9, 0.1], atol=0.01)


def test_logistic_fit_sign():
    rng = np.random.default_rng(3)
    x = rng.normal(size=5000)
    f = rng.random(5000) < 1 / (1 + np.exp(-(2.0 * x - 1.0)))
    c0, c = ms.logistic_fit(x[:, None], f)
    assert abs(c[0] - 2.0) < 0.3 and abs(c0 + 1.0) < 0.3


def test_crossing_log_interpolation():
    grid = [1.0, 2.0, 3.0]
    p = [1e-4, 1e-2, 1e-1]
    assert np.isclose(ms.crossing(grid, p, 1e-3), 1.5)
    assert ms.crossing(grid, p, 0.5) is None
    assert np.isnan(ms.crossing(grid, p, 1e-5))


def test_sigma_crossing_closed_form():
    # fail = x < -1 with x ~ N(0, 1): P = Phi(-1/s); target 1e-3 is reached at s = 1 / isf(1e-3)
    rng = np.random.default_rng(4)
    x = rng.normal(0, 1, 100_000)
    grid = np.linspace(0.2, 0.5, 31)
    est, lo, hi, frac = ms.sigma_crossing(x < -1.0, x, 1.0, grid, 1e-3, n_boot=100)
    s_true = 1 / stats.norm.isf(1e-3)
    assert abs(est - s_true) < 0.01 and lo <= est <= hi and frac == 1.0


def test_required_mean_three_sigma():
    # 99.865 % one-sided is 3.0 sigma
    assert np.isclose(ms.required_mean(100.0, 77.5, 1 - 0.99865), 100 + 3.0 * 77.5, atol=0.1)
