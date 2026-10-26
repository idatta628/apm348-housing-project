### helper functions for calculating wealth path values


# property tax t = house_val_t(init_house_price, house_appreciation_rate, t)
#  * property_tax_t

def house_val_t(init_house_price, house_appreciation_rate, t):
    """
    Calculate the value of the house at time t.

    Parameters:
    - init_house_price: Initial price of the house
    - house_appreciation_rate: Annual appreciation rate of the house value
    - t: Time in years

    Returns:
    - Value of the house at time t
    """
    return init_house_price * (1 + house_appreciation_rate) ** t

def property_tax(house_value, property_tax_rate):
    """
    Calculate the property tax at time t.

    Parameters:
    - house_value: Value of the house at time t
    - property_tax_rate: Annual property tax rate as a fraction of the house value
    - t: Time in years

    Returns:
    - Property tax at time t
    """
    return house_value * property_tax_rate


def mortgage_payment(principal, annual_interest_rate, years):
    """
    Calculate the monthly mortgage payment.

    Parameters:
    - principal: The loan amount (initial house price minus down payment)
    - annual_interest_rate: Annual interest rate for mortgage calculations
    - years: Number of years for the mortgage

    Returns:
    - Monthly mortgage payment
    """
    monthly_interest_rate = annual_interest_rate / 12
    number_of_payments = years * 12
    if monthly_interest_rate == 0:
        return principal / number_of_payments
    else:
        return ((principal * monthly_interest_rate) /
                 (1 - (1 + monthly_interest_rate) ** -number_of_payments))


def principal(initial_house_price, initial_down_payment):
    """
    Calculate the principal amount for the mortgage.

    Parameters:
    - initial_house_price: Initial price of the house
    - initial_down_payment: Initial down payment as a fraction of the house price

    Returns:
    - Principal amount for the mortgage
    """
    return initial_house_price * (1 - initial_down_payment)


def yearly_net_income_t(income, expenses, income_growth_rate, expenses_growth_rate, t):
    """
    Calculate the yearly net income at time t.

    Parameters:
    - income: Initial household income in dollars (per year)
    - expenses: Initial household expenses in dollars (per year)
    - income_growth_rate: Annual growth rate of the household income
    - expenses_growth_rate: Annual growth rate of household expenses
    - t: Time in years

    Returns:
    - Yearly net income at time t
    """
    income_t = income * (1 + income_growth_rate) ** t
    expenses_t = expenses * (1 + expenses_growth_rate) ** t
    return income_t - expenses_t


def rent_net_income_t(income, expenses, income_growth_rate, expenses_growth_rate, rent, t):
    """
    Calculate the yearly net income for renting at time t.

    Parameters:
    - income: Initial household income in dollars (per year)
    - expenses: Initial household expenses in dollars (per year)
    - income_growth_rate: Annual growth rate of the household income
    - expenses_growth_rate: Annual growth rate of household expenses
    - rent: Monthly rent in dollars
    - t: Time in years

    Returns:
    - Yearly net income for renting at time t
    """
    yearly_rent = rent * 12
    return yearly_net_income_t(income, expenses + yearly_rent,
                                income_growth_rate, expenses_growth_rate, t)


def own_net_income_t(income, expenses, income_growth_rate, expenses_growth_rate,
                      mortgage_payment, utility_costs, property_tax_rate,
                        house_value, t):
    """
    Calculate the yearly net income for owning a house at time t.

    Parameters:
    - income: Initial household income in dollars (per year)
    - expenses: Initial household expenses in dollars (per year)
    - income_growth_rate: Annual growth rate of the household income
    - expenses_growth_rate: Annual growth rate of household expenses
    - mortgage_payment: Monthly mortgage payment
    - utility_costs: Monthly utility costs in dollars
    - property_tax_rate: Annual property tax rate as a fraction of the house value
    - house_value: Value of the house at time t
    - t: Time in years

    Returns:
    - Yearly net income for owning a house at time t
    """
    yearly_mortgage = mortgage_payment * 12
    yearly_utilities = utility_costs * 12
    yearly_property_tax = property_tax(house_value, property_tax_rate)
    
    return yearly_net_income_t(income, 
                               (expenses + yearly_mortgage + yearly_utilities
                                 + yearly_property_tax),
                                income_growth_rate, expenses_growth_rate, t)