##### gamma and inverse gaussian multivariable expenditure models for the regional disparity hypothesis
##### woehl

import warnings
import numpy as np
import pandas as pd
import patsy
import statsmodels.api as sm
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt

from scipy.stats import chi2, norm
from statsmodels.stats.multitest import multipletests

warnings.filterwarnings("default")

##### settngs

file_path = "/content/df_sihsus_brazil_costs_adjusted_2023.xlsx"
output_path = "/content/gamma_ig_expenditure_analysis_results.xlsx"
plot_path = "/content/gamma_residuals.png"

n_simulations = 1000
random_seed = 2026

df = pd.read_excel(file_path)
df.columns = [str(col).strip().lower() for col in df.columns]
n_original = len(df)

##### data prep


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
regions = ["north", "northeast", "midwest", "southeast", "south"]

# macroregion derived from the state variable
df["uf"] = df["uf"].astype("string").str.strip().str.upper()
df["macroregion"] = df["uf"].map(region_map)
invalid_state = df["uf"].isna() | df["macroregion"].isna()
df["macroregion"] = pd.Categorical(df["macroregion"], categories=regions)

# age, sex, primary diagnosis
df["idade"] = pd.to_numeric(df["idade"], errors="coerce")
for col in ["sexo", "diag_princ"]:
    df[col] = df[col].astype("string").str.strip().replace("", pd.NA)

# discharge year from dt_saida
df["dt_saida"] = pd.to_datetime(df["dt_saida"], errors="coerce")
df["discharge_year"] = df["dt_saida"].dt.year

# here I use again procedure category = first digit of proc_rea
procedure = (
    df["proc_rea"].astype("string").str.strip()
    .str.replace(r"\.0$", "", regex=True).replace("", pd.NA)
)
df["procedure_category"] = procedure.str.zfill(10).str[:2].str.lstrip("0")

# hospital identifier = cnes (7 digits, zero-padded), used only for clustering
cnes = (
    df["cnes"].astype("string").str.strip()
    .str.replace(r"\.0$", "", regex=True)
)
cnes = cnes.mask(cnes.str.lower().isin(["", "nan", "none", "<na>", "nat"]))

# valid cnes = 1 to 7 digits, shorter codes are padded with leading zeros to 7
cnes = cnes.where(cnes.str.fullmatch(r"\d{1,7}", na=False))
cnes = cnes.str.zfill(7)
cnes = cnes.mask(cnes == "0000000")
df["hospital_id"] = cnes

df["val_tot_usd_2023"] = pd.to_numeric(df["val_tot_usd_2023"], errors="coerce")

##### eligibility criteria

positive_expenditure = (
    df["val_tot_usd_2023"].notna()
    & np.isfinite(df["val_tot_usd_2023"])
    & (df["val_tot_usd_2023"] > 0)
)
model_variables = [
    "macroregion", "idade", "sexo", "diag_princ",
    "procedure_category", "discharge_year"
]
complete_covariates = df[model_variables].notna().all(axis=1)
valid_hospital_id = df["hospital_id"].notna()

missingness = pd.DataFrame({
    "variable": [
        "UF / macroregion", "Age", "Sex", "Primary diagnosis",
        "Procedure category", "Discharge year", "Total expenditure",
        "Hospital identifier"
    ],
    "missing_or_invalid_n": [
        int(invalid_state.sum()), int(df["idade"].isna().sum()),
        int(df["sexo"].isna().sum()), int(df["diag_princ"].isna().sum()),
        int(df["procedure_category"].isna().sum()),
        int(df["discharge_year"].isna().sum()),
        int((~positive_expenditure).sum()), int((~valid_hospital_id).sum())
    ]
})
missingness["percent_of_original_sample"] = (
    100 * missingness["missing_or_invalid_n"] / n_original
)

eligible = positive_expenditure & complete_covariates & valid_hospital_id
analysis = df.loc[eligible].copy().reset_index(drop=True)

