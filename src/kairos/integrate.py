"""Fixed-step classical Runge-Kutta 4. One implementation for every phase."""


def rk4(f, t, y, dt):
    """One RK4 step of y' = f(t, y) from t to t + dt."""
    k1 = f(t, y); k2 = f(t + 0.5 * dt, y + 0.5 * dt * k1)
    k3 = f(t + 0.5 * dt, y + 0.5 * dt * k2); k4 = f(t + dt, y + dt * k3)
    return y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
