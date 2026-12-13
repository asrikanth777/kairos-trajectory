"""Statistics on existing Monte Carlo samples (no new trajectories): failure probabilities with exact binomial bounds,
re-weighting samples to other input sigmas (importance sampling), and input-driver fits.

Conventions: a failure is a boolean per sample; no-orbit samples are failures of every margin criterion. Inputs are the
fractional perturbations stored by scripts/dispersions_mc.py (independent zero-mean normals, sigma = bound / k).
"""
import numpy as np
from scipy import optimize, stats


def clopper_pearson(k, n, conf=0.95):
    """Exact two-sided binomial interval (lo, hi) for k failures in n trials."""
    a = 1.0 - conf
    lo = 0.0 if k == 0 else float(stats.beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1 - a / 2, k + 1, n - k))
    return lo, hi


def upper_bound(k, n, conf=0.95):
    """Exact one-sided upper bound on the failure probability (k = 0 gives 1 - (1 - conf)^(1/n), about 3/n)."""
    return 1.0 if k == n else float(stats.beta.ppf(conf, k + 1, n - k))


def normal_weights(x, sigma_old, sigma_new, mu_new=0.0):
    """Likelihood ratio N(x; mu_new, sigma_new) / N(x; 0, sigma_old) for samples x drawn from N(0, sigma_old)."""
    x = np.asarray(x, float)
    return stats.norm.pdf(x, mu_new, sigma_new) / stats.norm.pdf(x, 0.0, sigma_old)


def weighted_prob(fail, w):
    """Self-normalised importance-sampling estimate of P(fail) and the effective sample size (sum w)^2 / sum w^2."""
    fail, w = np.asarray(fail, bool), np.asarray(w, float)
    return float(np.sum(w * fail) / np.sum(w)), float(np.sum(w) ** 2 / np.sum(w ** 2))


def bootstrap_ci(fail, w, conf=0.90, n_boot=2000, seed=0):
    """Percentile bootstrap interval of the weighted failure probability (resampling samples with their weights)."""
    fail, w = np.asarray(fail, bool), np.asarray(w, float)
    rng = np.random.default_rng(seed)
    n = len(w)
    est = np.empty(n_boot)
    for b in range(n_boot):
        i = rng.integers(0, n, n)
        est[b] = np.sum(w[i] * fail[i]) / np.sum(w[i])
    a = (1 - conf) / 2
    return float(np.quantile(est, a)), float(np.quantile(est, 1 - a))


def variance_shares(X, y):
    """Linear fit y = b0 + X b (independent inputs). Returns (b, share of var(y) per column = b^2 var(x) / var(y),
    R^2)."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    A = np.column_stack([np.ones(len(y)), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    b = coef[1:]
    resid = y - A @ coef
    r2 = 1.0 - resid.var() / y.var()
    return b, b ** 2 * X.var(axis=0) / y.var(), float(r2)


def logistic_fit(X, fail, l2=1e-3):
    """Logistic regression of failure on the columns of X (lightly L2-regularised so a perfectly separating input
    stays finite). Returns (intercept, coefficients)."""
    X, f = np.asarray(X, float), np.asarray(fail, float)
    A = np.column_stack([np.ones(len(f)), X])

    def nll(c):
        z = A @ c
        return np.sum(np.logaddexp(0.0, z) - f * z) + l2 * np.sum(c[1:] ** 2)

    def grad(c):
        p = 1.0 / (1.0 + np.exp(-(A @ c)))
        g = A.T @ (p - f)
        g[1:] += 2 * l2 * c[1:]
        return g
    c = optimize.minimize(nll, np.zeros(A.shape[1]), jac=grad, method="BFGS").x
    return float(c[0]), c[1:]


def crossing(grid, p, p_target):
    """First grid value where p rises above p_target, interpolated linearly in log10(p) between grid points.
    None if p never exceeds p_target, nan if it already does at the first point (crossing below the grid)."""
    grid, lp = np.asarray(grid, float), np.log10(np.clip(np.asarray(p, float), 1e-15, None))
    above = np.where(lp > np.log10(p_target))[0]
    if not len(above):
        return None
    i = above[0]
    if i == 0:
        return float("nan")
    t = (np.log10(p_target) - lp[i - 1]) / (lp[i] - lp[i - 1])
    return float(grid[i - 1] + t * (grid[i] - grid[i - 1]))


def sigma_crossing(fail, x, sigma_old, sigma_grid, p_target, conf=0.90, n_boot=2000, seed=0):
    """Input sigma at which the re-weighted failure probability reaches p_target (samples x ~ N(0, sigma_old)), with a
    percentile bootstrap interval (resampling the samples, the whole curve re-estimated each time).
    Returns (estimate, lo, hi, fraction of bootstrap curves that crossed inside the grid)."""
    fail, x = np.asarray(fail, float), np.asarray(x, float)
    W = np.array([normal_weights(x, sigma_old, s) for s in sigma_grid])        # (n_grid, n)
    est = crossing(sigma_grid, W @ fail / W.sum(1), p_target)
    rng = np.random.default_rng(seed)
    n, out = len(x), []
    for _ in range(n_boot):
        i = rng.integers(0, n, n)
        Wi = W[:, i]
        out.append(crossing(sigma_grid, Wi @ fail[i] / Wi.sum(1), p_target))
    c = np.array([np.nan if v is None else v for v in out], float)
    ok = np.isfinite(c)
    a = (1 - conf) / 2
    lo, hi = (np.quantile(c[ok], [a, 1 - a]) if ok.any() else (np.nan, np.nan))
    return est, float(lo), float(hi), float(ok.mean())


def required_mean(threshold, sd, p_target):
    """Smallest mean margin with P(margin < threshold) <= p_target for a normal margin of standard deviation sd."""
    return float(threshold + stats.norm.isf(p_target) * sd)
