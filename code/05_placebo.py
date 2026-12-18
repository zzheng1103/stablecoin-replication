import sys
import time

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from linearmodels.panel import PanelOLS

from common import OUT, TREATED, SIGNATURE, SILVERGATE, CITIZENS_TRUST, SVB, load_panel

N_PERM = 500
SEED = 20261215
HP = 2
SPECS = {
    "main": ("主規格:往來銀行 4 家", TREATED, None, ["ln_dep"]),
    "six": ("6 家樣本", TREATED + [CITIZENS_TRUST, SVB], None, ["ln_dep"]),
    "high_conc": ("高集中度 2 家(樣本至 2022Q4)", [SIGNATURE, SILVERGATE], "2022Q4",
                  ["ln_dep", "cash_share", "loan_share"]),
}
SCALE = {"ln_dep": 100, "cash_share": 1, "loan_share": 1}
spec = sys.argv[1] if len(sys.argv) > 1 else "main"
name, treated, end_q, outcomes = SPECS[spec]

df = load_panel(treated, end_q=end_q)
true_banks = df.loc[df["e"] == 1].index.get_level_values(0).unique()
nq = df.groupby(level=0).size()
min_q = int(nq.loc[true_banks].min())
pool = nq[(nq >= min_q) & (~nq.index.isin(true_banks))].index
print(f"[{name}] 往來銀行 {len(true_banks)} 家,抽樣池 {len(pool)} 家,重抽 {N_PERM} 次,h = {HP}")

prep = {}
for y in outcomes:
    s = SCALE[y]
    g = df.groupby(level=0)
    yy = df[y] * s
    base = g[y].shift(1) * s
    dy = yy - base
    prep[y] = pd.DataFrame({"dep": yy.groupby(level=0).shift(-HP) - base,
                            "lag1": dy.groupby(level=0).shift(1), "lag2": dy.groupby(level=0).shift(2),
                            "a": df["a"], "dlusdc": df["dlusdc"], "dffr": df["dffr"]}).dropna()


def beta_for(d, banks):
    e = d.index.get_level_values(0).isin(banks).astype(float)
    X = pd.DataFrame({"x": e * d["dlusdc"], "f": e * d["dffr"], "lag1": d["lag1"], "lag2": d["lag2"],
                      "a": d["a"]}, index=d.index)
    p = PanelOLS(d["dep"], X, entity_effects=True, time_effects=True, drop_absorbed=True,
                 check_rank=False).fit().params
    return p.get("x", np.nan)


true_beta = {y: beta_for(d, true_banks) for y, d in prep.items()}
ctrl = {y: d[d.index.get_level_values(0).isin(pool)] for y, d in prep.items()}
rng = np.random.default_rng(SEED)
draws = {y: [] for y in prep}
t0 = time.time()
for i in range(N_PERM):
    fake = rng.choice(pool, size=len(true_banks), replace=False)
    for y, d in ctrl.items():
        draws[y].append(beta_for(d, fake))
    if (i + 1) % 100 == 0:
        print(f"  {i + 1}/{N_PERM},{time.time() - t0:.0f} 秒")

rows = []
for y, b in true_beta.items():
    p = np.array(draws[y])
    p = p[~np.isnan(p)]
    rows.append({"spec": spec, "outcome": y, "h": HP, "true_beta": b, "placebo_mean": p.mean(),
                 "placebo_sd": p.std(), "n_exceed": int((np.abs(p) >= abs(b)).sum()), "n_draws": len(p),
                 "perm_p_two_sided": (np.abs(p) >= abs(b)).mean()})
out = pd.DataFrame(rows)
out.to_csv(OUT / f"table_placebo_{spec}.csv", index=False, encoding="utf-8-sig")
print(out.round(4).to_string(index=False))
print("perm_p = 0 代表 500 次中無一次超過,報告寫作 p < 0.002")

fig, axes = plt.subplots(1, len(outcomes), figsize=(5 * len(outcomes), 3.8), squeeze=False)
for ax, y in zip(axes[0], outcomes):
    ax.hist(draws[y], bins=30, color="#b0b7c3")
    ax.axvline(true_beta[y], color="#c0504d", lw=2)
    ax.set_title(f"{y}:真實 β = {true_beta[y]:.3f}")
    ax.set_xlabel(f"隨機抽 {len(true_banks)} 家對照銀行之 β")
fig.suptitle(f"安慰劑檢定:{name}(h = {HP},重抽 {N_PERM} 次)")
fig.tight_layout()
fig.savefig(OUT / f"fig_placebo_{spec}.png", dpi=200)
