# Model

A discrete-time, annual simulation of household wealth under two tenure modes — **renting** and **owning** — built to compare which strategy builds more wealth over a 30-year horizon, deterministically and under uncertainty.

Code lives in `src/apm348_housing_project/`; experiments and plots in `exploration/trial_sim.ipynb`. See `assumptions.md` for the full parameter list and `sources.md` for the data behind the constants.

## Core abstraction: `Household`

`Household` is the base class. Each year it:

1. Computes net cash flow = income − expenses − annual housing cost (for the *start-of-year* state).
2. Routes the cash flow through `_apply_cash_flow`:
   - **Surplus** → repays outstanding `debt` first, remainder is split across asset classes by `allocation_fn` (e.g. `fixed_allocation(savings=0.5, stocks=0.5)`).
   - **Deficit** → draws down assets via the same allocation (floored at zero per asset); the uncovered shortfall becomes `debt`.
3. Grows income and expenses by their (possibly stochastic) rates.
4. `_advance_year()`: accrues debt interest, applies per-asset returns, then subclass-specific updates.

Wealth is tracked as:

```
total_wealth = sum(assets) + housing_equity − debt
```

`wealth_path(n_years)` returns end-of-year total wealth and records `(total, money, equity)` per year in `wealth_history`, where `money` is the non-housing (liquid) component.

## Tenure modes

### `Renter`

- Annual housing cost = `12 × rent`; rent grows at `rent_growth_rate` each year.
- No equity; all wealth is liquid assets.

### `Owner`

- At t=0 buys a house at `house_value` with `down_payment` (default 20%) financed by a mortgage.
- Upfront costs (down payment + land transfer tax) are deducted from savings; shortfalls become debt.
- Mortgage: standard amortizing loan — monthly payment derived from principal, rate, and term (30y default); `_amortize_year` applies 12 payments per year, interest on beginning balance.
- Annual housing cost = annual mortgage payments (drops to 0 at payoff) + annual utilities + property tax on the *current* house value.
- House value appreciates annually; `equity = house_value − principal_balance` (may go negative if underwater).

## Stochastic layer

`StochasticRenter` / `StochasticOwner` (in `stochastic.py`) subclass the deterministic classes and replace fixed rates with per-year draws:

- **Spec format**: any stochastic parameter takes a frozen `scipy.stats` distribution (`stats.norm`, `stats.t`, `stats.gamma`, `stats.truncnorm`, ...), a constant, a callable `f(rng)`, or `None` for the deterministic fallback.
- `student_t(df, loc, vol)` helper returns a t-distribution rescaled to a target volatility (fat tails for house prices and stocks).
- Mortgage rate is drawn **once at origination**; `variable_rate=True` redraws it annually and recasts the payment (ARM).
- All balance-multiplying rates are floored at −1.0; mortgage rates at 0.
- `seed` gives fully reproducible paths via `np.random.default_rng`.

## Analysis in the notebook

`exploration/trial_sim.ipynb` runs:

- **Deterministic paths** for one renter and one owner (30 years).
- **Monte Carlo cohorts** — 100 seeded stochastic paths each, plotted as median + 10th–90th percentile bands, for both total and non-housing wealth.
- **Sensitivity sweeps** — deterministic final wealth vs. income, house price, mortgage rate, and rent; stochastic median/IQR bands vs. income and house price.
- **Renter-vs-owner metric** — since cohorts share seeds, paths are paired: the fraction of simulations where the renter beats the owner at each year, computed on both total and non-housing wealth.

## Known limitations

- No transaction costs beyond land transfer tax, no selling/refinancing, no maintenance/insurance, no vacancy risk, no income volatility correlation with housing returns.
- Debt is a single interest-bearing balance at the risk-free rate; no credit constraints or default.
- Housing equity is counted at market value (illiquid) — the non-housing metric partly addresses this.
- Parameters in `constants.py` are plausible round numbers, not yet calibrated to the `data/` series (which are cleaned and ready for that).
