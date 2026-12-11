##### diagnosis stratified analysis
##### woehl

import pandas as pd

##### data prep

# states grouped into regions
region_map = {
    'AC': 'north', 'AP': 'north', 'AM': 'north', 'PA': 'north', 'RO': 'north', 'RR': 'north', 'TO': 'north',
    'AL': 'northeast', 'BA': 'northeast', 'CE': 'northeast', 'MA': 'northeast', 'PB': 'northeast',
    'PE': 'northeast', 'PI': 'northeast', 'RN': 'northeast', 'SE': 'northeast',
    'DF': 'midwest', 'GO': 'midwest', 'MT': 'midwest', 'MS': 'midwest',
    'ES': 'southeast', 'MG': 'southeast', 'RJ': 'southeast', 'SP': 'southeast',
    'PR': 'south', 'RS': 'south', 'SC': 'south',
}

#
###
df_ = pd.read_excel('/content/df_sihsus_brazil_costs_adjusted_2023.xlsx')

# resident population estimates by state from ibge (datasus), long format with one row per state and year
df_pop = pd.read_excel('/content/ibge_population.xlsx')
df_pop['UF'] = df_pop['UF'].str.strip()
df_pop = df_pop[df_pop['UF'] != 'Total']
df_pop = df_pop.melt(id_vars='UF', var_name='year', value_name='pop')
df_pop['year'] = df_pop['year'].astype(int)
df_pop['uf'] = df_pop['UF']
df_pop['region'] = df_pop['uf'].map(region_map)
df_pop['total'] = 'brazil'

# cns codes from the supplementary table, without the dot, including the 3 character codes
codes = ['C70', 'C71', 'C72', 'C700', 'C701', 'C709']
codes += ['C71' + str(i) for i in range(10)]
codes += ['C72' + str(i) for i in range(10)]
codes += ['C751', 'C752', 'C753']

# keep all cns cancers as primary diagnosis
d = df_.copy()
d['code'] = d['DIAG_PRINC'].astype(str).str.strip()
d = d[d['code'].isin(codes)].copy()

# helper columns
d['group'] = d['code'].str[:3]
d['total'] = 'brazil'
d['uf'] = d['UF']
d['region'] = d['uf'].map(region_map)
d['year'] = pd.to_datetime(d['DT_SAIDA']).dt.year
d['icu'] = (d['UTI_MES_TO'] > 0).astype(int)
d['icu_los'] = d['UTI_MES_TO'].where(d['UTI_MES_TO'] > 0)
d['death'] = (d['MORTE'] == 'Sim').astype(int)

##### indicators

# quantile helpers
def q1(x):
    return x.quantile(0.25)

def q3(x):
    return x.quantile(0.75)

# indicators for one diagnosis grouping and one geographic level
def calc(data, dx_col, geo_col):
    out = data.groupby([dx_col, geo_col]).agg(
        hosp=('code', 'size'),
        exp_total=('VAL_TOT_USD_2023', 'sum'),
        exp_prof=('VAL_SP_USD_2023', 'sum'),
        exp_hosp=('VAL_SH_USD_2023', 'sum'),
        exp_icu=('VAL_UTI_USD_2023', 'sum'),
        icu=('icu', 'sum'),
        deaths=('death', 'sum'),
        los_median=('DIAS_PERM', 'median'),
        los_q1=('DIAS_PERM', q1),
        los_q3=('DIAS_PERM', q3),
        icu_los_median=('icu_los', 'median'),
        icu_los_q1=('icu_los', q1),
        icu_los_q3=('icu_los', q3),
    ).reset_index()

    py = df_pop.groupby(geo_col)['pop'].sum().rename('person_years').reset_index()
    out = out.merge(py, on=geo_col, how='left')

    out['hosp_rate'] = out['hosp'] / out['person_years'] * 100000
    out['exp_total_rate'] = out['exp_total'] / out['person_years'] * 100000
    out['exp_prof_rate'] = out['exp_prof'] / out['person_years'] * 100000
    out['exp_hosp_rate'] = out['exp_hosp'] / out['person_years'] * 100000
    out['exp_mean'] = out['exp_total'] / out['hosp']
    out['icu_prop'] = out['icu'] / out['hosp'] * 100
    out['exp_icu_rate'] = out['exp_icu'] / out['person_years'] * 100000
    out['exp_icu_prop'] = out['exp_icu'] / out['exp_total'] * 100
    out['mortality'] = out['deaths'] / out['hosp'] * 100

    # iqr (q3 - q1) and median (q1-q3) as text
    out['los_iqr'] = out['los_q3'] - out['los_q1']
    out['icu_los_iqr'] = out['icu_los_q3'] - out['icu_los_q1']
    out['los_median_iqr'] = (out['los_median'].round(1).astype(str) + ' (' +
                             out['los_q1'].round(1).astype(str) + '-' +
                             out['los_q3'].round(1).astype(str) + ')')
    out['icu_los_median_iqr'] = (out['icu_los_median'].round(1).astype(str) + ' (' +
                                 out['icu_los_q1'].round(1).astype(str) + '-' +
                                 out['icu_los_q3'].round(1).astype(str) + ')')

    out = out.rename(columns={dx_col: 'diagnosis', 'uf': 'state'})
    if geo_col == 'total':
        out = out.drop(columns='total')
    return out.round(2)

##### results by diagnosis

# specific analysis uses only the 4 character codes, like c711
d_specific = d[d['code'].str.len() == 4]

# general analysis (c70, c71, c72, c75) uses all hospitalizations
##
for dx_col, dx_name, data in [('group', 'group', d), ('code', 'code', d_specific)]:
    for geo_col, geo_name in [('total', 'total'), ('year', 'year'), ('region', 'region'), ('uf', 'state')]:
        table = calc(data, dx_col, geo_col)
        name = dx_name + '_' + geo_name
        table.to_excel('/content/' + name + '.xlsx', index=False)
        print(name)
        print(table.to_string(index=False))
        print()
