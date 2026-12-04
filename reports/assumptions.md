# Assumptions

Explicit assumptions made by the simulation model (`src/apm348_housing_project/`).

## Household

- A household has annual income and annual miscellaneous (non-housing) expenses.
- Income grows at `INCOME_GROWTH_RATE` (2%) per year; expenses at `EXPENSES_GROWTH_RATE` (2%).
- Starting liquid savings are `INITIAL_SAVINGS` ($20,000), held in a "savings" account.
- All surplus cash flow (income − expenses − housing costs) is invested each year according to `allocation_fn` (default: 100% savings; the notebook uses 50/50 savings/stocks).
- Asset balances earn their per-asset annual return (`asset_returns`); savings earn `SAVINGS_ACCOUNT_RATE` (1%).
- Negative cash flows first draw down assets (floored at zero); any uncovered shortfall becomes `debt`, which accrues interest at `debt_interest_rate` (default `RISK_FREE_RATE`, 2%). Surpluses repay debt before being invested.
- Wealth identity: `total_wealth = assets + housing_equity − debt`.

## Renter

- Pays `rent` per month ($1,500), i.e. `rent * 12` per year.
- Rent grows at `rent_growth_rate` per year (deterministic default 0; stochastic mean `RENT_GROWTH_RATE` = 2% with `RENT_GROWTH_VOL` = 1.5%).

## Owner

- Buys a house at `house_value` ($300,000) at time 0.
- Mortgage principal = `house_value * (1 − down_payment)`; `down_payment` defaults to `INITIAL_DOWN_PAYMENT` (20%).
- Upfront purchase costs = down payment + one-time land transfer tax (`LAND_TRANSFER_TAX_RATE` = 2% of price), deducted from savings; any shortfall becomes debt.
- Mortgage is a standard fixed-rate amortizing loan: `mortgage_payment` derived from principal, `INTEREST_RATE` (5%), and `mortgage_years` (30) unless explicitly passed. Interest accrues monthly on the beginning-of-month balance.
- Annual housing cost = 12 × monthly mortgage payment (0 once paid off) + 12 × monthly utilities (`UTILITY_COSTS` = $300) + annual property tax (`PROPERTY_TAX_RATE` = 1% of current house value).
- House value appreciates at `house_appreciation_rate` per year (deterministic default `HOUSE_APPRECIATION_RATE` = 2%).
- Equity = `house_value − principal_balance`; may be negative if the house value falls below the remaining balance.
- No selling, refinancing, maintenance, insurance, or vacancy modeled.

## Stochastic layer (`stochastic.py`)

- Per-year draws use `numpy.random.default_rng(seed)` — fully reproducible per seed.
- Any stochastic parameter accepts a frozen `scipy.stats` distribution (e.g. `stats.norm`, `student_t` helper), a constant, a callable, or `None` (deterministic fallback).
- Income/expense/rent growth: normal draws around the deterministic means with vols `INCOME_GROWTH_VOL`, `EXPENSES_GROWTH_VOL`, `RENT_GROWTH_VOL`.
- House appreciation: `student_t(HOUSE_APPRECIATION_T_DF=5, HOUSE_APPRECIATION_RATE, HOUSE_APPRECIATION_VOL=0.05)` — fat-tailed.
- Mortgage rate: drawn once at origination from a truncated normal around `INTEREST_RATE` (`MORTGAGE_RATE_VOL` = 1%); with `variable_rate=True` it is redrawn annually and the payment recast (ARM-style).
- Stock returns: `student_t(STOCK_RETURN_T_DF=5, STOCK_MARKET_RETURN=0.07, STOCK_RETURN_VOL=0.15)`.
- All rate draws that multiply a balance are floored at −1.0; mortgage rates floored at 0.

## Simulation conventions

- `wealth_path(n_years)` mutates the household; each iteration computes cash flow from start-of-year state, allocates it, grows income/expenses, then advances the year (debt interest, asset returns, rent/appreciation growth, amortization). Returned values are end-of-year wealth.
- Monte Carlo cohorts reuse the same seeds across parameter values (common random numbers) for sensitivity analysis.
