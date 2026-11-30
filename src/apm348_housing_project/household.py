import warnings
from collections.abc import Callable

from apm348_housing_project import constants
from apm348_housing_project.simulation_utils import (
    mortgage_payment as calc_monthly_mortgage_payment,
    principal as calc_mortgage_principal,
    property_tax,
    yearly_net_income_t,
)


def fixed_allocation(**weights):
    """Return an allocation callable that splits cash flow by fixed weights.

    Example: fixed_allocation(savings=0.5, stocks=0.5) returns a callable
    mapping a cash-flow amount to {"savings": amount/2, "stocks": amount/2}.
    """
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Allocation weights must sum to a positive value")

    def allocate(amount):
        return {asset: amount * weight / total
                for asset, weight in weights.items()}

    return allocate


class Household:
    """A base class for a household in the simulation.

    Income and miscellaneous expenses are annual amounts; subclasses
    document their own housing cost units (e.g. monthly rent).
    """
    income: float
    misc_expenses: float
    equity: float
    assets: dict
    asset_returns: dict
    allocation_fn: Callable

    def __init__(self, init_income, init_expenses, init_savings=0.0,
                 init_equity=0.0, init_assets=None,
                 asset_returns=None, allocation_fn=None,
                 init_debt=0.0,
                 debt_interest_rate=constants.RISK_FREE_RATE):
        self.income = init_income
        self.misc_expenses = init_expenses
        self.equity = init_equity
        self.debt = init_debt
        self.debt_interest_rate = debt_interest_rate
        self.assets = {"savings": init_savings}
        if init_assets:
            self.assets.update(init_assets)
        self.asset_returns = (asset_returns if asset_returns is not None
                              else {"savings": constants.SAVINGS_ACCOUNT_RATE})
        self.allocation_fn = (allocation_fn if allocation_fn is not None
                              else lambda amount: {"savings": amount})
        self._missing_return_warned = set()
        self.wealth_history = []

    @property
    def money(self):
        """Total non-housing wealth held across all asset classes."""
        return sum(self.assets.values())

    def annual_housing_cost(self):
        """Annual cost of housing (rent, mortgage, utilities, taxes, ...)."""
        raise NotImplementedError

    def yearly_net_cash_flow(self, income_growth_rate, expenses_growth_rate):
        """Net cash flow for the current year: income - expenses - housing costs."""
        net_income = yearly_net_income_t(
            self.income, self.misc_expenses,
            income_growth_rate, expenses_growth_rate, 0)
        return net_income - self.annual_housing_cost()

    def _allocate_cash_flow(self, amount):
        """Distribute a cash-flow amount across asset classes via allocation_fn."""
        for asset, value in self.allocation_fn(amount).items():
            self.assets[asset] = self.assets.get(asset, 0.0) + value

    def _apply_cash_flow(self, amount):
        """Route a cash-flow amount through assets and debt.

        Surpluses first repay outstanding debt, then are allocated to
        asset classes. Deficits draw down assets via allocation_fn
        (floored at zero per asset); any uncovered shortfall accrues
        as debt.
        """
        if amount >= 0:
            repay = min(amount, self.debt)
            self.debt -= repay
            self._allocate_cash_flow(amount - repay)
            return
        unmet = 0.0
        for asset, value in self.allocation_fn(amount).items():
            reduction = min(max(-value, 0.0),
                            max(self.assets.get(asset, 0.0), 0.0))
            if asset in self.assets:
                self.assets[asset] -= reduction
            unmet += value + reduction
        self.debt -= unmet

    def _apply_asset_returns(self):
        """Grow each asset balance by its annual return rate."""
        for asset, balance in self.assets.items():
            rate = self.asset_returns.get(asset)
            if rate is None:
                if asset not in self._missing_return_warned:
                    warnings.warn(
                        f"No return rate defined for asset '{asset}'; "
                        "assuming 0%", stacklevel=2)
                    self._missing_return_warned.add(asset)
                rate = 0.0
            self.assets[asset] = balance * (1 + rate)

    def total_wealth(self):
        """Total wealth: assets plus housing equity, minus outstanding debt."""
        return self.money + self.equity - self.debt

    def wealth_path(self, n_years,
                    income_growth_rate=constants.INCOME_GROWTH_RATE,
                    expenses_growth_rate=constants.EXPENSES_GROWTH_RATE):
        """Simulate year-by-year wealth for n_years.

        Mutates the household's state (income, expenses, assets, and
        subclass-specific state such as rent, house value, and mortgage).
        Each iteration computes cash flow from the start-of-year state,
        allocates it, grows income/expenses, then advances the year
        (asset returns, rent growth, house appreciation, amortization).
        Returns a list of end-of-year total wealth values, one per year.
        Also records (total_wealth, money, equity) per year in
        self.wealth_history.
        """
        path = []
        self.wealth_history = []
        for _ in range(n_years):
            ig, eg = self._year_growth_rates(
                income_growth_rate, expenses_growth_rate)
            cash_flow = self.yearly_net_cash_flow(ig, eg)
            self._apply_cash_flow(cash_flow)
            self.income *= (1 + ig)
            self.misc_expenses *= (1 + eg)
            self._advance_year()
            wealth = self.total_wealth()
            path.append(wealth)
            self.wealth_history.append((wealth, self.money, self.equity))
        return path

    def _year_growth_rates(self, income_growth_rate, expenses_growth_rate):
        """Income/expense growth rates to apply this year.

        Hook for stochastic subclasses; returns the inputs unchanged.
        """
        return income_growth_rate, expenses_growth_rate

    def _advance_year(self):
        """Update state by one year: debt interest, asset returns, subclass specifics."""
        self.debt *= (1 + self.debt_interest_rate)
        self._apply_asset_returns()