n_no_expenditure = int((~positive_expenditure).sum())
n_missing_cov = int((positive_expenditure & ~complete_covariates).sum())
n_missing_hosp = int(
    (positive_expenditure & complete_covariates & ~valid_hospital_id).sum()
)

data_flow = pd.DataFrame({
    "step": [
        "Original hospitalizations",
        "Excluded: missing/nonfinite/nonpositive expenditure",
        "Excluded: incomplete covariates among expenditure-eligible records",
        "Excluded: missing hospital identifier among otherwise eligible records",
        "Final analytic sample",
        "Unique hospital clusters in final sample"
    ],
    "n": [
        n_original, n_no_expenditure, n_missing_cov, n_missing_hosp,
        len(analysis), int(analysis["hospital_id"].nunique())
    ]
})

##### models ##

# natural cubic regression spline for age (4 df, centering constraint)

formula = (
    "val_tot_usd_2023 ~ "
    "C(macroregion, Treatment(reference='southeast')) + "
    "cr(idade, df=4, constraints='center') + "
    "C(sexo) + C(diag_princ) + "
    "C(procedure_category) + C(discharge_year)"
)

# gamma and inverse gaussian glms (log link) with hospital-clustered robust covariance

cluster_groups = analysis["hospital_id"].astype("category").cat.codes.to_numpy()
n_clusters = int(pd.Series(cluster_groups).nunique())


def fit_glm(family, name):
    result = smf.glm(
        formula=formula, data=analysis, family=family
    ).fit(
        maxiter=200,
        cov_type="cluster",
        cov_kwds={"groups": cluster_groups, "use_correction": True}
    )
    return result


gamma_result = fit_glm(sm.families.Gamma(link=sm.families.links.Log()), "Gamma")
ig_result = fit_glm(
    sm.families.InverseGaussian(link=sm.families.links.Log()), "inverse Gaussian"
)

gamma_cov = np.asarray(gamma_result.cov_params(), dtype=float)
ig_cov = np.asarray(ig_result.cov_params(), dtype=float)

##### regional comparisons

# expenditure ratios vs southeast (holm-adjusted) and joint wald test


def regional_inference(result, covariance, model_name):
    names = list(result.params.index)
    beta = np.asarray(result.params, dtype=float)
    regional_terms = {}

    for region in regions:
        if region == "southeast":
            continue
        matches = [
            n for n in names
            if n.startswith("C(macroregion") and n.endswith(f"[T.{region}]")
        ]
        regional_terms[region] = matches[0]

    rows = []
    z_975 = norm.ppf(0.975)
    for region, term in regional_terms.items():
        j = names.index(term)
        estimate = beta[j]
        variance = float(covariance[j, j])
        se = np.sqrt(variance)
        z_value = estimate / se
        rows.append({
            "model": model_name,
            "macroregion": region,
            "reference": "southeast",
            "log_expenditure_coefficient": estimate,
            "cluster_robust_se": se,
            "z_statistic": z_value,
            "expenditure_ratio": np.exp(estimate),
            "ci_lower": np.exp(estimate - z_975 * se),
            "ci_upper": np.exp(estimate + z_975 * se),
            "p_value": 2 * norm.sf(abs(z_value))
        })

    regional = pd.DataFrame(rows)
    regional["p_value_holm"] = multipletests(
        regional["p_value"].to_numpy(), method="holm"
    )[1]
    regional["significant_after_holm"] = regional["p_value_holm"] < 0.05

    idx = [names.index(regional_terms[r]) for r in regional_terms]
    beta_region = beta[idx]
    cov_region = covariance[np.ix_(idx, idx)]
    wald = float(beta_region @ np.linalg.pinv(cov_region) @ beta_region)
    overall = pd.DataFrame([{
        "model": model_name,
        "test": "Joint Wald test for macroregion",
        "wald_statistic": wald,
        "degrees_of_freedom": len(idx),
        "p_value": chi2.sf(wald, df=len(idx))
    }])
    return regional, overall


gamma_regional, gamma_wald = regional_inference(gamma_result, gamma_cov, "Gamma")
ig_regional, ig_wald = regional_inference(ig_result, ig_cov, "Inverse Gaussian")

