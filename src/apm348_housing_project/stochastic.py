"""Stochastic variants of the household classes.

Stochastic parameters accept a frozen scipy.stats distribution object
(e.g. ``scipy.stats.norm(loc=0.02, scale=0.01)``,
``scipy.stats.t(df=5, loc=0.02, scale=...)``), a constant number, a
callable ``f(rng) -> float``, or None to fall back to the deterministic
attribute / wealth_path argument.

Rates that multiply a balance (growth rates, rent growth, house
appreciation, asset returns) are floored at -1.0 so a draw cannot make a
balance negative; mortgage rates are floored at 0. Choose distributions
with appropriate support (e.g. gamma/beta/truncnorm) to shape the draws.

For a Student-t shock with target volatility ``vol``, use
``student_t(df, loc, vol)`` below, which rescales ``scale`` so the
distribution's standard deviation equals ``vol``.
"""
import warnings

import numpy as np
from scipy import stats

from apm348_housing_project.household import Owner, Renter


def student_t(df, loc=0.0, vol=1.0):
    """Frozen Student-t distribution with mean `loc` and std dev `vol`.

    scipy's t scale parameter gives variance df/(df-2) * scale^2, so we
    rescale to hit the target volatility. Requires df > 2.
    """
    if df <= 2:
        raise ValueError("t-distribution degrees of freedom must exceed 2")
    return stats.t(df, loc=loc, scale=vol * np.sqrt((df - 2) / df))


def _sample(rng, spec):
    """Draw one value from a spec (None handled by callers)."""
    if callable(spec):
        return float(spec(rng))
    if hasattr(spec, "rvs"):
        return float(spec.rvs(random_state=rng))
    return float(spec)


class _StochasticMixin:
    """Shared stochastic machinery: rng, per-year draws, asset returns."""

    def _init_stochastic(self, rng, income_growth, expenses_growth,
                        asset_return_dists):
        self.rng = rng
        self._income_growth_spec = income_growth
        self._expenses_growth_spec = expenses_growth
        self._asset_return_dists = asset_return_dists or {}

    def _draw(self, spec, default, floor=None):
        if spec is None:
            return default
        value = _sample(self.rng, spec)
        return max(value, floor) if floor is not None else value

    def _year_growth_rates(self, income_growth_rate, expenses_growth_rate):
        ig = self._draw(self._income_growth_spec, income_growth_rate,
                        floor=-1.0)
        eg = self._draw(self._expenses_growth_spec, expenses_growth_rate,
                        floor=-1.0)
        return ig, eg

    def _apply_asset_returns(self):
        """Grow each asset by a drawn or fixed annual return rate."""
        for asset, balance in self.assets.items():
            if asset in self._asset_return_dists:
                spec = self._asset_return_dists[asset]
            elif asset in self.asset_returns:
                spec = self.asset_returns[asset]
            else:
                spec = 0.0
                if asset not in self._missing_return_warned:
                    warnings.warn(
                        f"No return rate defined for asset '{asset}'; "
                        "assuming 0%", stacklevel=2)
                    self._missing_return_warned.add(asset)
            rate = _sample(self.rng, spec)
            self.assets[asset] = balance * (1 + max(rate, -1.0))


class StochasticRenter(_StochasticMixin, Renter):
    """A renter with stochastic rent growth, income/expense growth, and asset returns.

    rent_growth: distribution for the annual rent growth rate. None falls
    back to the deterministic rent_growth_rate attribute.
    income_growth / expenses_growth: distributions drawn each year; None
    falls back to the rates passed to wealth_path.
    asset_return_dists: {asset: spec} overriding asset_returns for
    matching assets, e.g. {"stocks": student_t(5, STOCK_MARKET_RETURN,
    STOCK_RETURN_VOL)}.
    """

    def __init__(self, *args, seed=None, rent_growth=None,
                 income_growth=None, expenses_growth=None,
                 asset_return_dists=None, **kwargs):
        self.rng = np.random.default_rng(seed)
        super().__init__(*args, **kwargs)
        self._init_stochastic(self.rng, income_growth, expenses_growth,
                              asset_return_dists)
        self._rent_growth_spec = rent_growth

    def _rent_growth_rate(self):
        return self._draw(self._rent_growth_spec, self.rent_growth_rate,
                          floor=-1.0)


class StochasticOwner(_StochasticMixin, Owner):
    """A homeowner with stochastic appreciation, mortgage rates, growth, and asset returns.

    house_appreciation: distribution drawn each year for the house
    appreciation rate; None falls back to house_appreciation_rate.
    mortgage_rate: distribution for the annual mortgage rate. Drawn once
    at origination (affecting the derived payment and amortization), and
    redrawn each year when variable_rate=True (payment is recast).
    variable_rate: if True, redraw mortgage_rate annually and recast the
    monthly payment over the remaining term (ARM-style).
    income_growth / expenses_growth / asset_return_dists: as in
    StochasticRenter.
    """

    def __init__(self, *args, seed=None, house_appreciation=None,
                 mortgage_rate=None, variable_rate=False,
                 income_growth=None, expenses_growth=None,
                 asset_return_dists=None, **kwargs):
        self.rng = np.random.default_rng(seed)
        if mortgage_rate is not None:
            drawn_rate = _sample(self.rng, mortgage_rate)
            kwargs["mortgage_interest_rate"] = max(drawn_rate, 0.0)
        super().__init__(*args, **kwargs)
        self._init_stochastic(self.rng, income_growth, expenses_growth,
                              asset_return_dists)
        self._house_appreciation_spec = house_appreciation
        self._mortgage_rate_spec = mortgage_rate if variable_rate else None
        self.variable_rate = variable_rate

    def _house_appreciation_rate(self):
        return self._draw(self._house_appreciation_spec,
                          self.house_appreciation_rate, floor=-1.0)

    def _recast_payment(self):
        """Recompute the monthly payment over the remaining term at the current rate."""
        n = self.payments_remaining
        r = self.monthly_interest_rate
        if n <= 0 or self.principal_balance <= 0:
            self.mortgage_payment = 0.0
        elif r == 0:
            self.mortgage_payment = self.principal_balance / n
        else:
            self.mortgage_payment = (self.principal_balance * r
                                     / (1 - (1 + r) ** -n))

    def _advance_year(self):
        if self.variable_rate and self._mortgage_rate_spec is not None:
            rate = _sample(self.rng, self._mortgage_rate_spec)
            if rate is not None and rate >= 0:
                self.monthly_interest_rate = rate / 12
                self._recast_payment()
        super()._advance_year()