class Renter(Household):
    """A class representing a renter household.

    Rent is a monthly amount; income and expenses are annual.
    """
    rent: float
    rent_growth_rate: float

    def __init__(self, init_income, init_expenses, init_savings=0.0,
                 rent=constants.RENT, rent_growth_rate=0.0,
                 **household_kwargs):
        super().__init__(init_income, init_expenses, init_savings,
                         **household_kwargs)
        self.rent = rent
        self.rent_growth_rate = rent_growth_rate

    def annual_housing_cost(self):
        return self.rent * 12

    def _rent_growth_rate(self):
        """Rent growth rate to apply this year (hook for stochastic draws)."""
        return self.rent_growth_rate

    def _advance_year(self):
        super()._advance_year()
        self.rent *= (1 + self._rent_growth_rate())


class Owner(Household):
    """A class representing a homeowner household.

    Mortgage payment and utility costs are monthly amounts; income and
    expenses are annual. Equity may be negative if the house value falls
    below the remaining mortgage balance.

    At purchase, the down payment and land transfer tax are deducted from
    savings; savings may go negative, which acts like debt.
    """
    house_value: float
    mortgage_payment: float
    utility_costs: float
    property_tax_rate: float
    principal_balance: float
    monthly_interest_rate: float
    payments_remaining: int
    house_appreciation_rate: float

    def __init__(self, init_income, init_expenses, init_savings=0.0,
                 house_value=constants.INITIAL_HOUSE_PRICE,
                 mortgage_payment=None, utility_costs=constants.UTILITY_COSTS,
                 property_tax_rate=constants.PROPERTY_TAX_RATE,
                 mortgage_principal=None,
                 down_payment=constants.INITIAL_DOWN_PAYMENT,
                 land_transfer_tax_rate=constants.LAND_TRANSFER_TAX_RATE,
                 mortgage_interest_rate=constants.INTEREST_RATE,
                 mortgage_years=30,
                 house_appreciation_rate=constants.HOUSE_APPRECIATION_RATE,
                 **household_kwargs):
        super().__init__(init_income, init_expenses, init_savings,
                         **household_kwargs)
        self.house_value = house_value
        self.utility_costs = utility_costs
        self.property_tax_rate = property_tax_rate
        if mortgage_principal is None:
            mortgage_principal = calc_mortgage_principal(
                house_value, down_payment)
        self.principal_balance = mortgage_principal
        self.monthly_interest_rate = mortgage_interest_rate / 12
        self.payments_remaining = mortgage_years * 12
        if mortgage_payment is None:
            mortgage_payment = (
                calc_monthly_mortgage_payment(
                    self.principal_balance, mortgage_interest_rate,
                    mortgage_years)
                if self.payments_remaining > 0 else 0.0)
        self.mortgage_payment = mortgage_payment
        self.house_appreciation_rate = house_appreciation_rate
        # Upfront purchase costs: down payment plus one-time land transfer tax.
        # Deducted from savings so total wealth doesn't count the equity twice.
        self.purchase_costs = ((house_value - self.principal_balance)
                               + house_value * land_transfer_tax_rate)
        self.assets["savings"] -= self.purchase_costs
        if self.assets["savings"] < 0:
            self.debt += -self.assets["savings"]
            self.assets["savings"] = 0.0
        self.equity = self.house_value - self.principal_balance

    def annual_housing_cost(self):
        mortgage = (self.mortgage_payment * 12
                    if self.payments_remaining > 0 and self.principal_balance > 0
                    else 0.0)
        return (mortgage
                + self.utility_costs * 12
                + property_tax(self.house_value, self.property_tax_rate))

    def _amortize_year(self):
        """Apply one year (12 payments) of mortgage amortization."""
        r = self.monthly_interest_rate
        balance = self.principal_balance
        for _ in range(12):
            if self.payments_remaining <= 0 or balance <= 0:
                break
            interest = balance * r
            principal_paid = self.mortgage_payment - interest
            balance = max(balance - principal_paid, 0.0)
            self.payments_remaining -= 1
        self.principal_balance = balance

    def _house_appreciation_rate(self):
        """House appreciation rate to apply this year (hook for stochastic draws)."""
        return self.house_appreciation_rate

    def _advance_year(self):
        super()._advance_year()
        self.house_value *= (1 + self._house_appreciation_rate())
        self._amortize_year()
        self.equity = self.house_value - self.principal_balance
