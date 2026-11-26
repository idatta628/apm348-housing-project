### Deterministic Parameters

## Non-Housing Financial Parameters
INCOME_GROWTH_RATE = 0.02  # Annual growth rate of the household income
INCOME = 80000  # Initial household income in dollars (per year)
EXPENSES = 50000  # Initial household expenses in dollars (per year)
EXPENSES_GROWTH_RATE = 0.02  # Annual growth rate of household expenses
INITIAL_SAVINGS = 20000  # Initial savings in dollars

## House Rental Costs
RENT = 1500  # Monthly rent in dollars

## House Ownership Costs
INITIAL_HOUSE_PRICE = 300000  # Initial price of the house in dollars
INITIAL_DOWN_PAYMENT = 0.20  # Initial down payment as a fraction of the house price
INTEREST_RATE = 0.05  # Annual interest rate for mortgage calculations
UTILITY_COSTS = 300  # Monthly utility costs in dollars
DEPRECIATION_RATE = 0.01  # Annual depreciation rate of the house value

## Growth Parameters
RISK_FREE_RATE = 0.02  # Risk-free rate for discounting future cash flows
HOUSE_APPRECIATION_RATE = 0.02  # Annual appreciation rate of the house value

## Investment Returns
SAVINGS_ACCOUNT_RATE = 0.01  # Annual return on a savings account
STOCK_MARKET_RETURN = 0.07  # Expected annual return of the stock market

## Taxes
PROPERTY_TAX_RATE = 0.01  # Annual property tax rate as a fraction of the house value
LAND_TRANSFER_TAX_RATE = 0.02  # One-time land transfer tax rate as a fraction of the house price

## Stochastic Parameters
# Volatility (std dev) of annual growth rates, drawn from normal distributions
INCOME_GROWTH_VOL = 0.01  # Std dev of annual income growth around INCOME_GROWTH_RATE
EXPENSES_GROWTH_VOL = 0.01  # Std dev of annual expense growth around EXPENSES_GROWTH_RATE
RENT_GROWTH_RATE = 0.02  # Mean annual rent growth for stochastic renters
RENT_GROWTH_VOL = 0.015  # Std dev of annual rent growth
# House price appreciation: Student-t shocks (fat tails), df must exceed 2
HOUSE_APPRECIATION_VOL = 0.05  # Std dev of annual house appreciation shocks
HOUSE_APPRECIATION_T_DF = 5  # Degrees of freedom for the t-distribution
# Mortgage interest rate drawn once at origination, around INTEREST_RATE
MORTGAGE_RATE_VOL = 0.01  # Std dev of the origination mortgage rate
# Asset return volatility for stochastic asset classes
STOCK_RETURN_VOL = 0.15  # Std dev of annual stock returns around STOCK_MARKET_RETURN
STOCK_RETURN_T_DF = 5  # Degrees of freedom for stock return t-distribution

