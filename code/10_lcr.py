import pandas as pd

from common import OUT

HQLA0 = 9945.64121
NCO0 = 9255.02521
LCR0 = HQLA0 / NCO0
RUNOFF = {
    "非營運存款": 0.40,
    "Silvergate 歷史情境": (11.9 - 3.8) / 11.9,
    "Signature 歷史情境": (16.52 - 4.0) / 16.52,
    "金融機構存款": 1.00,
}
print(f"兆豐銀行 2026Q2:HQLA = {HQLA0:,.1f} 億元,淨現金流出 = {NCO0:,.1f} 億元,LCR0 = {100 * LCR0:.2f}%")

rows = []
for name, r in RUNOFF.items():
    lam = r * LCR0
    rows.append({"情境": name, "存款流失率(%)": round(100 * r), "所需 HQLA 占新增存款比率(%)": round(100 * lam, 1),
                 "最多可供放款比例(%)": round(max(0.0, 100 * (1 - lam)), 1)})
tab = pd.DataFrame(rows)
tab.to_csv(OUT / "table2_lcr.csv", index=False, encoding="utf-8-sig")
print(tab.to_string(index=False))
print("λ = r × LCR0,由 (HQLA0 + λD) / (NCO0 + rD) = LCR0 解出")

ex = []
for D in (1000,):
    for share_hqla in (0.5, 0.0):
        ex.append({"新增存款 D(億元)": D, "放入 HQLA 比例": share_hqla, "流失率": "100%",
                   "LCR1(%)": round(100 * (HQLA0 + share_hqla * D) / (NCO0 + 1.0 * D), 1)})
ex = pd.DataFrame(ex)
ex.to_csv(OUT / "table_lcr_example.csv", index=False, encoding="utf-8-sig")
print(ex.to_string(index=False))
