import pandas as pd

CANDIDATES = [
    {"keyword": "BANK OF NEW YORK MELLON", "tier": 1, "role": "託管", "period": "2021-2026",
     "failed_2023": 0, "source": "Circle S-1 (2025): Circle Reserve Fund 由 BNY 託管"},
    {"keyword": "CITIZENS TRUST BANK", "tier": 2, "role": "存放", "period": "2022-2023",
     "failed_2023": 0, "source": "Circle 2023/01 attestation"},
    {"keyword": "FLAGSTAR", "tier": 2, "role": "存放", "period": "2022-2023",
     "failed_2023": 0, "source": "Circle 2023/01 attestation (NYCB division)"},
    {"keyword": "SILICON VALLEY BANK", "tier": 2, "role": "存放", "period": "2021-2023",
     "failed_2023": 1, "source": "Circle 2023/01 attestation"},
    {"keyword": "SIGNATURE BANK", "tier": 3, "role": "結算(兼存放)", "period": "2021-2023",
     "failed_2023": 1, "source": "Circle 2023/01 attestation; Signet 結算網路"},
    {"keyword": "SILVERGATE BANK", "tier": 3, "role": "結算(兼存放)", "period": "2021-2023",
     "failed_2023": 1, "source": "Circle 2023/01 attestation; SEN 結算網路"},
    {"keyword": "CUSTOMERS BANK", "tier": 3, "role": "結算(兼存放)", "period": "2023-2026",
     "failed_2023": 0, "source": "Circle 2023/01 attestation; CBIT 即時結算"},
    {"keyword": "CROSS RIVER BANK", "tier": 3, "role": "結算", "period": "2023-2026",
     "failed_2023": 0, "source": "Circle mint/redeem 合作銀行 (2023 起)"},
]

inst = pd.read_csv("data_raw/fdic_institutions.csv")
inst["NAME_U"] = inst["NAME"].str.upper()

hits = []
for c in CANDIDATES:
    m = inst[inst["NAME_U"].str.contains(c["keyword"], regex=False)]
    if m.empty:
        print(f"[{c['keyword']}] 找不到,請到 FDIC BankFind 網站手動查 CERT")
    for _, r in m.iterrows():
        hits.append({**c, "CERT": r["CERT"], "NAME": r["NAME"], "CITY": r["CITY"],
                     "STALP": r["STALP"], "ACTIVE": r["ACTIVE"]})

out = pd.DataFrame(hits)
print(out[["tier", "role", "CERT", "NAME", "CITY", "STALP", "ACTIVE"]].to_string(index=False))
out.to_csv("output/exposed_banks_candidates.csv", index=False)
print("\n已輸出 output/exposed_banks_candidates.csv;人工確認後的名單為 data_raw/exposed_banks.csv")
print("正確州別:BNY=NY、Citizens Trust=GA、SVB=CA、Signature=NY、Silvergate=CA、Customers=PA、Cross River=NJ")
print("Flagstar 歷經合併,可能出現多個 CERT,請保留 2022-2023 期間有營運的那一個")
