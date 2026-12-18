import numpy as np
import pandas as pd

from common import RAW, OUT

fin = pd.read_csv(RAW / "fdic_financials.csv")
fin["date"] = pd.to_datetime(fin["REPDTE"].astype(str), format="%Y%m%d")
fin["q"] = fin["date"].dt.to_period("Q")
fin = fin.drop_duplicates(["CERT", "q"])
fin = fin[fin["ASSET"] > 0]

fin["ln_dep"] = np.log(fin["DEP"].where(fin["DEP"] > 0))
fin["ln_loan"] = np.log(fin["LNLSNET"].where(fin["LNLSNET"] > 0))
fin["ln_asset"] = np.log(fin["ASSET"])
fin["loan_share"] = 100 * fin["LNLSNET"] / fin["ASSET"]
fin["cash_share"] = 100 * fin["CHBAL"] / fin["ASSET"]

usdc = pd.read_csv(RAW / "usdc_daily.csv", parse_dates=["date"])
usdc["q"] = usdc["date"].dt.to_period("Q")
usdc = usdc.sort_values("date").groupby("q")["usdc_usd"].last().to_frame()
usdc["dlusdc"] = 100 * np.log(usdc["usdc_usd"]).diff()

ffr = pd.read_csv(RAW / "fred_FEDFUNDS.csv", parse_dates=["date"])
ffr["q"] = ffr["date"].dt.to_period("Q")
ffr = ffr.groupby("q")["FEDFUNDS"].mean().to_frame()
ffr["dffr"] = ffr["FEDFUNDS"].diff()

ex = pd.read_csv(RAW / "exposed_banks.csv")
tier_map = dict(zip(ex["CERT"], ex["tier"]))
failed_map = dict(zip(ex["CERT"], ex["failed_2023"]))
fin["tier"] = fin["CERT"].map(tier_map).fillna(0).astype(int)
fin["failed_2023"] = fin["CERT"].map(failed_map).fillna(0).astype(int)
fin = fin[fin["tier"] != -1]
fin = fin[~((fin["failed_2023"] == 1) & (fin["q"] > pd.Period("2022Q4", freq="Q")))]
fin = fin.sort_values(["CERT", "q"])
fin["dla"] = fin.groupby("CERT")["ln_asset"].diff()
merger_banks = fin.loc[(fin["tier"] == 0) & (fin["dla"].abs() > 0.4), "CERT"].unique()
fin = fin[~fin["CERT"].isin(merger_banks)]
print("排除疑似合併(單季資產變動超過約 50%)的對照銀行:", len(merger_banks), "家")
fin["exposed_main"] = fin["tier"].isin([2, 3]).astype(int)

panel = fin.merge(usdc, left_on="q", right_index=True, how="left")
panel = panel.merge(ffr, left_on="q", right_index=True, how="left")
panel = panel.sort_values(["CERT", "q"])
panel["q"] = panel["q"].astype(str)

keep = ["CERT", "q", "date", "tier", "exposed_main", "failed_2023", "ASSET", "DEP", "LNLSNET",
        "ln_dep", "ln_loan", "ln_asset", "loan_share", "cash_share",
        "usdc_usd", "dlusdc", "FEDFUNDS", "dffr"]
panel[keep].to_csv(OUT / "panel.csv", index=False)

print("銀行數:", panel["CERT"].nunique(), " 季數:", panel["q"].nunique())
print(panel.groupby("tier")["CERT"].nunique().rename("各級銀行數"))
