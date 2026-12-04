# Data Sources

Raw data lives in `data/`; cleaned versions used by `exploration/dataloading.ipynb` are in `data/processed/`.

## Housing market data

- **TRREB historic sales** — `data/TRREB_historic_1980_2025.csv` → `historic_1980_2025_clean.csv`. Toronto Regional Real Estate Board (TRREB) annual home sales and average prices, 1980–2025.
- **TRREB condo transactions** — `data/TRREB_Condo_Transactions_Q3_2026.csv` → `condo_clean.csv`. TRREB Q3 2026 condo sales/price/listing statistics by area (regional totals and zero-sale areas removed).

## Rates and prices

- **Bank of Canada mortgage rates** — `data/Mortage-rate-BankOfCanada.csv` → `mortgage_clean.csv`. "Interest rates charged for new and existing lending by chartered banks — Mortgages", monthly, insured/uninsured × variable/fixed-term columns, from 2013.
- **Statistics Canada CPI** — `data/CPI.csv` → `cpi_clean.csv`. Consumer Price Index, monthly, Canada; All-items and Shelter series (Table 18-10-0004-01).

## Rental market

- **CMHC rental condominium survey** — `data/CMHC_Rental_Condos_2024_2025.csv` → `rental_clean.csv`. Canada Mortgage and Housing Corporation (CMHC) 2-bedroom rental condo rents by CMA, 2024–2025 (Toronto CMA extracted).
- **CMHC condo vs. private rental comparison** — `data/CMHC_Rental_Condo_vs_Private_2025.csv` → `rental_comparison_clean.csv`. CMHC 2025 vacancy rates and 2BR rents for condo vs. private rentals by CMA (Toronto CMA extracted).

## References

- Interest-rate modeling references (kept for future work):
  - <https://dataninjago.com/2025/01/02/coding-towards-cfa-22-simulating-future-interest-rates-path/>
  - <https://en.wikipedia.org/wiki/Hull%E2%80%93White_model>
