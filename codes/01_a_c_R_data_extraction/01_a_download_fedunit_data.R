##### Downloading federative unti data from 'microdatasus'
##### woehl

## here we use the 'microdatasus' package, a wonderful tool developed by 
## Saldanha and coleagues (2019; https://doi.org/10.1590/0102-311X00032419) from Oswaldo Cruz Foundation 
## more info on 'microdatasus' in here (https://github.com/rfsaldanha/microdatasus)

## here I prefered to download each federative unit data separately and then 
## gather everything because it is easier and less demanding, and we can then 
## check each number with DATASUS/tabnet (https://datasus.saude.gov.br/informacoes-de-saude-tabnet/) 
## compiled data for each state before downloading everything

##

## we used CID-10 as our guide as it is the classification used for primary
## diagnosis in SIH/SUS (https://www.who.int/publications/m/item/icd-10-updates-2004)

## two ways of instaling microdatasus
install.packages("read.dbc", repos = "https://packagemanager.posit.co/cran/2024-07-05")
remotes::install_github("rfsaldanha/microdatasus")

install.packages("microdatasus")

##

install.packages("openxlsx")
install.packages("dplyr")

library(microdatasus)
library(dplyr)
library(openxlsx)

##

### now we download all 27 federative unit's data ###

# ACRE (AC)
ac_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "AC", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ac_total <- ac_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "AC", .before = 1)

write.xlsx(cns_ac_total, "C:/Users/lucas/Desktop/cns_ac_total.xlsx", rowNames = FALSE)


# ALAGOAS (AL)
al_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "AL", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_al_total <- al_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "AL", .before = 1)

write.xlsx(cns_al_total, "C:/Users/lucas/Desktop/cns_al_total.xlsx", rowNames = FALSE)


# AMAPA (AP)
ap_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "AP", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ap_total <- ap_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "AP", .before = 1)

write.xlsx(cns_ap_total, "C:/Users/lucas/Desktop/cns_ap_total.xlsx", rowNames = FALSE)


# AMAZONAS (AM)
am_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "AM", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_am_total <- am_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "AM", .before = 1)

write.xlsx(cns_am_total, "C:/Users/lucas/Desktop/cns_am_total.xlsx", rowNames = FALSE)


# BAHIA (BA)
ba_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "BA", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ba_total <- ba_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "BA", .before = 1)

write.xlsx(cns_ba_total, "C:/Users/lucas/Desktop/cns_ba_total.xlsx", rowNames = FALSE)


# CEARA (CE)
ce_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "CE", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ce_total <- ce_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "CE", .before = 1)

write.xlsx(cns_ce_total, "C:/Users/lucas/Desktop/cns_ce_total.xlsx", rowNames = FALSE)


# DISTRITO FEDERAL (DF)
df_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "DF", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_df_total <- df_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "DF", .before = 1)

write.xlsx(cns_df_total, "C:/Users/lucas/Desktop/cns_df_total.xlsx", rowNames = FALSE)


# ESPIRITO SANTO (ES)
es_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "ES", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_es_total <- es_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "ES", .before = 1)

write.xlsx(cns_es_total, "C:/Users/lucas/Desktop/cns_es_total.xlsx", rowNames = FALSE)


# GOIAS (GO)
go_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "GO", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_go_total <- go_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "GO", .before = 1)

write.xlsx(cns_go_total, "C:/Users/lucas/Desktop/cns_go_total.xlsx", rowNames = FALSE)


# MARANHAO (MA)
ma_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "MA", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ma_total <- ma_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "MA", .before = 1)

write.xlsx(cns_ma_total, "C:/Users/lucas/Desktop/cns_ma_total.xlsx", rowNames = FALSE)


# MATO GROSSO (MT)
mt_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "MT", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_mt_total <- mt_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "MT", .before = 1)

write.xlsx(cns_mt_total, "C:/Users/lucas/Desktop/cns_mt_total.xlsx", rowNames = FALSE)


# MATO GROSSO DO SUL (MS)
ms_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "MS", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ms_total <- ms_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "MS", .before = 1)

write.xlsx(cns_ms_total, "C:/Users/lucas/Desktop/cns_ms_total.xlsx", rowNames = FALSE)


