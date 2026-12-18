import numpy as np
import pandas as pd

from common import OUT, load_panel, fit_x, lp

df = load_panel()
g = df.groupby(level=0)
yy = df["ln_dep"] * 100
dy = yy - g["ln_dep"].shift(1) * 100

u = df.reset_index().groupby("qn")["dlusdc"].first().sort_index()
rho = u.autocorr(1)
print(f"USDC 季成長率一階自我相關:{rho:.2f}")

X = pd.concat({"l1": u.shift(1), "l2": u.shift(2)}, axis=1)
X["c"] = 1.0
ok = X.notna().all(axis=1)
coef, *_ = np.linalg.lstsq(X[ok].values, u[ok].values, rcond=None)
pred = pd.Series(X[ok].values @ coef, index=u[ok].index)
surp = u - pred
r2 = 1 - ((u[ok] - pred) ** 2).sum() / ((u[ok] - u[ok].mean()) ** 2).sum()
print(f"AR(2) 配適 R² = {r2:.2f}")
x_surp = df["e"] * df.index.get_level_values(1).map(surp).values


def pretrend(x, k, ctrl_past):
    d = pd.DataFrame({"dep": yy.groupby(level=0).shift(1) - yy.groupby(level=0).shift(1 + k), "x": x,
                      "f": df["f"], "lag1": dy.groupby(level=0).shift(1 + k),
                      "lag2": dy.groupby(level=0).shift(2 + k), "a": g["ln_asset"].shift(1 + k)})
    if ctrl_past:
        for j in range(1, k + 2):
            d[f"xl{j}"] = x.groupby(level=0).shift(j)
    return fit_x(d.dropna(), k + 1)


rows = []
for k in (1, 2, 3):
    rows.append({"test": "事前趨勢(原始 ΔlnUSDC)", "k_or_h": k, **pretrend(df["x"], k, False)})
for k in (1, 2, 3):
    rows.append({"test": "事前趨勢(控制前期 USDC)", "k_or_h": k, **pretrend(df["x"], k, True)})
xs = pd.Series(x_surp, index=df.index)
for k in (1, 2, 3):
    rows.append({"test": "事前趨勢(USDC 意外變動)", "k_or_h": k, **pretrend(xs, k, False)})
df_s = df.copy()
df_s["x"] = xs
for _, r in lp(df_s).iterrows():
    rows.append({"test": "LP(USDC 意外變動)", "k_or_h": int(r["h"]), "beta": r["beta"], "se": r["se"],
                 "pval": r["pval"], "nobs": int(r["nobs"])})
out = pd.DataFrame(rows)
out.to_csv(OUT / "table_A1_pretrend_surprise.csv", index=False, encoding="utf-8-sig")
pd.set_option("display.width", 200)
print(out.round(3).to_string(index=False))
print("事前趨勢之 k 表示衝擊前第 k 季;LP 之 h 表示衝擊後第 h 季")
