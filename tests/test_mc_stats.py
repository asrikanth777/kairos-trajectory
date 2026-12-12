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
