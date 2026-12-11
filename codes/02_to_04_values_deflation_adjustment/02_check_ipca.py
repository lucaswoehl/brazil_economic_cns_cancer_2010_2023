##### ipca price index and adjustment factor, from jan 2010 to dec 2023
##### woehl

import pandas as pd, requests

# here we use ipca monthly variation (sgs 433) from the central bank sgs api
url = ("https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
       "?formato=json&dataInicial=01/01/2010&dataFinal=31/12/2023")

r = requests.get(url, timeout=60)
r.raise_for_status()

# monthly percentage change indexed by month
ipca = pd.DataFrame(r.json())
ipca["date"] = pd.to_datetime(ipca["data"], dayfirst=True)
ipca["pct"] = ipca["valor"].astype(float)
ipca = ipca.set_index("date")["pct"]

# chained index with dec 2023 = 100 and factor to dec 2023 prices
index = (1 + ipca / 100).cumprod()
index = index / index.loc["2023-12-01"] * 100  # dec 2023 = 100
factor = 100 / index  # index_dec2023 / index_t

# just to check
print("Months:", len(index))
print("First month:", index.index.min().date(), "| Last month:", index.index.max().date())
print("Index Dec 2023:", index.loc["2023-12-01"])
print("Index Jan 2023:", round(index.loc["2023-01-01"], 3))
print("Factor Jan 2023:", round(factor.loc["2023-01-01"], 4))
print("Factor Jan 2010:", round(factor.loc["2010-01-01"], 4))

