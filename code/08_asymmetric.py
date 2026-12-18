import numpy as np
import pandas as pd
from linearmodels.panel import PanelOLS
from scipy.stats import norm

from common import OUT, H, load_panel

df = load_panel()
df["x_up"] = df["e"] * df["dlusdc"].clip(lower=0)
df["x_down"] = df["e"] * df["dlusdc"].clip(upper=0)
g = df.groupby(level=0)
yy = df["ln_dep"] * 100
base = g["ln_dep"].shift(1) * 100
dy = yy - base

rows = []
for h in range(H + 1):
    d = pd.DataFrame({"dep": yy.groupby(level=0).shift(-h) - base, "x_up": df["x_up"], "x_down": df["x_down"],
                      "f": df["f"], "lag1": dy.groupby(level=0).shift(1), "lag2": dy.groupby(level=0).shift(2),
                      "a": df["a"]}).dropna()
    f = PanelOLS(d["dep"], d.drop(columns="dep"), entity_effects=True, time_effects=True, drop_absorbed=True,
                 check_rank=False).fit(cov_type="kernel", kernel="bartlett", bandwidth=h + 1)
    b, V = f.params, f.cov
    diff = b["x_down"] - b["x_up"]
    se = np.sqrt(V.loc["x_down", "x_down"] + V.loc["x_up", "x_up"] - 2 * V.loc["x_down", "x_up"])
    q = d.index.get_level_values(1)
    rows.append({"h": h, "beta_up": b["x_up"], "se_up": f.std_errors["x_up"], "beta_down": b["x_down"],
                 "se_down": f.std_errors["x_down"], "down_minus_up": diff, "p_diff": 2 * (1 - norm.cdf(abs(diff / se))),
                 "n_down_quarters": int(pd.Series(d["x_down"] < 0).groupby(q).any().sum())})
out = pd.DataFrame(rows)
out.to_csv(OUT / "table_asymmetric.csv", index=False, encoding="utf-8-sig")
print(out.round(3).to_string(index=False))
