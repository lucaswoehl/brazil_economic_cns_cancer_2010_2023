##### inflation adjustment of hospitalization expenditure to dec 2023 brl, conversion to 2023 usd and sensitivity analyses
##### woehl

#### we generated 'df_sihsus_brazil_original.xlsx' with R code (look at codes 01a-c)

import pandas as pd, requests

# file paths
input_path = "/content/df_sihsus_brazil_original.xlsx"
output_path = "/content/df_sihsus_brazil_costs_adjusted_2023.xlsx"
health_csv_path = "/content/STP-20261118182448614.csv" ## STP-20261118182448614.csv is in 'STP_file' folder
sensitivity_path = "/content/df_sihsus_brazil_sensitivity_totals.xlsx"

# direct links to the central bank sgs api
url_ipca = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
            "?formato=json&dataInicial=01/01/2010&dataFinal=31/12/2023")
url_ptax = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"
            "?formato=json&dataInicial=01/01/2023&dataFinal=31/12/2023")

# function to download a series from a sgs link
def download_sgs(url):
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    s = pd.DataFrame(r.json())
    s["date"] = pd.to_datetime(s["data"], dayfirst=True)
    s["value"] = s["valor"].astype(float)
    return s.set_index("date")["value"]

# function to build the price index (dec 2023 = 100) and the adjustment factor from monthly percentage changes
def build_index(monthly_pct):
    index = (1 + monthly_pct / 100).cumprod()  # index_t = index_(t-1) * (1 + pct_t / 100)
    index = index / index.loc["2023-12-01"] * 100  # index_dec2023 = 100
    factor = 100 / index  # index_dec2023 / index_t
    return index, factor

##### price indexes and exchange rates

# ipca monthly variation (sgs 433), jan 2010 to dec 2023 - main analysis
ipca = download_sgs(url_ipca)
ipca_index, adjustment_factor = build_index(ipca)

# ipca health and personal care monthly variation (sgs 1641), read from the csv - sensitivity analysis 1
health = pd.read_csv(health_csv_path, sep=";", encoding="latin-1", skiprows=1, names=["month", "value"], dtype=str)
health = health[health["month"].str.match(r"^\d{2}/\d{4}$", na=False)].copy()
health["date"] = pd.to_datetime(health["month"], format="%m/%Y")
health["value"] = health["value"].str.replace(",", ".").astype(float)
ipca_health = health.set_index("date")["value"].loc["2010-01-01":"2023-12-01"]
ipca_health_index, health_adjustment_factor = build_index(ipca_health)

# 2023 average ptax selling rate (sgs 1), arithmetic mean of business days - main analysis
ptax = download_sgs(url_ptax)
ptax_2023 = ptax.mean()

# december 2023 average ptax selling rate (sgs 1), arithmetic mean of business days - sensitivity analysis 2
ptax_dec_2023 = ptax.loc["2023-12"].mean()

# save the downloaded series for reproducibility
ipca.to_excel("/content/ipca_sgs433_2010_2023.xlsx", header=["monthly_variation_pct"])
ipca_health.to_excel("/content/ipca_health_sgs1641_2010_2023.xlsx", header=["monthly_variation_pct"])
ptax.to_excel("/content/ptax_sgs1_2023.xlsx", header=["ptax_selling_brl_per_usd"])

# summary of the price indexes and exchange rates
print("factor jan 2010:", round(adjustment_factor.loc["2010-01-01"], 4))
print("health factor jan 2010:", round(health_adjustment_factor.loc["2010-01-01"], 4))
print("ptax 2023 average (brl/usd):", round(ptax_2023, 4))
print("ptax december 2023 average (brl/usd):", round(ptax_dec_2023, 4))

##### hospitalization expenditure

# load the original file
df = pd.read_excel(input_path)
print("rows loaded:", len(df))

# discharge date -> reference month (price month = month of discharge)
df["DT_SAIDA"] = pd.to_datetime(df["DT_SAIDA"])
month_start = df["DT_SAIDA"].dt.to_period("M").dt.to_timestamp()
df["year_month"] = df["DT_SAIDA"].dt.strftime("%Y-%m")


df["ipca_index"] = month_start.map(ipca_index)
df["ipca_adjustment_factor_2023"] = month_start.map(adjustment_factor)

# inflation adjustment: original reimbursement * (index_dec2023 / index_t) -> constant dec 2023 brl
for v in ["SH", "SP", "TOT", "UTI"]:
    df[f"VAL_{v}_BRL_2023"] = df[f"VAL_{v}"] * df["ipca_adjustment_factor_2023"]

# currency conversion: adjusted reimbursement / 2023 average ptax -> 2023 usd
for v in ["SH", "SP", "TOT", "UTI"]:
    df[f"VAL_{v}_USD_2023"] = df[f"VAL_{v}_BRL_2023"] / ptax_2023

# summary of the adjusted data
print("discharge range:", df["DT_SAIDA"].min().date(), "to", df["DT_SAIDA"].max().date())
print("nominal total (brl):", round(df["VAL_TOT"].sum(), 2))
print("real total (brl dec 2023):", round(df["VAL_TOT_BRL_2023"].sum(), 2))
print("real total (usd 2023):", round(df["VAL_TOT_USD_2023"].sum(), 2))



new_cols = ["year_month", "ipca_index", "ipca_adjustment_factor_2023",
            "VAL_SH_BRL_2023", "VAL_SP_BRL_2023", "VAL_TOT_BRL_2023", "VAL_UTI_BRL_2023",
            "VAL_SH_USD_2023", "VAL_SP_USD_2023", "VAL_TOT_USD_2023", "VAL_UTI_USD_2023"]
df = df[[c for c in df.columns if c not in new_cols] + new_cols]


df.to_excel(output_path, index=False)

##### sensitivity analyses

# function to compute the totals of one analysis ( monthly deflator factor and exchange rate)
def analysis_totals(name, deflator, factor, rate):
    f = month_start.map(factor)
    row = {"analysis": name, "deflator": deflator, "exchange_rate_brl_per_usd": rate,
           "n_hospitalizations": len(df)}
    for v in ["SH", "SP", "TOT", "UTI"]:
        row[f"VAL_{v}_BRL_2023"] = (df[f"VAL_{v}"] * f).sum()
    for v in ["SH", "SP", "TOT", "UTI"]:
        row[f"VAL_{v}_USD_2023"] = row[f"VAL_{v}_BRL_2023"] / rate
    return row

# main analysis and the two sensitivity analyses
rows = [
    analysis_totals("main", "ipca_sgs433", adjustment_factor, ptax_2023),
    analysis_totals("sensitivity_1_ipca_health", "ipca_health_sgs1641", health_adjustment_factor, ptax_2023),
    analysis_totals("sensitivity_2_ptax_dec_2023", "ipca_sgs433", adjustment_factor, ptax_dec_2023),
]
sensitivity = pd.DataFrame(rows)

# difference of each analysis relative to the main analysis 
main_brl = sensitivity.loc[0, "VAL_TOT_BRL_2023"]
main_usd = sensitivity.loc[0, "VAL_TOT_USD_2023"]
sensitivity["VAL_TOT_BRL_2023_diff_vs_main_pct"] = (sensitivity["VAL_TOT_BRL_2023"] / main_brl - 1) * 100
sensitivity["VAL_TOT_USD_2023_diff_vs_main_pct"] = (sensitivity["VAL_TOT_USD_2023"] / main_usd - 1) * 100

####
sensitivity.to_excel(sensitivity_path, index=False)
print(sensitivity.T)