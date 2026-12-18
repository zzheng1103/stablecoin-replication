import numpy as np
import pandas as pd

from common import OUT, MIN_CONTROL_ASSET

BASE_Q = "2022Q2"
STRESS = ("2022Q3", "2023Q2")
SCENARIOS = {
    "溫和:Signature,FTX 事件(2022Q3→Q4)": (17.79 + 7.35, 17.79),
    "嚴重:Silvergate,FTX 事件(2022Q3→Q4)": (11.9, 3.8),
    "極端:Signature,2023 年 3 月擠兌": (16.52, 4.0),
}
TOLERANCE = [5, 10, 15]

df = pd.read_csv(OUT / "panel.csv")
c = df[(df["tier"] == 0) & (df["ASSET"] >= MIN_CONTROL_ASSET)]
base = c[c["q"] == BASE_Q].set_index("CERT")["DEP"]
low = c[(c["q"] >= STRESS[0]) & (c["q"] <= STRESS[1])].groupby("CERT")["DEP"].min()
drop = (100 * (1 - low / base)).dropna()
r0_exact = drop.median()
R0 = round(r0_exact, 1)
print(f"其他存款流失率 r0:對照組 {len(drop)} 家銀行,以 {BASE_Q} 為基準、{STRESS[0]}–{STRESS[1]} 存款最低點之跌幅中位數 = {r0_exact:.2f}%,取 {R0}%")


def cap(L, r):
    return 100 * (L - R0) / (r - R0)


rows = []
for name, (before, after) in SCENARIOS.items():
    r = 100 * (before - after) / before
    row = {"壓力情境": name, "期初(十億美元)": before, "期末(十億美元)": after, "流失率 r(%)": round(r, 1)}
    for L in TOLERANCE:
        row[f"容忍流失 {L}%:占比上限(%)"] = round(cap(L, r), 1)
    rows.append(row)
tab = pd.DataFrame(rows)
tab.to_csv(OUT / "table1_stress_cap.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 200)
print(tab.to_string(index=False))
print("c* = (L − r0) / (r − r0);相關存款餘額取自銀行財報、新聞稿及 S&P Global,見 README")
