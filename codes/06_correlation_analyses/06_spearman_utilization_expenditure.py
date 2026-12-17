##### spearman correlation between utilization and expenditure , 
#### here we analyze brazil, by region and by fed unit
##### woehl

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

##### data prep
#

# file paths
INPUT_PATH = "/content/df_sihsus_brazil_costs_adjusted_2023.xlsx"
RESULTS_PATH = "/content/spearman_utilization_expenditure_results.xlsx"

# loadneeded columns
df = pd.read_excel(
    INPUT_PATH,
    usecols=["UF", "DIAS_PERM", "UTI_MES_TO", "IDADE", "PROC_REA", "VAL_TOT_USD_2023", "VAL_UTI_USD_2023"],
)

print(f"Hospitalizations: {len(df):,}")

# uf to region
REGION_MAP = {
    "AC": "north", "AP": "north", "AM": "north", "PA": "north",
    "RO": "north", "RR": "north", "TO": "north",
    "AL": "northeast", "BA": "northeast", "CE": "northeast",
    "MA": "northeast", "PB": "northeast", "PE": "northeast",
    "PI": "northeast", "RN": "northeast", "SE": "northeast",
    "DF": "midwest", "GO": "midwest", "MT": "midwest",
    "MS": "midwest",
    "ES": "southeast", "MG": "southeast", "RJ": "southeast",
    "SP": "southeast",
    "PR": "south", "RS": "south", "SC": "south",
}

REGION_ORDER = ["north", "northeast", "midwest", "southeast", "south"]

# scopes: brazil, each region and each uf
SCOPES = (
    [("country", "brazil")]
    + [("region", r) for r in REGION_ORDER]
    + [("uf", u) for u in sorted(REGION_MAP)]
)

df["Region"] = df["UF"].map(REGION_MAP)

# remove records without a mapped region
df = df.dropna(subset=["Region"]).copy()

# surgical hospitalization (sigtap group 04 = surgical procedures)
# proc_rea has 10 digits, but the leading zero is lost when stored as a number
proc_group = (
    pd.to_numeric(df["PROC_REA"], errors="coerce")
    .astype("Int64").astype(str).str.zfill(10).str[:2]
)
df["surgical"] = proc_group.eq("04")

# hospitalizations with icu use
icu = df.dropna(subset=["UTI_MES_TO", "VAL_UTI_USD_2023"])
icu = icu[(icu["UTI_MES_TO"] > 0) & (icu["VAL_UTI_USD_2023"] > 0)].copy()

# icu expenditure per icu day
icu["ICU_exp_per_day"] = icu["VAL_UTI_USD_2023"] / icu["UTI_MES_TO"]

print(f"Hospitalizations with ICU use: {len(icu):,}")


##### functions

# spearman correlation with 95% ci (bonett-wright approx. )
def spearman_ci(x, y):
    mask = x.notna() & y.notna()
    x, y = x[mask], y[mask]
    n = len(x)

    if n < 4:
        return n, np.nan, np.nan, np.nan

    rho, _ = spearmanr(x, y)

    se = np.sqrt((1 + rho ** 2 / 2) / (n - 3))
    lo, hi = np.tanh(np.arctanh(rho) + np.array([-1.96, 1.96]) * se)

    return n, rho, lo, hi



def subset(data, scope_type, scope):
    if scope_type == "country":
        return data
    if scope_type == "region":
        return data[data["Region"] == scope]
    return data[data["UF"] == scope]



###
# pairs: (id, x column, x label, data used)
# the icu los pair uses only hospitalizations with iicu use
PAIRS_INDIVIDUAL = [
    ("1", "DIAS_PERM", "LOS (days)", df),
    ("2", "UTI_MES_TO", "ICU LOS (days), hospitalizations with ICU use", icu),
    ("3", "IDADE", "Patient age (years)", df),
]

rows = []

