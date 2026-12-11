##### oaxaca-blinder decomposition
##### woehl

import os
import re
import warnings
import numpy as np
import pandas as pd
import patsy

warnings.filterwarnings("ignore", category=RuntimeWarning)

##### settings

input_file = "/content/df_sihsus_brazil_costs_adjusted_2023.xlsx"
sheet_name = "Sheet1"
output_dir = "/content"

n_boot = 1000
random_seed = 2026


##### data prep


df = pd.read_excel(input_file, sheet_name=sheet_name)
df.columns = [str(col).strip().lower() for col in df.columns]


date_col = "dt_saida"
cost_col = "val_tot_usd_2023"
age_col = "idade"
sex_col = "sexo"
diagnosis_col = "diag_princ"
procedure_col = "proc_rea"
uf_col = "uf"


df["discharge_date"] = pd.to_datetime(df[date_col], errors="coerce", dayfirst=True)
df["year"] = df["discharge_date"].dt.year

df["reimbursement"] = pd.to_numeric(df[cost_col], errors="coerce")
df["age"] = pd.to_numeric(df[age_col], errors="coerce")

for col in [sex_col, diagnosis_col, procedure_col, uf_col]:
    df[col] = df[col].astype("string").str.strip().str.upper()


# classf sex

def classify_sex(value):
    if pd.isna(value):
        return np.nan
    value = str(value).strip().upper()
    if value in ["M", "MASCULINO", "MALE", "1"]:
        return "male"
    if value in ["F", "FEMININO", "FEMALE", "2"]:
        return "female"
    return np.nan


df["sex"] = df[sex_col].apply(classify_sex)


# classf primary diagnosis

def classify_diagnosis(value):
    if pd.isna(value):
        return np.nan
    value = str(value).strip().upper()
    value = value.replace(".", "").replace(" ", "")

    # group c75.1-c75.3 together
    if value.startswith(("C751", "C752", "C753")):
        return "C75.1-C75.3"
    if value.startswith("C70"):
        return "C70"
    if value.startswith("C71"):
        return "C71"
    if value.startswith("C72"):
        return "C72"
    return np.nan


df["diagnosis"] = df[diagnosis_col].apply(classify_diagnosis)


# classf broad procedure categories

def classify_procedure(value):
    if pd.isna(value):
        return np.nan

    value = str(value).strip().upper()
    value = re.sub(r"\.0$", "", value)
    value = re.sub(r"\D", "", value)

    if not value:
        return np.nan

    first_digit = value[0]

    if first_digit == "2":
        return "diagnostic"
    if first_digit == "3":
        return "clinical"
    if first_digit in ["4", "5"]:
        return "surgical/transplant"
    return np.nan


df["procedure"] = df[procedure_col].apply(classify_procedure)


###

