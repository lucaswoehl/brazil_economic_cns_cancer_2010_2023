##### economic and healthcare utilization patterns
##### woehl

import pandas as pd

##### data preparation

# load datasets

df = pd.read_excel("/content/df_sihsus_brazil_costs_adjusted_2023.xlsx")
# resident population estimates by state from ibge (datasus)
population = pd.read_excel("/content/ibge_population.xlsx")

# define macroregions, here we use the classical division of macroregions in Brazil 
# Norte, north; Nordeste, northeast; Centro-Oeste, midwest (we prefered this over 'Central-West'); Sudeste, northeast; Sul, south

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

# prepare hospitalization data

df["UF"] = df["UF"].astype("string").str.strip()

df["year"] = pd.to_datetime(
    df["DT_SAIDA"],
    errors="coerce"
).dt.year

# discharges outside 2010-2023 or with invalid date are excluded, although I have excluded them by hand as well looking at the admission date
# but better to run this again to check because SIH/SUS may have admissions registered in 2010 that happened/finished in final 2009 for example, 

n_dropped = int((~df["year"].between(2010, 2023)).sum())
print(f"rows outside 2010-2023 or with invalid discharge date: {n_dropped}")

df = df.loc[
    df["year"].between(2010, 2023)
].copy()

df["region"] = df["UF"].map(region_map)

# hospitalization indicators

numeric_columns = [
    "UTI_MES_TO",
    "DIAS_PERM",
    "VAL_TOT_USD_2023",
    "VAL_SP_USD_2023",
    "VAL_SH_USD_2023",
    "VAL_UTI_USD_2023"
]

for column in numeric_columns:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

df["icu_use"] = (
    df["UTI_MES_TO"] > 0
).astype(int)

df["icu_los"] = df["UTI_MES_TO"].where(
    df["UTI_MES_TO"] > 0
)

df["death"] = (
    df["MORTE"] == "Sim"
).astype(int)

# prepare population denominators

population["UF"] = (
    population["UF"].astype("string").str.strip()
)

# keep only the 27 federative units (drops the total row)

population = population[
    population["UF"].isin(region_map.keys())
].copy()

year_columns = [
    column for column in population.columns
    if str(column).strip().isdigit()
    and 2010 <= int(str(column).strip()) <= 2023
]

population_long = population.melt(
    id_vars="UF",
    value_vars=year_columns,
    var_name="year",
    value_name="population"
)

population_long["year"] = population_long["year"].astype(int)

population_long["population"] = pd.to_numeric(
    population_long["population"],
    errors="coerce"
)

population_long["region"] = (
    population_long["UF"].map(region_map)
)

# prepare geographical datasets

state_data = df.assign(
    geography=df["UF"]
)

region_data = df.assign(
    geography=df["region"]
)

brazil_data = df.assign(
    geography="brazil"
)

# prepare geographical population denominators

state_population = population_long.assign(
    geography=population_long["UF"]
)[["geography", "year", "population"]]

region_population = (
    population_long
    .assign(geography=population_long["region"])
    .groupby(
        ["geography", "year"],
        as_index=False
    )["population"].sum()
)

brazil_population = (
    population_long
    .groupby("year", as_index=False)["population"]
    .sum()
    .assign(geography="brazil")
)

##### indicators

# calculate descriptive indicators

def summarize_data(data, group_columns):

    summary = (
        data.groupby(group_columns)
        .agg(
            hospitalizations=("UF", "size"),

            total_expenditure=(
                "VAL_TOT_USD_2023",
                lambda x: x.sum(min_count=1)
            ),

            professional_expenditure=(
                "VAL_SP_USD_2023",
                lambda x: x.sum(min_count=1)
            ),

            hospital_expenditure=(
                "VAL_SH_USD_2023",
                lambda x: x.sum(min_count=1)
            ),

            icu_expenditure=(
                "VAL_UTI_USD_2023",
                lambda x: x.sum(min_count=1)
            ),

            icu_admissions=("icu_use", "sum"),

            deaths=("death", "sum"),

            median_los=("DIAS_PERM", "median"),

            los_q1=(
                "DIAS_PERM",
                lambda x: x.quantile(0.25)
            ),

            los_q3=(
                "DIAS_PERM",
                lambda x: x.quantile(0.75)
            ),

            median_icu_los=("icu_los", "median"),

            icu_los_q1=(
                "icu_los",
                lambda x: x.quantile(0.25)
            ),

            icu_los_q3=(
                "icu_los",
                lambda x: x.quantile(0.75)
            )
        )
        .reset_index()
    )

    summary["los_iqr"] = (
        summary["los_q3"] - summary["los_q1"]
    )

    summary["icu_los_iqr"] = (
        summary["icu_los_q3"] - summary["icu_los_q1"]
    )

    return summary

# calculate rates and proportions

