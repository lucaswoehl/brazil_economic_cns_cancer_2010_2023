##### hospitalization indicators by procedure type (sigtap borad group)
##### woehl

import numpy as np
import pandas as pd

OUT_DIR = '/content/'

##### data prep

df_ = pd.read_excel('/content/df_sihsus_brazil_costs_adjusted_2023.xlsx')
# resident population estimates by state from ibge (datasus)
df_pop = pd.read_excel('/content/ibge_population.xlsx')


df_pop['UF'] = df_pop['UF'].astype(str).str.strip()
df_pop = df_pop[df_pop['UF'].str.lower() != 'total']
df_pop = df_pop.melt(id_vars='UF', var_name='year', value_name='pop')
df_pop['year'] = pd.to_numeric(df_pop['year'], errors='coerce')  # header may come as text
df_pop['pop'] = pd.to_numeric(df_pop['pop'], errors='coerce')
df_pop = df_pop.dropna(subset=['year', 'pop']).copy()
df_pop['year'] = df_pop['year'].astype(int)
df_pop['total'] = 'brazil'



###ICD 10th edition -- https://www.who.int/publications/m/item/icd-10-updates-2004 more info here and suppl tables

codes = ['C70', 'C71', 'C72', 'C700', 'C701', 'C709']
codes += ['C71' + str(i) for i in range(10)]
codes += ['C72' + str(i) for i in range(10)]
codes += ['C751', 'C752', 'C753']
codes = set(codes)


### just to check once more
d = df_.copy()
d['code'] = (d['DIAG_PRINC'].astype(str).str.strip().str.upper()
             .str.replace('.', '', regex=False))
d = d[d['code'].isin(codes)].copy()
print('CNS hospitalizations kept:', len(d))

# helper columns


d['total'] = 'brazil'

d['DT_SAIDA'] = pd.to_datetime(d['DT_SAIDA'], errors='coerce')
d = d[d['DT_SAIDA'].notna()].copy()
d['year'] = d['DT_SAIDA'].dt.year.astype(int)


num_cols = ['UTI_MES_TO', 'DIAS_PERM', 'VAL_TOT_USD_2023', 'VAL_SP_USD_2023',
            'VAL_SH_USD_2023', 'VAL_UTI_USD_2023']
for c in num_cols:
    d[c] = pd.to_numeric(d[c], errors='coerce')

d['icu'] = (d['UTI_MES_TO'] > 0).astype(int)
d['icu_los'] = d['UTI_MES_TO'].where(d['UTI_MES_TO'] > 0)
d['death'] = (d['MORTE'].astype(str).str.strip().str.lower() == 'sim').astype(int)


##### procedure groups

# procedure group = first 2 digits of the 10-digit sigtap code

proc = (d['PROC_REA'].astype(str).str.strip()
        .str.replace(r'\.0$', '', regex=True))
proc = proc.where(proc.str.fullmatch(r'\d+'))  # invalid codes become nan
d['proc_group'] = proc.str.zfill(10).str[:2]

proc_map = {'02': 'diagnostic', '03': 'clinical', '04': 'surgical', '05': 'transplant'}
d['procedure'] = d['proc_group'].map(proc_map)

# records outside groups 02-05 are kept as 'other', alhtough we had not a single one fo these
d['procedure'] = d['procedure'].fillna('other')



years_hosp = set(d['year'].unique())
df_pop = df_pop[df_pop['year'].isin(years_hosp)].copy()
print('Period:', min(years_hosp), '-', max(years_hosp))


####
def per(num, den, mult=1):
    return (num / den.replace(0, np.nan)) * mult


def q1(x):
    return x.quantile(0.25)


def q3(x):
    return x.quantile(0.75)


# indicators for each procedure type
def calc(geo_col):
    out = d.groupby([geo_col, 'procedure']).agg(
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

    # iqr as a width (q3 - q1), q1 and q3 are kept to report median (iqr)
    out['los_iqr'] = out['los_q3'] - out['los_q1']
    out['icu_los_iqr'] = out['icu_los_q3'] - out['icu_los_q1']

    py = df_pop.groupby(geo_col)['pop'].sum().rename('person_years').reset_index()
    out = out.merge(py, on=geo_col, how='left')

    out['hosp_prop'] = per(out['hosp'], out.groupby(geo_col)['hosp'].transform('sum'), 100)
    out['exp_total_prop'] = per(out['exp_total'], out.groupby(geo_col)['exp_total'].transform('sum'), 100)
    out['hosp_rate'] = per(out['hosp'], out['person_years'], 100000)
    out['exp_total_rate'] = per(out['exp_total'], out['person_years'], 100000)
    out['exp_prof_rate'] = per(out['exp_prof'], out['person_years'], 100000)
    out['exp_hosp_rate'] = per(out['exp_hosp'], out['person_years'], 100000)
    out['exp_mean'] = per(out['exp_total'], out['hosp'])
    out['icu_prop'] = per(out['icu'], out['hosp'], 100)
    out['exp_icu_rate'] = per(out['exp_icu'], out['person_years'], 100000)
    out['exp_icu_prop'] = per(out['exp_icu'], out['exp_total'], 100)
    out['mortality'] = per(out['deaths'], out['hosp'], 100)

    if geo_col == 'total':
        out = out.drop(columns='total')
    return out.round(2)


##### #

for geo_col, name in [('total', 'proc_total'), ('year', 'proc_year')]:
    table = calc(geo_col)
    table.to_excel(OUT_DIR + name + '.xlsx', index=False)
    print(name)
    print(table.to_string(index=False))
    print()