for scope_type, scope in SCOPES:
    for pid, x, xlabel, data in PAIRS_INDIVIDUAL:
        sub = subset(data, scope_type, scope)
        n, rho, lo, hi = spearman_ci(sub[x], sub["VAL_TOT_USD_2023"])

        rows.append({
            "scope_type": scope_type,
            "scope": scope,
            "pair": pid,
            "variable_x": xlabel,
            "variable_y": "Expenditure per hospitalization (USD 2023)",
            "n_hospitalizations": n,
            "spearman_rho": round(rho, 4),
            "ci95_low": round(lo, 4),
            "ci95_high": round(hi, 4),
        })

        print(f"{scope} | pair {pid} ({xlabel}): "
              f"rho = {rho:.3f} [{lo:.3f}, {hi:.3f}] (n = {n:,})")

spearman_individual = pd.DataFrame(rows)

##### uf level, brazil only

# proportion of surgical hospitalizations vs mean expenditure per hospitalization
uf = df.groupby("UF").agg(
    n_hospitalizations=("UF", "size"),
    surgical_n=("surgical", "sum"),
    total_expenditure_usd_2023=("VAL_TOT_USD_2023", "sum"),
).reset_index()

uf["Region"] = uf["UF"].map(REGION_MAP)

uf["surgical_proportion_pct"] = uf["surgical_n"] / uf["n_hospitalizations"] * 100
uf["expenditure_per_hospitalization_usd_2023"] = (
    uf["total_expenditure_usd_2023"] / uf["n_hospitalizations"]
)

n, rho, lo, hi = spearman_ci(
    uf["surgical_proportion_pct"],
    uf["expenditure_per_hospitalization_usd_2023"],
)

spearman_uf = pd.DataFrame([{
    "scope": "brazil",
    "variable_x": "Surgical hospitalizations (%)",
    "variable_y": "Mean expenditure per hospitalization (USD 2023)",
    "n_ufs": n,
    "spearman_rho": round(rho, 4),
    "ci95_low": round(lo, 4),
    "ci95_high": round(hi, 4),
}])

print(f"brazil | uf level: rho = {rho:.3f} [{lo:.3f}, {hi:.3f}] (n = {n} UFs)")

# uf indicators table
uf_table = uf[[
    "UF", "Region", "n_hospitalizations", "surgical_n",
    "surgical_proportion_pct", "total_expenditure_usd_2023",
    "expenditure_per_hospitalization_usd_2023",
]].rename(columns={
    "UF": "uf",
    "Region": "region",
    "n_hospitalizations": "hospitalizations_n",
    "surgical_n": "surgical_hospitalizations_n",
    "expenditure_per_hospitalization_usd_2023": "mean_expenditure_per_hospitalization_usd_2023",
})


##### icu los vs icu expenditure

# herew e use only hospitalizations with icu use
rows = []

for scope_type, scope in SCOPES:
    sub = subset(icu, scope_type, scope)

    n, rho, lo, hi = spearman_ci(sub["UTI_MES_TO"], sub["VAL_UTI_USD_2023"])
    per_day = sub["ICU_exp_per_day"]

    rows.append({
        "scope_type": scope_type,
        "scope": scope,
        "n_hospitalizations_with_icu_use": n,
        "spearman_rho": round(rho, 4),
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
        "mean_icu_los_days": sub["UTI_MES_TO"].mean(),
        "median_icu_los_days": sub["UTI_MES_TO"].median(),
        "mean_icu_expenditure_usd_2023": sub["VAL_UTI_USD_2023"].mean(),
        "median_icu_expenditure_usd_2023": sub["VAL_UTI_USD_2023"].median(),
        "mean_icu_expenditure_per_icu_day_usd_2023": per_day.mean(),
        "median_icu_expenditure_per_icu_day_usd_2023": per_day.median(),
        "q1_icu_expenditure_per_icu_day_usd_2023": per_day.quantile(0.25),
        "q3_icu_expenditure_per_icu_day_usd_2023": per_day.quantile(0.75),
    })

spearman_icu = pd.DataFrame(rows)


##### 



with pd.ExcelWriter(RESULTS_PATH, engine="openpyxl") as writer:

    spearman_individual.to_excel(
        writer,
        sheet_name="spearman_individual",
        index=False
    )

    spearman_uf.to_excel(
        writer,
        sheet_name="spearman_uf",
        index=False
    )

    spearman_icu.to_excel(
        writer,
        sheet_name="spearman_icu",
        index=False
    )

    uf_table.to_excel(
        writer,
        sheet_name="uf_indicators",
        index=False
    )
