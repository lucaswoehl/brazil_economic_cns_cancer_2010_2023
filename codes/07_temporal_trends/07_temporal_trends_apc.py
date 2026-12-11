##### temporal trends, apc, aapc and joinpoint regression, with sensitivity analysis excluding 2020-2021
##### woehl

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import t


##### here the settings

first_year = 2010
last_year = 2023

pandemic_years = [2020, 2021]

n_perm = 4999
min_seg = 3
seed = 2026


##### data preparation

# load datasets

df = pd.read_excel(
    "/content/df_sihsus_brazil_costs_adjusted_2023.xlsx",
    usecols=[
        "UF",
        "DT_SAIDA",
        "VAL_TOT_USD_2023",
        "VAL_UTI_USD_2023",
        "UTI_MES_TO",
        "MORTE"
    ]
)

# resident population estimates by state from ibge (datasus)
population = pd.read_excel("/content/ibge_population.xlsx")


# define macroregions

region_map = {
    "AC": "north", "AP": "north", "AM": "north",
    "PA": "north", "RO": "north", "RR": "north",
    "TO": "north",

    "AL": "northeast", "BA": "northeast",
    "CE": "northeast", "MA": "northeast",
    "PB": "northeast", "PE": "northeast",
    "PI": "northeast", "RN": "northeast",
    "SE": "northeast",

    "DF": "midwest", "GO": "midwest",
    "MT": "midwest", "MS": "midwest",

    "ES": "southeast", "MG": "southeast",
    "RJ": "southeast", "SP": "southeast",

    "PR": "south", "RS": "south", "SC": "south"
}

geographies = [
    "brazil",
    "north",
    "northeast",
    "midwest",
    "southeast",
    "south"
]


# prepare hospitalization data

df["UF"] = df["UF"].astype("string").str.strip()

df["year"] = pd.to_datetime(
    df["DT_SAIDA"],
    errors="coerce"
).dt.year

n_dropped = int(
    (~df["year"].between(first_year, last_year)).sum()
)

print(
    f"rows outside {first_year}-{last_year} "
    f"or with invalid discharge date: {n_dropped}"
)

df = df[
    df["year"].between(first_year, last_year)
].copy()

df["year"] = df["year"].astype(int)

df["region"] = df["UF"].map(region_map)


for col in [
    "VAL_TOT_USD_2023",
    "VAL_UTI_USD_2023",
    "UTI_MES_TO"
]:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )


# icu use is any recorded icu day
# missing icu days are considered no icu use

df["icu"] = (
    df["UTI_MES_TO"].fillna(0) > 0
).astype(int)

df["death"] = (
    df["MORTE"].astype("string").str.strip() == "Sim"
).astype(int)


# prepare population data

population["UF"] = (
    population["UF"].astype("string").str.strip()
)


# keep only the 27 federative units

population = population[
    population["UF"].isin(region_map.keys())
].copy()


year_cols = [
    c for c in population.columns
    if str(c).strip().isdigit()
    and first_year <= int(str(c).strip()) <= last_year
]


# reshape population data

pop = population.melt(
    id_vars="UF",
    value_vars=year_cols,
    var_name="year",
    value_name="population"
)

pop["year"] = pop["year"].astype(int)

pop["population"] = pd.to_numeric(
    pop["population"],
    errors="coerce"
)

pop["region"] = pop["UF"].map(region_map)


# aggregate population by macroregion and brazil

pop_region = (
    pop.groupby(
        ["region", "year"],
        as_index=False
    )["population"]
    .sum()
    .rename(columns={"region": "geography"})
)

pop_brazil = (
    pop.groupby(
        "year",
        as_index=False
    )["population"]
    .sum()
)

pop_brazil["geography"] = "brazil"


pop_all = pd.concat(
    [pop_brazil, pop_region],
    ignore_index=True
)


##### annual outcomes

# annual outcomes for brazil and macroregions

brazil = df.copy()
brazil["geography"] = "brazil"

regional = df.copy()
regional["geography"] = regional["region"]

long = pd.concat(
    [brazil, regional],
    ignore_index=True
)

