##### icu utilization and in-hospital mortality multivariable models for the regional disparity hypothesis
##### woehl

import unicodedata
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

from scipy.stats import chi2, norm
from statsmodels.stats.multitest import multipletests

warnings.filterwarnings("default")


file_path = "/content/df_sihsus_brazil_costs_adjusted_2023.xlsx"
output_path = "/content/icu_and_mortality_multv_analysis_results.xlsx"

df = pd.read_excel(file_path)
df.columns = [str(col).strip().lower() for col in df.columns]
n_original = len(df)
print("original database:", n_original)

## data prep

region_map = {
    "AC": "north", "AP": "north", "AM": "north", "PA": "north",
    "RO": "north", "RR": "north", "TO": "north",
    "AL": "northeast", "BA": "northeast", "CE": "northeast",
    "MA": "northeast", "PB": "northeast", "PE": "northeast",
    "PI": "northeast", "RN": "northeast", "SE": "northeast",
    "DF": "midwest", "GO": "midwest",
    "MT": "midwest", "MS": "midwest",
    "ES": "southeast", "MG": "southeast", "RJ": "southeast", "SP": "southeast",
    "PR": "south", "RS": "south", "SC": "south"
}
region_order = ["north", "northeast", "midwest", "southeast", "south"]  ## I used this just to maintain the pattern of vizualization

df["uf"] = df["uf"].astype("string").str.strip().str.upper()
df["macroregion"] = pd.Categorical(df["uf"].map(region_map), categories=region_order)

# valid hospital clusters (cnes, same cleaning as in our expenditure models)

cnes = (
    df["cnes"].astype("string").str.strip()
    .str.replace(r"\.0$", "", regex=True)
)
cnes = cnes.mask(cnes.str.lower().isin(["", "nan", "none", "<na>", "nat"]))

# valid cnes = 1 to 7 digits, shorter codespadded with leading zeros to 7
cnes = cnes.where(cnes.str.fullmatch(r"\d{1,7}", na=False))
cnes = cnes.str.zfill(7)
cnes = cnes.mask(cnes == "0000000")

hospital_id = cnes
valid_hospital_id = hospital_id.notna()
print("hospitalizations with missing or invalid hospital ID:",
      int((~valid_hospital_id).sum()))

df["hospital_cluster"] = hospital_id
df = df.loc[valid_hospital_id].copy()
print("hospitalizations after hospital ID exclusion:", len(df))
print("number of hospital clusters:", df["hospital_cluster"].nunique())

# explanatory variables

df["age"] = pd.to_numeric(df["idade"], errors="coerce")
df["sex"] = df["sexo"].astype("string").str.strip().replace("", pd.NA).astype("category")
df["primary_diagnosis"] = (
    df["diag_princ"].astype("string").str.strip().replace("", pd.NA).astype("category")
)

### proced category
procedure = (
    df["proc_rea"].astype("string").str.strip()
    .str.replace(r"\.0$", "", regex=True).replace("", pd.NA)
)
df["procedure_category"] = procedure.str.zfill(10).str[:2].str.lstrip("0").astype("category")


df["dt_saida"] = pd.to_datetime(df["dt_saida"], errors="coerce")
df["discharge_year"] = df["dt_saida"].dt.year.astype("Int64").astype("category")

##### models

# common regression formula

formula_base = """
{outcome} ~
C(macroregion, Treatment(reference="southeast"))
+ cr(age, df=4, constraints="center")
+ C(sex)
+ C(primary_diagnosis)
+ C(procedure_category)
+ C(discharge_year)
"""

# logistic model with regional odds ratios, wald test and diagnostics