uf_to_region = {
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


def classify_uf(value):
    if pd.isna(value):
        return np.nan
    value = str(value).strip().upper()
    return uf_to_region.get(value, np.nan)


df["macroregion"] = df[uf_col].apply(classify_uf)


# prep  dataset

analysis = df.loc[df["year"].isin([2010, 2017, 2023])].copy()
n_study_years = len(analysis)

#### just to check
analysis = analysis.loc[
    analysis["age"].between(0, 110, inclusive="both")
    & analysis["reimbursement"].gt(0)
].copy()

# complete-case analysis
required = [
    "year", "reimbursement", "age", "sex",
    "diagnosis", "procedure", "macroregion"
]
analysis = analysis.dropna(subset=required).copy()

##
analysis["log_reimbursement"] = np.log(analysis["reimbursement"])

print("Analysis sample")
print(f"Records in 2010, 2017 and 2023: {n_study_years:,}")
print(f"Total records after exclusions: {len(analysis):,}")

for year in [2010, 2017, 2023]:
    subset = analysis.loc[analysis["year"] == year]
    print(
        f"{year}: n = {len(subset):,}; "
        f"arithmetic mean reimbursement = "
        f"USD {subset['reimbursement'].mean():,.2f}; "
        f"mean log reimbursement = "
        f"{subset['log_reimbursement'].mean():.4f}"
    )

analysis.to_excel(
    os.path.join(output_dir, "oaxaca_analysis_dataset.xlsx"),
    sheet_name="analysis_dataset", index=False
)


##### oaxaca-blinder decomposition

# model formula and covariate groups

formula = (
    "log_reimbursement ~ age "
    "+ C(sex) "
    "+ C(diagnosis) "
    "+ C(procedure) "
    "+ C(macroregion)"
)

group_prefixes = {
    "age": ["age"],
    "sex": ["C(sex)"],
    "primary_diagnosis": ["C(diagnosis)"],
    "procedure_category": ["C(procedure)"],
    "macroregion": ["C(macroregion)"]
}


def fit_ols(y, x):
    beta, _, _, _ = np.linalg.lstsq(x, y, rcond=None)
    return beta


def calculate_decomposition(data0, data1):
    # twofold oaxaca-blinder decomposition
    # group 0 = earlier year, group 1 = later year
    # reference coefficients: pooled regression without a year indicator

    combined = pd.concat([data0, data1], ignore_index=True)

    y0 = data0["log_reimbursement"].to_numpy(dtype=float)
    y1 = data1["log_reimbursement"].to_numpy(dtype=float)
    y_pool = combined["log_reimbursement"].to_numpy(dtype=float)

    x_pool_df = patsy.dmatrix(
        formula.split("~", 1)[1], combined, return_type="dataframe"
    )
    design_info = x_pool_df.design_info

    x0_df = patsy.build_design_matrices(
        [design_info], data0, return_type="dataframe"
    )[0]
    x1_df = patsy.build_design_matrices(
        [design_info], data1, return_type="dataframe"
    )[0]

    x0 = np.asarray(x0_df, dtype=float)
    x1 = np.asarray(x1_df, dtype=float)
    x_pool = np.asarray(x_pool_df, dtype=float)

    # rank check, non-identifiable bootstrap replicates are skipped
    rank0 = np.linalg.matrix_rank(x0)
    rank1 = np.linalg.matrix_rank(x1)
    rank_pool = np.linalg.matrix_rank(x_pool)

    if (
        rank0 < x0.shape[1]
        or rank1 < x1.shape[1]
        or rank_pool < x_pool.shape[1]
    ):
        raise ValueError(
            "The design matrix is rank-deficient for this year pair. "
            "At least one categorical level may be absent or perfectly "
            "collinear in one group. "
            f"Ranks: earlier={rank0}/{x0.shape[1]}, "
            f"later={rank1}/{x1.shape[1]}, "
            f"pooled={rank_pool}/{x_pool.shape[1]}."
        )

    beta0 = fit_ols(y0, x0)
    beta1 = fit_ols(y1, x1)
    beta_pool = fit_ols(y_pool, x_pool)

    mean_x0 = x0.mean(axis=0)
    mean_x1 = x1.mean(axis=0)
    mean_y0 = y0.mean()
    mean_y1 = y1.mean()

    # explained , differences in covariate distributions
    explained = (mean_x1 - mean_x0) @ beta_pool

    # unexplained, coefficient differences relative to the pooled reference
    unexplained_later = mean_x1 @ (beta1 - beta_pool)
    unexplained_earlier = mean_x0 @ (beta_pool - beta0)
    unexplained = unexplained_later + unexplained_earlier

    total = mean_y1 - mean_y0

    # explained component by covariate group
    explained_groups = {}

    for group, prefixes in group_prefixes.items():
        indices = [
            i for i, name in enumerate(x_pool_df.columns)
            if any(
                name == prefix or name.startswith(prefix + "[")
                for prefix in prefixes
            )
        ]

        if indices:
            contribution = (
                (mean_x1[indices] - mean_x0[indices]) @ beta_pool[indices]
            )
        else:
            contribution = 0.0

        explained_groups[group] = float(contribution)

    # the intercept contributes zero (its mean is 1 in both groups)
    group_sum = sum(explained_groups.values())

    if not np.isclose(group_sum, explained, atol=1e-7):
        raise ValueError(
            "The sum of group contributions does not match the "
            "explained component. Check model matrix term grouping."
        )

    coefficient_table = pd.DataFrame({
        "term": x_pool_df.columns,
        "beta_earlier": beta0,
        "beta_later": beta1,
        "beta_pooled": beta_pool
    })

    return {
        "n_earlier": len(data0),
        "n_later": len(data1),
        "mean_log_earlier": mean_y0,
        "mean_log_later": mean_y1,
        "total_difference": total,
        "explained_component": explained,
        "unexplained_component": unexplained,
        "unexplained_later_coefficients": unexplained_later,
        "unexplained_earlier_coefficients": unexplained_earlier,
        "geometric_mean_ratio": np.exp(total),
        "explained_groups": explained_groups,
        "coefficients": coefficient_table
    }


# bootstrap CIs

def bootstrap_decomposition(data0, data1, n_boot=1000, seed=2026):
    # resample records with replacement within each year, preserving the
    # original sample size per year, percentile 95% confidence intervals

    local_rng = np.random.default_rng(seed)

    point = calculate_decomposition(data0, data1)

    metric_names = [
        "total_difference",
        "explained_component",
        "unexplained_component",
        "unexplained_later_coefficients",
        "unexplained_earlier_coefficients",
        "geometric_mean_ratio"
    ]

    group_names = list(group_prefixes.keys())

    bootstrap_rows = []
    successful = 0
    attempts = 0
    max_attempts = n_boot * 3

    while successful < n_boot and attempts < max_attempts:
        attempts += 1

        sample0 = data0.iloc[
            local_rng.integers(0, len(data0), size=len(data0))
        ].copy()
        sample1 = data1.iloc[
            local_rng.integers(0, len(data1), size=len(data1))
        ].copy()

        try:
            result = calculate_decomposition(sample0, sample1)

            row = {metric: result[metric] for metric in metric_names}
            for group in group_names:
                row[f"explained_{group}"] = result["explained_groups"][group]

            bootstrap_rows.append(row)
            successful += 1

        except (ValueError, np.linalg.LinAlgError):
            # skip non-identifiable bootstrap replicates
            continue

    boot = pd.DataFrame(bootstrap_rows)

    ci_rows = []
    for metric in boot.columns:
        ci_rows.append({
            "metric": metric,
            "estimate": (
                point[metric]
                if metric in point
                else point["explained_groups"][metric.replace("explained_", "")]
            ),
            "ci_lower": boot[metric].quantile(0.025),
            "ci_upper": boot[metric].quantile(0.975)
        })

    ci = pd.DataFrame(ci_rows)

    return point, boot, ci


##### results

# primary and sensitivity comparisons

comparisons = [
    (2010, 2023, "primary"),
    (2010, 2017, "sensitivity_2010_2017"),
    (2017, 2023, "sensitivity_2017_2023")
]

all_summary = []
all_group_results = []
all_coefficients = []

main_metrics = [
    "total_difference",
    "explained_component",
    "unexplained_component",
    "unexplained_later_coefficients",
    "unexplained_earlier_coefficients",
    "geometric_mean_ratio"
]

for year0, year1, label in comparisons:

    data0 = analysis.loc[analysis["year"] == year0].copy()
    data1 = analysis.loc[analysis["year"] == year1].copy()

    print(f"\nRunning {label}: {year0} vs {year1}")

    point, boot, ci = bootstrap_decomposition(
        data0, data1, n_boot=n_boot, seed=random_seed + year0 + year1
    )

    boot["comparison"] = label
    boot.to_excel(
        os.path.join(output_dir, f"oaxaca_bootstrap_{label}.xlsx"),
        sheet_name="bootstrap", index=False
    )

    for metric in main_metrics:
        row = ci.loc[ci["metric"] == metric].iloc[0].to_dict()
        row.update({
            "comparison": label,
            "earlier_year": year0,
            "later_year": year1,
            "n_earlier": point["n_earlier"],
            "n_later": point["n_later"]
        })
        all_summary.append(row)

    for group, estimate in point["explained_groups"].items():
        ci_row = ci.loc[ci["metric"] == f"explained_{group}"].iloc[0]
        all_group_results.append({
            "comparison": label,
            "earlier_year": year0,
            "later_year": year1,
            "group": group,
            "explained_contribution": estimate,
            "ci_lower": ci_row["ci_lower"],
            "ci_upper": ci_row["ci_upper"],
            "n_earlier": point["n_earlier"],
            "n_later": point["n_later"]
        })

    explained_ci = ci.loc[ci["metric"] == "explained_component"].iloc[0]
    all_group_results.append({
        "comparison": label,
        "earlier_year": year0,
        "later_year": year1,
        "group": "total_explained_component",
        "explained_contribution": point["explained_component"],
        "ci_lower": explained_ci["ci_lower"],
        "ci_upper": explained_ci["ci_upper"],
        "n_earlier": point["n_earlier"],
        "n_later": point["n_later"]
    })

    coef = point["coefficients"].copy()
    coef["comparison"] = label
    coef["earlier_year"] = year0
    coef["later_year"] = year1
    all_coefficients.append(coef)

    print(f"n ({year0}) = {point['n_earlier']:,}")
    print(f"n ({year1}) = {point['n_later']:,}")
    print(f"Total difference: {point['total_difference']:.4f}")
    print(f"Explained: {point['explained_component']:.4f}")
    print(f"Unexplained: {point['unexplained_component']:.4f}")
    print(
        f"Geometric mean reimbursement ratio ({year1}/{year0}): "
        f"{point['geometric_mean_ratio']:.4f}"
    )






##### 


summary_df = pd.DataFrame(all_summary)
group_df = pd.DataFrame(all_group_results)
coefficients_df = (
    pd.concat(all_coefficients, ignore_index=True)
    if all_coefficients else pd.DataFrame()
)

summary_path = os.path.join(output_dir, "oaxaca_blinder_summary_all_comparisons.xlsx")
group_path = os.path.join(output_dir, "oaxaca_blinder_explained_by_group.xlsx")
coefficients_path = os.path.join(output_dir, "oaxaca_blinder_coefficients.xlsx")

summary_df.to_excel(summary_path, sheet_name="summary", index=False)
group_df.to_excel(group_path, sheet_name="explained_by_group", index=False)
coefficients_df.to_excel(coefficients_path, sheet_name="coefficients", index=False)


# prim results

print("\nPrimary comparison: 2010 vs 2023")

primary_summary = summary_df.loc[summary_df["comparison"] == "primary"].copy()
print(
    primary_summary[
        ["metric", "estimate", "ci_lower", "ci_upper", "n_earlier", "n_later"]
    ].to_string(index=False)
)

print("\nDetailed explained component")

primary_groups = group_df.loc[group_df["comparison"] == "primary"].copy()
print(
    primary_groups[
        ["group", "explained_contribution", "ci_lower", "ci_upper"]
    ].to_string(index=False)
)
