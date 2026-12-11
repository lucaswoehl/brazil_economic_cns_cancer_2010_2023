##### hospitalization indicators by sex and age group, and age by diagnosis
##### woehl

import pandas as pd

##### data prepr


df_ = pd.read_excel('/content/df_sihsus_brazil_costs_adjusted_2023.xlsx')

# cns codes here without the dot, including the 3 character codes

# the reference is ICD 10th edition -- https://www.who.int/publications/m/item/icd-10-updates-2004 more info here

codes = ['C70', 'C71', 'C72', 'C700', 'C701', 'C709']
codes += ['C71' + str(i) for i in range(10)]
codes += ['C72' + str(i) for i in range(10)]
codes += ['C751', 'C752', 'C753']

# keep all cns cancers as primary diagnosis
d = df_.copy()
d['code'] = d['DIAG_PRINC'].astype(str).str.strip()
d = d[d['code'].isin(codes)].copy()

# helper columns
d['year'] = pd.to_datetime(d['DT_SAIDA']).dt.year
d['icu'] = (d['UTI_MES_TO'] > 0).astype(int)
d['icu_los'] = d['UTI_MES_TO'].where(d['UTI_MES_TO'] > 0)
d['death'] = (d['MORTE'] == 'Sim').astype(int)
d['sex'] = d['SEXO'].map({'Feminino': 'female', 'Masculino': 'male'})
d['age_group'] = pd.cut(d['IDADE'], [-1, 17, 39, 59, 79, 200], labels=['<18', '18-39', '40-59', '60-79', '>=80'])

##### indicators by sex and age group

# one long table with overall, sex and age group as categories
d_sex = d.assign(category='sex', group=d['sex'])
d_age = d.assign(category='age_group', group=d['age_group'].astype(str))
d_all = d.assign(category='overall', group='all')
d_long = pd.concat([d_all, d_sex, d_age])

# indicators for each category and group
def calc(keys):
    out = d_long.groupby(keys + ['category', 'group']).agg(
        hosp=('code', 'size'),
        exp_total=('VAL_TOT_USD_2023', 'sum'),
        icu=('icu', 'sum'),
        deaths=('death', 'sum'),
        los_mean=('DIAS_PERM', 'mean'),
        los_median=('DIAS_PERM', 'median'),
        icu_los_median=('icu_los', 'median'),
        age_median=('IDADE', 'median'),
        age_q1=('IDADE', lambda x: x.quantile(0.25)),
        age_q3=('IDADE', lambda x: x.quantile(0.75)),
    ).reset_index()

    out['hosp_prop'] = out['hosp'] / out.groupby(keys + ['category'])['hosp'].transform('sum') * 100
    out['exp_mean'] = out['exp_total'] / out['hosp']
    out['icu_prop'] = out['icu'] / out['hosp'] * 100
    out['mortality'] = out['deaths'] / out['hosp'] * 100
    return out.round(2)

# total period and by year
for keys, name in [([], 'demo_total'), (['year'], 'demo_year')]:
    table = calc(keys)
    table.to_excel('/content/' + name + '.xlsx', index=False)
    print(name)
    print(table.to_string(index=False))
    print()

##### age by diagnosis

# median age for all hospitalizations and for each diagnostic group
d['group'] = d['code'].str[:3]
d_dx = pd.concat([d.assign(diagnosis='all'), d.assign(diagnosis=d['group'])])


# age median and iqr

def calc_age(keys):
    out = d_dx.groupby(keys + ['diagnosis'])['IDADE'].agg(
        hosp='size',
        age_median='median',
        age_q1=lambda x: x.quantile(0.25),
        age_q3=lambda x: x.quantile(0.75),
    ).reset_index()
    return out.round(2)



# # total period and by year
for keys, name in [([], 'age_total'), (['year'], 'age_year')]:
    table = calc_age(keys)
    table.to_excel('/content/' + name + '.xlsx', index=False)
    print(name)
    print(table.to_string(index=False))
    print()
