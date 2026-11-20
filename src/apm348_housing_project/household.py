from collections.abc import Callable

from apm348_housing_project import constants
from apm348_housing_project.simulation_utils import (
    property_tax,
    yearly_net_income_t,
)


def fixed_allocation(**weights):
    """Return an allocation callable that splits cash flow by fixed weights.

    Example: fixed_allocation(savings=0.5, stocks=0.5) returns a callable
    mapping a cash-flow amount to {"savings": amount/2, "stocks": amount/2}.
    """
    total = sum(weights.values())

    def allocate(amount):
        return {asset: amount * weight / total
                for asset, weight in weights.items()}

    return allocate


class Household:
    """A base class for a household in the simulation."""
    income: float
    misc_expenses: float
    equity: float
    assets: dict
    asset_returns: dict
    allocation_fn: Callable

    def __init__(self, init_income, init_expenses, init_savings=0.0,
                 init_equity=0.0, init_assets=None,
                 asset_returns=None, allocation_fn=None):
        self.income = init_income
        self.misc_expenses = init_expenses
        self.equity = init_equity
        self.assets = {"savings": init_savings}
        if init_assets:
            self.assets.update(init_assets)
        self.asset_returns = (asset_returns if asset_returns is not None
                              else {"savings": constants.SAVINGS_ACCOUNT_RATE})
        self.allocation_fn = (allocation_fn if allocation_fn is not None
                              else lambda amount: {"savings": amount})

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

    def _apply_asset_returns(self):
        """Grow each asset balance by its annual return rate."""
        for asset, balance in self.assets.items():
            self.assets[asset] = balance * (1 + self.asset_returns.get(asset, 0.0))

    def total_wealth(self):
        """Total wealth: investments across asset classes plus housing equity."""
        return self.money + self.equity

    def wealth_path(self, n_years,
                    income_growth_rate=constants.INCOME_GROWTH_RATE,
                    expenses_growth_rate=constants.EXPENSES_GROWTH_RATE):
        """Simulate year-by-year wealth for n_years.

        Mutates the household's state (income, expenses, assets, and
        subclass-specific state such as rent, house value, and mortgage).
        Returns a list of total wealth values, one per year.
        """
        path = []
        for _ in range(n_years):
            cash_flow = self.yearly_net_cash_flow(
                income_growth_rate, expenses_growth_rate)
            self._allocate_cash_flow(cash_flow)
            self.income *= (1 + income_growth_rate)
            self.misc_expenses *= (1 + expenses_growth_rate)
            self._advance_year()
            path.append(self.total_wealth())
        return path

    def _advance_year(self):
        """Update state by one year: asset returns plus subclass specifics."""
        self._apply_asset_returns()


class Renter(Household):
    """A class representing a renter household."""
    rent: float
    rent_growth_rate: float

    def __init__(self, init_income, init_expenses, init_savings, rent,
                 rent_growth_rate=0.0, **household_kwargs):
        super().__init__(init_income, init_expenses, init_savings,
                         **household_kwargs)
        self.rent = rent
        self.rent_growth_rate = rent_growth_rate

    def annual_housing_cost(self):
        return self.rent * 12

    def _advance_year(self):
        super()._advance_year()
        self.rent *= (1 + self.rent_growth_rate)


class Owner(Household):
    """A class representing a homeowner household."""
    house_value: float
    mortgage_payment: float
    utility_costs: float
    property_tax_rate: float
    principal_balance: float
    monthly_interest_rate: float
    payments_remaining: int
    house_appreciation_rate: float

    def __init__(self, init_income, init_expenses, init_savings,
                 house_value, mortgage_payment, utility_costs, property_tax_rate,
                 mortgage_principal=None, mortgage_interest_rate=0.0,
                 mortgage_years=30, house_appreciation_rate=0.0,
                 **household_kwargs):
        super().__init__(init_income, init_expenses, init_savings,
                         **household_kwargs)
        self.house_value = house_value
        self.mortgage_payment = mortgage_payment
        self.utility_costs = utility_costs
        self.property_tax_rate = property_tax_rate
        self.principal_balance = (house_value if mortgage_principal is None
                                  else mortgage_principal)
        self.monthly_interest_rate = mortgage_interest_rate / 12
        self.payments_remaining = mortgage_years * 12
        self.house_appreciation_rate = house_appreciation_rate
        self.equity = self.house_value - self.principal_balance

    def annual_housing_cost(self):
        return (self.mortgage_payment * 12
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

    def _advance_year(self):
        super()._advance_year()
        self.house_value *= (1 + self.house_appreciation_rate)
        self._amortize_year()
        self.equity = self.house_value - self.principal_balance
