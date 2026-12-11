##### 2023 and december 2023 average ptax selling rate (brl per usd)
##### woehl

import pandas as pd, requests

# daily ptax selling rate (sgs 1) from the central bank sgs api
url = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados"
       "?formato=json&dataInicial=01/01/2023&dataFinal=31/12/2023")

r = requests.get(url, timeout=60)
r.raise_for_status()

ptax = pd.DataFrame(r.json())
ptax["date"] = pd.to_datetime(ptax["data"], dayfirst=True)
ptax["value"] = ptax["valor"].astype(float)

# arithmetic mean of the business days of 2023
ptax_2023 = ptax["value"].mean()

# arithmetic mean of the business days of december 2023
ptax_dec_2023 = ptax.loc[ptax["date"].dt.month == 12, "value"].mean()

# to check once more
print("Business days:", len(ptax))
print("First day:", ptax["date"].min().date(), "| Last day:", ptax["date"].max().date())
print("2023 average PTAX selling rate (BRL/USD):", round(ptax_2023, 4))
print("December 2023 average PTAX selling rate (BRL/USD):", round(ptax_dec_2023, 4))