def fit_logistic_model(data, outcome, model_name):

    print("\n" + model_name)

    required_columns = [
        outcome, "hospital_cluster", "macroregion", "age", "sex",
        "primary_diagnosis", "procedure_category", "discharge_year"
    ]

    # complete-case analytical sample
    analytic = data[required_columns].dropna(subset=required_columns).copy()
    analytic[outcome] = pd.to_numeric(analytic[outcome], errors="coerce")
    analytic = analytic.loc[analytic[outcome].isin([0, 1])].copy()
    analytic[outcome] = analytic[outcome].astype(int)
    analytic["macroregion"] = pd.Categorical(
        analytic["macroregion"], categories=region_order
    )

    print("\nanalytical sample:", len(analytic))
    print("hospital clusters:", analytic["hospital_cluster"].nunique())
    print("\noutcome distribution:")
    print(analytic[outcome].value_counts().sort_index())

    # logistic regression with hospital-clustered robust covariance
    model = smf.glm(
        formula=formula_base.format(outcome=outcome),
        data=analytic,
        family=sm.families.Binomial(link=sm.families.links.Logit())
    ).fit(
        cov_type="cluster",
        cov_kwds={
            "groups": analytic["hospital_cluster"].astype("category").cat.codes.to_numpy(),
            "use_correction": True
        },
        use_t=False
    )

    # regional adjusted odds ratios
    comparison_regions = ["north", "northeast", "midwest", "south"]
    regional_terms = {}
    rows = []
    z_975 = norm.ppf(0.975)

    for region in comparison_regions:
        term = f'C(macroregion, Treatment(reference="southeast"))[T.{region}]'
        regional_terms[region] = term

        beta = model.params[term]
        se = model.bse[term]
        z_value = beta / se
        rows.append({
            "comparison": f"{region} vs southeast",
            "macroregion": region,
            "beta": beta,
            "cluster_robust_se": se,
            "z_value": z_value,
            "odds_ratio": np.exp(beta),
            "ci_95_lower": np.exp(beta - z_975 * se),
            "ci_95_upper": np.exp(beta + z_975 * se),
            "p_value": 2 * norm.sf(abs(z_value))
        })

    regional_table = pd.DataFrame(rows)
    regional_table["p_holm"] = multipletests(
        regional_table["p_value"], method="holm"
    )[1]
    regional_table["significant_holm"] = regional_table["p_holm"] < 0.05
    regional_table["significance"] = np.select(
        [regional_table["p_holm"] < 0.001,
         regional_table["p_holm"] < 0.01,
         regional_table["p_holm"] < 0.05],
        ["***", "**", "*"], default="NS"
    )

    # joint wald test for macroregion (cluster covariance)
    names = list(model.params.index)
    idx = [names.index(regional_terms[r]) for r in comparison_regions]
    beta_region = model.params.iloc[idx].to_numpy()
    cov_region = model.cov_params().iloc[idx, idx].to_numpy()
    wald = float(beta_region.T @ np.linalg.solve(cov_region, beta_region))
    wald_table = pd.DataFrame([{
        "model": model_name,
        "wald_chi2": wald,
        "degrees_of_freedom": len(idx),
        "p_value": chi2.sf(wald, df=len(idx))
    }])

    ##assessment
    pearson = model.pearson_chi2
    diagnostics = pd.DataFrame([{
        "model": model_name,
        "n": len(analytic),
        "hospital_clusters": analytic["hospital_cluster"].nunique(),
        "events": int(analytic[outcome].sum()),
        "non_events": int((analytic[outcome] == 0).sum()),
        "event_percentage": analytic[outcome].mean() * 100,
        "converged": model.converged,
        "aic": model.aic,
        "log_likelihood": model.llf,
        "deviance": model.deviance,
        "pearson_chi2": pearson,
        "pearson_chi2_df": pearson / model.df_resid if model.df_resid > 0 else np.nan
    }])

    # hospital cluster distribution
    cluster_sizes = (
        analytic.groupby("hospital_cluster", observed=True)
        .size().reset_index(name="hospitalizations")
    )
    cluster_summary = pd.DataFrame([{
        "model": model_name,
        "number_of_clusters": len(cluster_sizes),
        "minimum_cluster_size": cluster_sizes["hospitalizations"].min(),
        "median_cluster_size": cluster_sizes["hospitalizations"].median(),
        "mean_cluster_size": cluster_sizes["hospitalizations"].mean(),
        "maximum_cluster_size": cluster_sizes["hospitalizations"].max(),
        "below_30_clusters": len(cluster_sizes) < 30
    }])

    # regional sample distribution
    regional_distribution = (
        analytic.groupby("macroregion", observed=False)
        .agg(hospitalizations=(outcome, "size"),
             events=(outcome, "sum"),
             event_percentage=(outcome, "mean"))
        .reset_index()
    )
    regional_distribution["event_percentage"] *= 100

    print("\nregional adjusted odds ratios:")
    print(regional_table.round(5).to_string(index=False))
    print("\njoint Wald test:")
    print(wald_table.round(6).to_string(index=False))
    print("\nmodel diagnostics:")
    print(diagnostics.round(5).to_string(index=False))
    print("\nhospital cluster distribution:")
    print(cluster_summary.round(3).to_string(index=False))

    return {
        "model": model, "analytic": analytic, "regional": regional_table,
        "wald": wald_table, "diagnostics": diagnostics,
        "cluster_summary": cluster_summary, "cluster_sizes": cluster_sizes,
        "regional_distribution": regional_distribution
    }