# MINAS GERAIS (MG)
mg_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "MG", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_mg_total <- mg_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "MG", .before = 1)

write.xlsx(cns_mg_total, "C:/Users/lucas/Desktop/cns_mg_total.xlsx", rowNames = FALSE)


# PARA (PA)
pa_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "PA", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_pa_total <- pa_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "PA", .before = 1)

write.xlsx(cns_pa_total, "C:/Users/lucas/Desktop/cns_pa_total.xlsx", rowNames = FALSE)


# PARAIBA (PB)
pb_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "PB", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_pb_total <- pb_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "PB", .before = 1)

write.xlsx(cns_pb_total, "C:/Users/lucas/Desktop/cns_pb_total.xlsx", rowNames = FALSE)


# PARANA (PR)
pr_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "PR", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_pr_total <- pr_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "PR", .before = 1)

write.xlsx(cns_pr_total, "C:/Users/lucas/Desktop/cns_pr_total.xlsx", rowNames = FALSE)


# PERNAMBUCO (PE)
pe_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "PE", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_pe_total <- pe_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "PE", .before = 1)

write.xlsx(cns_pe_total, "C:/Users/lucas/Desktop/cns_pe_total.xlsx", rowNames = FALSE)


# PIAUI (PI)
pi_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "PI", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_pi_total <- pi_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "PI", .before = 1)

write.xlsx(cns_pi_total, "C:/Users/lucas/Desktop/cns_pi_total.xlsx", rowNames = FALSE)


# RIO DE JANEIRO (RJ)
rj_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "RJ", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_rj_total <- rj_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "RJ", .before = 1)

write.xlsx(cns_rj_total, "C:/Users/lucas/Desktop/cns_rj_total.xlsx", rowNames = FALSE)


# RIO GRANDE DO NORTE (RN)
rn_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "RN", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_rn_total <- rn_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "RN", .before = 1)

write.xlsx(cns_rn_total, "C:/Users/lucas/Desktop/cns_rn_total.xlsx", rowNames = FALSE)


# RIO GRANDE DO SUL (RS)
rs_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "RS", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_rs_total <- rs_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "RS", .before = 1)

write.xlsx(cns_rs_total, "C:/Users/lucas/Desktop/cns_rs_total.xlsx", rowNames = FALSE)


# RONDONIA (RO)
ro_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "RO", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_ro_total <- ro_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "RO", .before = 1)

write.xlsx(cns_ro_total, "C:/Users/lucas/Desktop/cns_ro_total.xlsx", rowNames = FALSE)


# RORAIMA (RR)
rr_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "RR", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_rr_total <- rr_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "RR", .before = 1)

write.xlsx(cns_rr_total, "C:/Users/lucas/Desktop/cns_rr_total.xlsx", rowNames = FALSE)


# SANTA CATARINA (SC)
sc_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "SC", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_sc_total <- sc_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "SC", .before = 1)

write.xlsx(cns_sc_total, "C:/Users/lucas/Desktop/cns_sc_total.xlsx", rowNames = FALSE)


# SAO PAULO (SP)
sp_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "SP", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_sp_total <- sp_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "SP", .before = 1)

write.xlsx(cns_sp_total, "C:/Users/lucas/Desktop/cns_sp_total.xlsx", rowNames = FALSE)


# SERGIPE (SE)
se_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "SE", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_se_total <- se_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "SE", .before = 1)

write.xlsx(cns_se_total, "C:/Users/lucas/Desktop/cns_se_total.xlsx", rowNames = FALSE)


# TOCANTINS (TO)
to_RAW_sih <- fetch_datasus(year_start = 2010, year_end = 2023, uf = "TO", month_start = 1, month_end = 12, information_system = "SIH-RD")

cns_to_total <- to_RAW_sih %>%
  filter(substr(DIAG_PRINC, 1, 3) %in% c("C70", "C71", "C72") |
           substr(DIAG_PRINC, 1, 4) %in% c("C751", "C752", "C753")) %>%
  process_sih() %>%
  select(-UF_ZI) %>%
  mutate(UF = "TO", .before = 1)

write.xlsx(cns_to_total, "C:/Users/lucas/Desktop/cns_to_total.xlsx", rowNames = FALSE)