annual = (
    long.groupby(
        ["geography", "year"],
        as_index=False
    )
    .agg(
        hosp=("year", "size"),

        exp_total=(
            "VAL_TOT_USD_2023",
            lambda x: x.sum(min_count=1)
        ),

        icu_exp=(
            "VAL_UTI_USD_2023",
            lambda x: x.sum(min_count=1)
        ),

        icu_hosp=("icu", "sum"),

        deaths=("death", "sum")
    )
)

annual = annual.merge(
    pop_all,
    on=["geography", "year"],
    how="left",
    validate="many_to_one"
)


# calculate annual indicators

annual["hosp_rate"] = (
    annual["hosp"] / annual["population"] * 100000
)

annual["exp_rate"] = (
    annual["exp_total"] / annual["population"] * 100000
)

annual["exp_mean"] = (
    annual["exp_total"] / annual["hosp"]
)

annual["icu_prop"] = (
    annual["icu_hosp"] / annual["hosp"] * 100
)

annual["icu_exp_rate"] = (
    annual["icu_exp"] / annual["population"] * 100000
)

annual["mortality"] = (
    annual["deaths"] / annual["hosp"] * 100
)


# define annual outcomes

outcomes = [
    "hosp",
    "hosp_rate",
    "exp_total",
    "exp_rate",
    "exp_mean",
    "icu_prop",
    "icu_exp_rate",
    "mortality"
]


##### trend models

# helper functions

def get_xy(data, outcome):

    d = data[
        ["year", outcome]
    ].copy()

    d["year"] = pd.to_numeric(
        d["year"],
        errors="coerce"
    )

    d[outcome] = pd.to_numeric(
        d[outcome],
        errors="coerce"
    )

    d = d.replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    d = d[
        d[outcome] > 0
    ].sort_values("year")

    return (
        d["year"].to_numpy(float),
        np.log(d[outcome].to_numpy(float))
    )


def pct(beta):

    return 100 * (np.exp(beta) - 1)


# design matrix for single-slope and joinpoint models

def design(x, knot=None):

    cols = [
        np.ones(len(x)),
        x
    ]

    if knot is not None:

        cols.append(
            np.maximum(0, x - knot)
        )

    return np.column_stack(cols)


# batch residual sum of squares
# used to vectorize permutation testing

def rss_batch(yy, X):

    coef = yy @ np.linalg.pinv(X).T

    return (
        (yy - coef @ X.T) ** 2
    ).sum(axis=1)


# joinpoint grid search
# at least 3 observations in each segment
# the joinpoint year belongs to both segments

def best_joinpoint(x, y):

    n = len(x)

    best_rss = np.inf
    best_knot = np.nan

    knots = x[
        min_seg - 1:n - min_seg + 1
    ]

    for knot in knots:

        X = design(x, knot)

        current_rss = (
            np.linalg.lstsq(
                X,
                y,
                rcond=None
            )[0]
        )

        current_rss = (
            (y - X @ current_rss) ** 2
        ).sum()

        if current_rss < best_rss:

            best_rss = current_rss
            best_knot = knot

    return best_rss, best_knot


# linear contrast inference
# confidence intervals and p values using the t distribution

def contrast_result(fit, contrast, name):

    contrast = np.asarray(
        contrast,
        dtype=float
    )

    beta = fit.params
    cov = fit.cov_params()

    estimate = float(
        contrast @ beta
    )

    variance = float(
        contrast @ cov @ contrast
    )

    se = np.sqrt(
        max(variance, 0)
    )

    df_resid = int(fit.df_resid)

    critical = t.ppf(
        0.975,
        df_resid
    )

    if se > 0:

        t_stat = estimate / se

        p_value = 2 * t.sf(
            abs(t_stat),
            df_resid
        )

    else:

        p_value = (
            1.0 if estimate == 0 else 0.0
        )

    lower = estimate - critical * se
    upper = estimate + critical * se

    return {
        name: pct(estimate),
        f"{name}_low": pct(lower),
        f"{name}_high": pct(upper),
        f"{name}_p": p_value
    }


# fit apc, joinpoint and aapc models