##### icu utilization

# uti_mes_to = icu length of stay, 1 if > 0, 0 if = 0, missing or negative excluded

df["icu_los"] = pd.to_numeric(df["uti_mes_to"], errors="coerce")
df["icu_utilization"] = np.nan
valid_icu_los = (
    df["icu_los"].notna() & np.isfinite(df["icu_los"]) & (df["icu_los"] >= 0)
)
df.loc[valid_icu_los, "icu_utilization"] = (
    df.loc[valid_icu_los, "icu_los"] > 0
).astype(int)

icu_results = fit_logistic_model(df, "icu_utilization", "icu utilization")

##### in-hospital mortality

# here we use morte, death: "sim", yes = 1, "não", no = 0 


def normalize_text(value):
    if pd.isna(value):
        return np.nan
    text = unicodedata.normalize("NFKD", str(value).strip())
    return "".join(c for c in text if not unicodedata.combining(c)).upper()


df["in_hospital_mortality"] = df["morte"].apply(normalize_text).map(
    {"SIM": 1, "NAO": 0}
)

mortality_results = fit_logistic_model(
    df, "in_hospital_mortality", "in-hospital mortality"
)



######
#####


sample_sizes = pd.DataFrame({
    "step": [
        "Original hospitalizations",
        "After hospital ID exclusion",
        "ICU utilization model (N)",
        "In-hospital mortality model (N)"
    ],
    "n": [n_original, len(df),
          len(icu_results["analytic"]), len(mortality_results["analytic"])]
})



######

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    for prefix, res in [("icu", icu_results), ("mortality", mortality_results)]:
        res["regional"].to_excel(writer, sheet_name=f"{prefix}_ors", index=False)
        res["wald"].to_excel(writer, sheet_name=f"{prefix}_wald", index=False)
        res["diagnostics"].to_excel(writer, sheet_name=f"{prefix}_diagnostics", index=False)
        res["cluster_summary"].to_excel(writer, sheet_name=f"{prefix}_clusters", index=False)
        res["cluster_sizes"].to_excel(writer, sheet_name=f"{prefix}_cluster_sizes", index=False)
        res["regional_distribution"].to_excel(
            writer, sheet_name=f"{prefix}_regional_distribution", index=False
        )

    pd.concat([
        icu_results["regional"].assign(outcome="icu utilization"),
        mortality_results["regional"].assign(outcome="in-hospital mortality")
    ], ignore_index=True).to_excel(writer, sheet_name="combined_results", index=False)

    pd.concat(
        [icu_results["diagnostics"], mortality_results["diagnostics"]],
        ignore_index=True
    ).to_excel(writer, sheet_name="combined_diagnostics", index=False)

    pd.concat(
        [icu_results["wald"], mortality_results["wald"]], ignore_index=True
    ).to_excel(writer, sheet_name="combined_wald", index=False)

    sample_sizes.to_excel(writer, sheet_name="sample_sizes", index=False)




########
print(sample_sizes.to_string(index=False))
print("\nunique hospital clusters:", df["hospital_cluster"].nunique())
print("ICU clusters:", icu_results["analytic"]["hospital_cluster"].nunique())
print("mortality clusters:", mortality_results["analytic"]["hospital_cluster"].nunique())