##### quick combined file audit

library(dplyr)

# audit all columns
data_audit <- data.frame(
  variable = names(df_sihsus_brazil_original),
  data_type = sapply(df_sihsus_brazil_original, function(x) class(x)[1]),
  total_records = nrow(df_sihsus_brazil_original),
  missing = sapply(df_sihsus_brazil_original, function(x) sum(is.na(x))),
  missing_percent = sapply(df_sihsus_brazil_original, function(x) {
    round(mean(is.na(x)) * 100, 2)
  }),
  non_missing = sapply(df_sihsus_brazil_original, function(x) sum(!is.na(x))),
  non_missing_percent = sapply(df_sihsus_brazil_original, function(x) {
    round(mean(!is.na(x)) * 100, 2)
  }),
  unique_values = sapply(df_sihsus_brazil_original, function(x) {
    length(unique(x[!is.na(x)]))
  })
)

##
data_audit <- data_audit %>%
  arrange(desc(missing_percent))

##
overall_audit <- data.frame(
  total_records = nrow(df_sihsus_brazil_original),
  total_variables = ncol(df_sihsus_brazil_original),
  total_missing = sum(is.na(df_sihsus_brazil_original)),
  overall_missing_percent = round(
    mean(vapply(df_sihsus_brazil_original, function(x) {
      sum(is.na(x))
    }, numeric(1))) / nrow(df_sihsus_brazil_original) * 100, 2
  ),
  overall_completeness_percent = round(
    mean(vapply(df_sihsus_brazil_original, function(x) {
      sum(!is.na(x))
    }, numeric(1))) / nrow(df_sihsus_brazil_original) * 100, 2
  )
)

##
print(overall_audit)
print(data_audit, row.names = FALSE)