def fit_trend(x, y):

    n = len(x)

    out = {
        "n": n,
        "model_estimated": False,
        "model_type": None,

        "first_year": np.nan,
        "last_year": np.nan,

        "joinpoint_sig": False,
        "joinpoint_year": np.nan,
        "joinpoint_p": np.nan,

        "apc": np.nan,
        "apc_low": np.nan,
        "apc_high": np.nan,
        "apc_p": np.nan,

        "apc1": np.nan,
        "apc1_low": np.nan,
        "apc1_high": np.nan,
        "apc1_p": np.nan,

        "apc2": np.nan,
        "apc2_low": np.nan,
        "apc2_high": np.nan,
        "apc2_p": np.nan,

        "aapc": np.nan,
        "aapc_low": np.nan,
        "aapc_high": np.nan,
        "aapc_p": np.nan,

        "trend_direction": None
    }

    # minimum of 4 valid observations

    if n < 4:

        return out

    out["first_year"] = float(x[0])
    out["last_year"] = float(x[-1])

    # single-slope log-linear model

    X0 = design(x)

    fit0 = sm.OLS(
        y,
        X0
    ).fit()

    use_joinpoint = False
    best_knot = np.nan

    # permutation test for joinpoint significance

    if n >= 2 * min_seg:

        best_rss, best_knot = best_joinpoint(
            x,
            y
        )

        observed_gain = max(
            0.0,
            fit0.ssr - best_rss
        )

        # candidate joinpoint designs

        knots = x[
            min_seg - 1:n - min_seg + 1
        ]

        designs = [
            design(x, knot)
            for knot in knots
        ]

        # permutation of residuals from the single-slope model

        rng = np.random.default_rng(seed)

        residuals = np.tile(
            fit0.resid,
            (n_perm, 1)
        )

        permuted_y = (
            fit0.fittedvalues
            + rng.permuted(
                residuals,
                axis=1
            )
        )

        # repeat the complete grid search
        # for every permutation

        rss0_perm = rss_batch(
            permuted_y,
            X0
        )

        best_perm = np.min(
            [
                rss_batch(
                    permuted_y,
                    X
                )
                for X in designs
            ],
            axis=0
        )

        gain_perm = (
            rss0_perm - best_perm
        )

        k = int(
            np.sum(
                gain_perm >= observed_gain
            )
        )

        # upper-tail permutation p value

        joinpoint_p = (
            k + 1
        ) / (
            n_perm + 1
        )

        out["joinpoint_p"] = joinpoint_p

        use_joinpoint = (
            joinpoint_p < 0.05
        )

    out["joinpoint_sig"] = use_joinpoint

    # single-slope model
    # apc = aapc when no joinpoint is retained

    if not use_joinpoint:

        out["model_type"] = "single_slope"

        result = contrast_result(
            fit0,
            [0, 1],
            "apc"
        )

        out.update(result)

        # without a joinpoint, aapc equals apc

        out.update({
            "aapc": result["apc"],
            "aapc_low": result["apc_low"],
            "aapc_high": result["apc_high"],
            "aapc_p": result["apc_p"]
        })

    # piecewise log-linear model

    else:

        out["model_type"] = "joinpoint"
        out["joinpoint_year"] = float(best_knot)

        X1 = design(
            x,
            best_knot
        )

        fit1 = sm.OLS(
            y,
            X1
        ).fit()

        # segment 1: beta1

        result1 = contrast_result(
            fit1,
            [0, 1, 0],
            "apc1"
        )

        out.update(result1)

        # segment 2: beta1 + beta2

        result2 = contrast_result(
            fit1,
            [0, 1, 1],
            "apc2"
        )

        out.update(result2)

        # duration-weighted aapc
        # weights use actual calendar years

        w2 = (
            x[-1] - best_knot
        ) / (
            x[-1] - x[0]
        )

        w1 = 1 - w2

        # weighted log-scale slope:
        # w1 * beta1 + w2 * (beta1 + beta2)
        # = beta1 + w2 * beta2

        result_aapc = contrast_result(
            fit1,
            [0, 1, w2],
            "aapc"
        )

        out.update(result_aapc)

    # classify direction based on the aapc confidence interval

    if out["aapc_low"] > 0:

        out["trend_direction"] = "increasing"

    elif out["aapc_high"] < 0:

        out["trend_direction"] = "decreasing"

    else:

        out["trend_direction"] = "no_clear_trend"

    out["model_estimated"] = True

    return out


