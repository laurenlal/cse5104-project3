import calcbench as cb
import os
from dotenv import load_dotenv
import pandas as pd

import calcbench.standardized_numeric as cb_numeric
cb_numeric.pd = pd


#set api connection / credientials
load_dotenv()
username = os.getenv("CALCBENCH_USERNAME") or os.getenv("CALCBENCH_USER")
password = os.getenv("CALCBENCH_PASSWORD")

try:
    cb.set_credentials(username, password)
except Exception as e:
    print(f"Failed to set Calcbench credentials: {e}")

metrics = [
    "ROA",
    "Revenue",
    "CostOfRevenue",
    "SGAExpense",
    "GrossProfit",
    "OperatingIncome",
    "EBITDA",
    "NetIncome",
    "InterestExpense",
    "Assets",
    "CurrentAssets",
    "AccountsReceivable",
    "AccountsPayable",
    "Inventory",
    "ShortTermDebt",
    "LongTermDebt",
    "TotalDebt",
    "OperatingCashFlow",
    "FreeCashFlow",
    "CAPEX",
    "DaysSalesOut",
    "DaysPayablesOut",
    "DaysInventoryHeld",
    "InventoryTurn",
    "CashToCashCycle"
]

years = [
    2021, 2022, 2023, 2024, 2025
    ]

tech_sic_ranges = [
    (3570, 3579),
    (3660, 3669),
    (3670, 3679),
    (3810, 3829),
    (7370, 7379)
]

def is_technology(sic):
    if pd.isna(sic):
        return False

    return any(
        low <= sic <= high
        for low, high in tech_sic_ranges
    )

#get tickers and sic codes
company_data = []

for yr in years:
    raw = cb.standardized(
        metrics=["sic_code"],
        fiscal_year=yr,
        fiscal_period=0
    ).reset_index()

    raw.columns = raw.columns.str.lower()
    raw["fiscal_year"] = yr

    company_data.append(raw)

metadata = pd.concat(
    company_data,
    ignore_index=True
)

#only keep the technology sic codes 
metadata["sic_code"] = pd.to_numeric(
    metadata["value"],
    errors="coerce"
)

tech_metadata = metadata[
    metadata["sic_code"].apply(is_technology)
].copy()

tech_metadata = tech_metadata[
    ["ticker", "cik", "fiscal_year", "sic_code"]
].drop_duplicates()

tech_metadata.head()

#verify progress of what tech companies we have so far 
print(
    "Unique companies:",
    tech_metadata["cik"].nunique()
)

print(
    "Firm-year observations:",
    len(tech_metadata)
)

tech_metadata.groupby("fiscal_year").agg(
    companies=("cik", "nunique")
)



#pull all data
financials = []
for yr in years:

    tickers = (
        tech_metadata.loc[
            tech_metadata["fiscal_year"] == yr,
            "ticker"
        ]
        .dropna()
        .unique()
        .tolist()
    )

    raw = cb.standardized(
        company_identifiers=tickers,
        metrics=metrics,
        fiscal_year=yr,
        fiscal_period=0
    )
    
    raw["fiscal_year"] = yr
    wide = raw.reset_index()


    financials.append(wide)
    wide.to_csv(f"/Users/laurenlal/CSE5140/cse5104-project3/data/raw/raw_financials_{yr}.csv", index=False)

financials_long = pd.concat(
        financials,
        ignore_index=True
    )

#merge back in sic data
financials_long = financials_long.merge(
    tech_metadata[["cik", "fiscal_year", "sic_code"]].drop_duplicates(),
    left_on=["CIK", "fiscal_year"],
    right_on=["cik", "fiscal_year"],
    how="left",
    validate="many_to_one"
).drop(columns=["cik"])

#pivot 
id_cols = ["ticker", "fiscal_year", "CIK"]
df = financials_long.pivot(
    index=id_cols,
    columns="metric",
    values="value"
).reset_index()
df.columns.name = None

df.to_csv("/Users/laurenlal/CSE5140/cse5104-project3/data/data.csv", index=False)   