##### standardized mean expenditure

# gamma model, each region assigned to all hospitalizations, ci from 1000 coefficient draws

design_ref = patsy.dmatrix(
    formula.split("~", 1)[1], analysis, return_type="dataframe"
)
design_info = design_ref.design_info
gamma_beta = np.asarray(gamma_result.params, dtype=float)

rng = np.random.default_rng(random_seed)


def make_psd(covariance):
    covariance = (covariance + covariance.T) / 2
    values, vectors = np.linalg.eigh(covariance)
    adjusted = vectors @ np.diag(np.maximum(values, 0)) @ vectors.T
    return (adjusted + adjusted.T) / 2


coefficient_draws = rng.multivariate_normal(
    mean=gamma_beta, cov=make_psd(gamma_cov), size=n_simulations
)

n_obs = len(analysis)
obs_batch = 20000
sim_batch = 10
standardized_rows = []
simulation_means = {}

for region in regions:
    pred_data = analysis.copy()
    pred_data["macroregion"] = pd.Categorical([region] * n_obs, categories=regions)
    x = np.asarray(
        patsy.build_design_matrices([design_info], pred_data, return_type="dataframe")[0],
        dtype=float
    )
    point_mean = float(np.exp(np.clip(x @ gamma_beta, -700, 700)).mean())
    sums = np.zeros(n_simulations, dtype=float)

    for s0 in range(0, n_simulations, sim_batch):
        s1 = min(s0 + sim_batch, n_simulations)
        draws = coefficient_draws[s0:s1].T
        for o0 in range(0, n_obs, obs_batch):
            o1 = min(o0 + obs_batch, n_obs)
            sums[s0:s1] += np.exp(np.clip(x[o0:o1] @ draws, -700, 700)).sum(axis=0)

    sims = sums / n_obs
    simulation_means[region] = sims
    lo, hi = np.percentile(sims, [2.5, 97.5])
    standardized_rows.append({
        "macroregion": region,
        "standardized_mean_expenditure": point_mean,
        "ci_lower": lo, "ci_upper": hi, "n": n_obs
    })

standardized_means = pd.DataFrame(standardized_rows)

point_means = standardized_means.set_index("macroregion")["standardized_mean_expenditure"]
ref_mean = float(point_means["southeast"])
ref_draws = simulation_means["southeast"]
contrast_rows = []
for region in regions:
    if region == "southeast":
        continue
    reg_mean = float(point_means[region])
    d_lo, d_hi = np.percentile(simulation_means[region] - ref_draws, [2.5, 97.5])
    r_lo, r_hi = np.percentile(simulation_means[region] / ref_draws, [2.5, 97.5])
    contrast_rows.append({
        "macroregion": region,
        "reference": "southeast",
        "standardized_mean_expenditure": reg_mean,
        "reference_mean_expenditure": ref_mean,
        "difference": reg_mean - ref_mean,
        "difference_ci_lower": d_lo, "difference_ci_upper": d_hi,
        "ratio": reg_mean / ref_mean,
        "ratio_ci_lower": r_lo, "ratio_ci_upper": r_hi
    })
standardized_contrasts = pd.DataFrame(contrast_rows)



##### here we put the model assessment
##

def model_diagnostics(result, model_name):
    chi_sq = float(result.pearson_chi2)
    return pd.DataFrame([
        {"model": model_name, "metric": "Converged", "value": bool(result.converged)},
        {"model": model_name, "metric": "Observations", "value": int(result.nobs)},
        {"model": model_name, "metric": "Model parameters", "value": len(result.params)},
        {"model": model_name, "metric": "AIC", "value": float(result.aic)},
        {"model": model_name, "metric": "Log-likelihood", "value": float(result.llf)},
        {"model": model_name, "metric": "Deviance", "value": float(result.deviance)},
        {"model": model_name, "metric": "Pearson chi-square", "value": chi_sq},
        {"model": model_name, "metric": "Pearson chi-square / residual df",
         "value": chi_sq / float(result.df_resid)},
        {"model": model_name, "metric": "Estimated dispersion", "value": float(result.scale)}
    ])


