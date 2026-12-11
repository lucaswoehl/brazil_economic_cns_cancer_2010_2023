# brazil_economic_cns_cancer_2010_2023

*Expenditure and hospitalizations for primary malignant central nervous system tumors in Brazil's public health system, 2010–2023*

Click the icon below to view the publication and export its citation.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25078448.svg)](https://doi.org/10.5281/zenodo.25078448)

~

This repository has the code used to describe hospitalizations, expenditure and outcomes for primary malignant central nervous system (CNS) tumors in Brazil's Unified Health System (SUS) from 2010 to 2023. It covers data extraction from the Hospital Information System (SIH/SUS), inflation adjustment and currency conversion of expenditure, descriptive and temporal trend analyses, multivariable models of expenditure, ICU use and in-hospital mortality, and an Oaxaca-Blinder decomposition of changes in expenditure.

Here, we use *expenditure* to refer as the administrative reimbursements paid by SUS for each hospitalization, as recorded in SIH/SUS. These are amounts paid by the public system, not the full economic cost of care.

## Data sources

All data are public.

| Source | Description | Access |
|---|---|---|
| SIH/SUS (DATASUS) | Hospital admission records (AIH), 2010–2023, all 27 federative units | Downloaded with the R package ['microdatasus'](https://github.com/rfsaldanha/microdatasus) (Saldanha et al., 2019) |
| IBGE | Resident population estimates by state and year (`ibge_population.xlsx`) | IBGE / DATASUS |
| Banco Central do Brasil | IPCA, monthly change (SGS 433) | SGS API, downloaded by the scripts |
| Banco Central do Brasil | IPCA health and personal care (SGS 1641) | SGS website, CSV export (`STP-*.csv`) |
| Banco Central do Brasil | PTAX selling rate, BRL per USD (SGS 1) | SGS API, downloaded by the scripts |

Saldanha RF, Bastos RR, Barcellos C. Microdatasus: pacote para download e pré-processamento de microdados do Departamento de Informática do SUS (DATASUS). *Cad Saúde Pública*. 2019;35(9):e00032419. https://doi.org/10.1590/0102-311X00032419 

## Requirements

- R (data extraction; required packages in codes)
- Python 3 (all analyses; required packages in codes)

## How to run

1. **Data extraction (R).** Run `01a_download_fedunit_data.R`, `01b_generate_combined_file.R` and `01c_quick_combined_file_audit.R` in order. They download the SIH/SUS files for each state, combine them into a single Brazil file (`df_sihsus_brazil_original.xlsx`) and audit the combined data.
2. **Analyses (Python).** Run scripts `02` to `04` in numerical order. The scripts were written for Google Colab: upload the input files to `/content/` (`df_sihsus_brazil_original.xlsx`, `ibge_population.xlsx`) before running. Script `04` creates `df_sihsus_brazil_costs_adjusted_2023.xlsx`, which is the input for scripts `05` to `13`. All outputs are saved directly to `/content/`.
3. Run scripts `05` to `13` in any order wanted, as these are independent analyses and I have registered them in numerical order only for a better overall organization.

To run locally, change the `/content/` paths at the top of each script.

## Contact

Lucas O. Woehl, School of Medicine, Universidade do Planalto Catarinense, Lages, Brazil; lucaswoehl@uniplaclages.edu.br (https://linktr.ee/lucaswoehl)

## Authors

Lucas O. Woehl (https://orcid.org/0009-0006-4706-429X)

Cleiton Formentin, MD, PhD (https://orcid.org/0000-0002-1940-3569)

Leonardo S. Bernardes, MD (https://orcid.org/0000-0001-7448-0666)

Klaus L. Wecke (https://orcid.org/0009-0005-4676-9645)

João L.V. Araujo, MD, PhD (https://orcid.org/0000-0002-6539-6718)

Marcos V.C. Maldaun, MD, PhD (https://orcid.org/0000-0003-0463-2235)

Caroline C.L.B. Zampieri, MD (https://orcid.org/0000-0003-0130-6311)

Camilla A.F. Yamada, MD, PhD (https://orcid.org/0000-0002-5882-2037)

Gustavo N. Marta, MD, PhD 

Fabio Y. Moraes, MD, PhD (https://orcid.org/0000-0003-3407-9215)


## Acknowledgments

In recognition of all patients affected by cancers and their families.


## ~

"For there is yet a little light in men; let them walk—let them walk, that the darkness seize them not."
St. Augustine, *Confessions*, Book X, Chapter XXIII

~

*To Marco and Edna Woehl, who dared to strive for a nobler world.*
