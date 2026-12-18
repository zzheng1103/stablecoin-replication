import pandas as pd

from common import (OUT, TREATED, BANK_NAME, SIGNATURE, SILVERGATE, CUSTOMERS, CROSS_RIVER,
                    CITIZENS_TRUST, SVB, load_panel, lp)

rows = []


def add(label, r, outcome="ln_dep"):
    for _, x in r.iterrows():
        rows.append({"spec": label, "outcome": outcome, **x.to_dict()})


df = load_panel()
add("主規格", lp(df))
add("加入規模×利率、規模×USDC", lp(df, extra={"size_x_ffr": df["a"] * df["dffr"],
                                          "size_x_usdc": df["a"] * df["dlusdc"]}))
for k in range(5):
    add(f"落後期數 {k}", lp(df, lags=k))
xl = df["x"].groupby(level=0)
add("控制前兩季 D×ΔlnUSDC", lp(df, extra={"xl1": xl.shift(1), "xl2": xl.shift(2)}))

add("6 家樣本(加入 SVB、Citizens Trust)", lp(load_panel(TREATED + [CITIZENS_TRUST, SVB])))
add("排除 2023 年倒閉銀行(4 家樣本:Customers、Cross River)", lp(load_panel([CUSTOMERS, CROSS_RIVER])))
add("排除 2023 年倒閉銀行(6 家樣本:Citizens Trust、Customers、Cross River)",
    lp(load_panel([CITIZENS_TRUST, CUSTOMERS, CROSS_RIVER])))
add("僅用 2022Q4 以前", lp(load_panel(end_q="2022Q4")))
add("USDC 成長上限截為 60%", lp(load_panel(usdc_cap=60)))

hc = load_panel([SIGNATURE, SILVERGATE], end_q="2022Q4")
for y, s in [("ln_dep", 100), ("cash_share", 1), ("loan_share", 1)]:
    add("高集中度兩家(Silvergate、Signature;樣本至 2022Q4)", lp(hc, y, s), y)
add("高集中度兩家(Silvergate、Signature;全樣本對照組)", lp(load_panel([SIGNATURE, SILVERGATE])))
for cert in [SILVERGATE, SIGNATURE, CUSTOMERS, CROSS_RIVER]:
    add(f"個別銀行:{BANK_NAME[cert]}", lp(load_panel([cert])))

out = pd.DataFrame(rows)
out.to_csv(OUT / "table_robustness_full.csv", index=False, encoding="utf-8-sig")
h2 = out[out["h"] == 2][["spec", "outcome", "beta", "se", "pval", "nobs"]]
h2.to_csv(OUT / "table_A2_robustness_h2.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 200)
print(h2.round(3).to_string(index=False))
print("\n個別銀行與高集中度之各期估計:")
sel = out[out["spec"].str.startswith(("個別", "高集中"))]
print(sel[["spec", "outcome", "h", "beta", "pval"]].round(3).to_string(index=False))