##### results

# run all models for the main and sensitivity analyses

periods = {
    "main": annual,
    "sensitivity": annual[
        ~annual["year"].isin(pandemic_years)
    ].copy()
}

trend_rows = []

for period, data in periods.items():

    for geo in geographies:

        sub = data[
            data["geography"] == geo
        ]

        for outcome in outcomes:

            x, y = get_xy(
                sub,
                outcome
            )

            result = fit_trend(
                x,
                y
            )

            trend_rows.append({
                "period": period,
                "geography": geo,
                "outcome": outcome,
                **result
            })


trend_results = pd.DataFrame(
    trend_rows
)


# comparison between main and sensitivity analyses

comparison_variables = [
    "n",
    "model_type",
    "apc",
    "apc_low",
    "apc_high",
    "apc_p",
    "apc1",
    "apc1_low",
    "apc1_high",
    "apc1_p",
    "apc2",
    "apc2_low",
    "apc2_high",
    "apc2_p",
    "aapc",
    "aapc_low",
    "aapc_high",
    "aapc_p",
    "joinpoint_sig",
    "joinpoint_year",
    "joinpoint_p",
    "trend_direction"
]

main_results = trend_results[
    trend_results["period"] == "main"
][
    ["geography", "outcome"]
    + comparison_variables
].copy()

sensitivity_results = trend_results[
    trend_results["period"] == "sensitivity"
][
    ["geography", "outcome"]
    + comparison_variables
].copy()

trend_comparison = main_results.merge(
    sensitivity_results,
    on=["geography", "outcome"],
    how="outer",
    suffixes=("_main", "_sensitivity"),
    validate="one_to_one"
)


# data quality

quality = pd.DataFrame({
    "item": [
        "records",
        "missing_total_exp",
        "missing_icu_exp",
        "missing_icu_days"
    ],

    "n": [
        len(df),
        int(df["VAL_TOT_USD_2023"].isna().sum()),
        int(df["VAL_UTI_USD_2023"].isna().sum()),
        int(df["UTI_MES_TO"].isna().sum())
    ]
})


# sort results

geography_order = {
    geo: i
    for i, geo in enumerate(geographies)
}

outcome_order = {
    outcome: i
    for i, outcome in enumerate(outcomes)
}

period_order = {
    "main": 0,
    "sensitivity": 1
}

trend_results["_geo_order"] = (
    trend_results["geography"].map(geography_order)
)

trend_results["_outcome_order"] = (
    trend_results["outcome"].map(outcome_order)
)

trend_results["_period_order"] = (
    trend_results["period"].map(period_order)
)

trend_results = (
    trend_results.sort_values(
        [
            "_period_order",
            "_geo_order",
            "_outcome_order"
        ]
    )
    .drop(
        columns=[
            "_geo_order",
            "_outcome_order",
            "_period_order"
        ]
    )
    .reset_index(drop=True)
)

trend_comparison["_geo_order"] = (
    trend_comparison["geography"].map(geography_order)
)

trend_comparison["_outcome_order"] = (
    trend_comparison["outcome"].map(outcome_order)
)

trend_comparison = (
    trend_comparison.sort_values(
        [
            "_geo_order",
            "_outcome_order"
        ]
    )
    .drop(
        columns=[
            "_geo_order",
            "_outcome_order"
        ]
    )
    .reset_index(drop=True)
)


#########



tables = {
    "data_quality": quality,
    "population_region": pop_all,
    "annual_outcomes": annual,
    "trend_results": trend_results,
    "trend_comparison": trend_comparison
}

output_file = "/content/temporal_trend_results.xlsx"

with pd.ExcelWriter(
    output_file,
    engine="openpyxl"
) as writer:

    for name, table in tables.items():

        table.to_excel(
            writer,
            sheet_name=name,
            index=False
        )





for name, table in tables.items():

    print(name)

    print(
        table.to_string(
            index=False
        )
    )
    print()