def calculate_indicators(data):

    data["hospitalization_rate"] = (
        data["hospitalizations"]
        / data["person_years"] * 100000
    )

    data["total_expenditure_rate"] = (
        data["total_expenditure"]
        / data["person_years"] * 100000
    )

    data["professional_expenditure_rate"] = (
        data["professional_expenditure"]
        / data["person_years"] * 100000
    )

    data["hospital_expenditure_rate"] = (
        data["hospital_expenditure"]
        / data["person_years"] * 100000
    )

    data["mean_expenditure"] = (
        data["total_expenditure"]
        / data["hospitalizations"]
    )

    data["icu_proportion"] = (
        data["icu_admissions"]
        / data["hospitalizations"] * 100
    )

    data["icu_expenditure_rate"] = (
        data["icu_expenditure"]
        / data["person_years"] * 100000
    )

    data["icu_expenditure_proportion"] = (
        data["icu_expenditure"]
        / data["total_expenditure"] * 100
    )

    data["in_hospital_mortality_rate"] = (
        data["deaths"]
        / data["hospitalizations"] * 100
    )

    return data

# build annual and full-period results

def build_results(data, population_data, annual=True):

    if annual:

        group_columns = ["geography", "year"]

        summary = summarize_data(
            data,
            group_columns
        )

        results = population_data.merge(
            summary,
            on=group_columns,
            how="left"
        )

    else:

        group_columns = ["geography"]

        summary = summarize_data(
            data,
            group_columns
        )

        period_population = (
            population_data
            .groupby("geography", as_index=False)["population"]
            .sum()
        )

        results = period_population.merge(
            summary,
            on="geography",
            how="left"
        )

    # handle geographical units without hospitalizations

    count_columns = [
        "hospitalizations",
        "icu_admissions",
        "deaths"
    ]

    for column in count_columns:
        results[column] = results[column].fillna(0)

    expenditure_columns = [
        "total_expenditure",
        "professional_expenditure",
        "hospital_expenditure",
        "icu_expenditure"
    ]

    for column in expenditure_columns:
        results.loc[
            results["hospitalizations"] == 0,
            column
        ] = 0

    results = results.rename(
        columns={"population": "person_years"}
    )

    # calculate rates and proportions

    results = calculate_indicators(results)

    return results

##### results by geography

# calculate brazil results

brazil_annual = build_results(
    brazil_data,
    brazil_population,
    annual=True
)

brazil_total = build_results(
    brazil_data,
    brazil_population,
    annual=False
)

# calculate macroregion results

regions_annual = build_results(
    region_data,
    region_population,
    annual=True
)

regions_total = build_results(
    region_data,
    region_population,
    annual=False
)

# calculate state results

states_annual = build_results(
    state_data,
    state_population,
    annual=True
)

states_total = build_results(
    state_data,
    state_population,
    annual=False
)

# rename final columns

column_names = {
    "deaths": "in_hospital_deaths"
}

for table in [
    brazil_annual,
    brazil_total,
    regions_annual,
    regions_total,
    states_annual,
    states_total
]:

    table.rename(
        columns=column_names,
        inplace=True
    )

# define final outcome columns

outcomes = [
    "hospitalizations",
    "hospitalization_rate",
    "total_expenditure",
    "professional_expenditure",
    "hospital_expenditure",
    "total_expenditure_rate",
    "professional_expenditure_rate",
    "hospital_expenditure_rate",
    "mean_expenditure",
    "icu_admissions",
    "icu_proportion",
    "icu_expenditure",
    "icu_expenditure_rate",
    "icu_expenditure_proportion",
    "in_hospital_deaths",
    "in_hospital_mortality_rate",
    "median_los",
    "los_q1",
    "los_q3",
    "los_iqr",
    "median_icu_los",
    "icu_los_q1",
    "icu_los_q3",
    "icu_los_iqr"
]

# organize final tables

brazil_total = brazil_total[
    ["geography", "person_years"] + outcomes
]

brazil_annual = brazil_annual[
    ["geography", "year", "person_years"] + outcomes
].sort_values("year")

regions_total = regions_total[
    ["geography", "person_years"] + outcomes
].sort_values("geography")

regions_annual = regions_annual[
    ["geography", "year", "person_years"] + outcomes
].sort_values(["geography", "year"])

states_total = states_total[
    ["geography", "person_years"] + outcomes
].sort_values("geography")

states_annual = states_annual[
    ["geography", "year", "person_years"] + outcomes
].sort_values(["geography", "year"])

##### export

# export final excel files

brazil_total.to_excel(
    "/content/brazil_total.xlsx",
    index=False
)

brazil_annual.to_excel(
    "/content/brazil_annual.xlsx",
    index=False
)

regions_total.to_excel(
    "/content/regions_total.xlsx",
    index=False
)

regions_annual.to_excel(
    "/content/regions_annual.xlsx",
    index=False
)

states_total.to_excel(
    "/content/states_total.xlsx",
    index=False
)

states_annual.to_excel(
    "/content/states_annual.xlsx",
    index=False
)



######

print("\nbrazil total")
print(brazil_total.to_string(index=False))

print("\nbrazil annual")
print(brazil_annual.to_string(index=False))

print("\nregions total")
print(regions_total.to_string(index=False))

print("\nregions annual")
print(regions_annual.to_string(index=False))

print("\nstates total")
print(states_total.to_string(index=False))

print("\nstates annual")
print(states_annual.to_string(index=False))