diagnostics = pd.concat([
    model_diagnostics(gamma_result, "Gamma"),
    model_diagnostics(ig_result, "Inverse Gaussian")
], ignore_index=True)

# gamma calibration (deciles of fitted values) and residual plot

calibration_data = pd.DataFrame({
    "observed_expenditure": analysis["val_tot_usd_2023"].to_numpy(),
    "predicted_expenditure": np.asarray(gamma_result.fittedvalues, dtype=float),
    "pearson_residual": np.asarray(gamma_result.resid_pearson)
})
calibration_data["fitted_decile"] = pd.qcut(
    calibration_data["predicted_expenditure"], q=10, labels=False, duplicates="drop"
) + 1

calibration = (
    calibration_data.groupby("fitted_decile", observed=True)
    .agg(
        n=("observed_expenditure", "size"),
        observed_mean=("observed_expenditure", "mean"),
        predicted_mean=("predicted_expenditure", "mean"),
        mean_pearson_residual=("pearson_residual", "mean")
    )
    .reset_index()
)

plot_data = calibration_data.sample(
    n=min(20000, len(calibration_data)), random_state=random_seed
)
fig, ax = plt.subplots(figsize=(5, 5))
ax.scatter(plot_data["predicted_expenditure"], plot_data["pearson_residual"],
           s=12, alpha=0.25)
ax.axhline(0, linestyle="--", linewidth=1)
ax.set_xlabel("Predicted expenditure (USD 2023)")
ax.set_ylabel("Pearson residual")
ax.set_title("Pearson residuals versus fitted expenditure")
fig.tight_layout()
fig.savefig(plot_path, dpi=1200, bbox_inches="tight")
plt.show()
plt.close(fig)

# hosp cluster distribution

cluster_sizes = analysis.groupby("hospital_id").size()
cluster_summary = pd.DataFrame([{
    "valid_hospital_clusters": int(cluster_sizes.size),
    "hospitalizations_in_valid_clusters": int(cluster_sizes.sum()),
    "median_cluster_size": float(cluster_sizes.median()),
    "cluster_size_q1": float(cluster_sizes.quantile(0.25)),
    "cluster_size_q3": float(cluster_sizes.quantile(0.75)),
    "minimum_cluster_size": int(cluster_sizes.min()),
    "maximum_cluster_size": int(cluster_sizes.max()),
    "clusters_below_30": int(n_clusters < 30)
}])

cluster_distribution = (
    cluster_sizes.value_counts().sort_index()
    .rename_axis("hospitalizations_per_cluster")
    .reset_index(name="number_of_clusters")
)



######

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    data_flow.to_excel(writer, sheet_name="data_flow", index=False)
    missingness.to_excel(writer, sheet_name="missingness", index=False)
    gamma_regional.to_excel(writer, sheet_name="gamma_comparisons", index=False)
    gamma_wald.to_excel(writer, sheet_name="gamma_wald_test", index=False)
    standardized_means.to_excel(writer, sheet_name="standardized_means", index=False)
    standardized_contrasts.to_excel(writer, sheet_name="standardized_contrasts", index=False)
    ig_regional.to_excel(writer, sheet_name="ig_comparisons", index=False)
    ig_wald.to_excel(writer, sheet_name="ig_wald_test", index=False)
    diagnostics.to_excel(writer, sheet_name="model_diagnostics", index=False)
    calibration.to_excel(writer, sheet_name="gamma_calibration", index=False)
    cluster_summary.to_excel(writer, sheet_name="cluster_summary", index=False)
    cluster_distribution.to_excel(writer, sheet_name="cluster_distribution", index=False)

print(f"Original records: {n_original:,}")
print(f"Analytic sample: {len(analysis):,} hospitalizations")
print(f"Valid hospital clusters: {n_clusters:,}")
print(f"Gamma Wald test P value: {gamma_wald['p_value'].iloc[0]:.6g}")
print(f"Inverse Gaussian Wald test P value: {ig_wald['p_value'].iloc[0]:.6g}")