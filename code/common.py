from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from linearmodels.panel import PanelOLS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data_raw"
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

H = 4
MIN_CONTROL_ASSET = 1_000_000
SILVERGATE, SIGNATURE, CUSTOMERS, CROSS_RIVER = 27330, 57053, 34444, 58410
CITIZENS_TRUST, SVB = 8033, 24735
TREATED = [SIGNATURE, SILVERGATE, CUSTOMERS, CROSS_RIVER]
BANK_NAME = {SILVERGATE: "Silvergate", SIGNATURE: "Signature", CUSTOMERS: "Customers",
             CROSS_RIVER: "Cross River", CITIZENS_TRUST: "Citizens Trust", SVB: "SVB"}

plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "PingFang TC", "Noto Sans CJK TC",
                                   "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def load_panel(treated=TREATED, end_q=None, usdc_cap=None):
    df = pd.read_csv(OUT / "panel.csv")
    df = df[df["CERT"].isin(treated) | ((df["tier"] == 0) & (df["ASSET"] >= MIN_CONTROL_ASSET))].copy()
    if end_q:
        df = df[df["q"] <= end_q]
    if usdc_cap is not None:
        df["dlusdc"] = df["dlusdc"].clip(upper=usdc_cap)
    df["e"] = df["CERT"].isin(treated).astype(int)
    df["qn"] = pd.PeriodIndex(df["q"], freq="Q").to_timestamp()
    df = df.sort_values(["CERT", "qn"]).set_index(["CERT", "qn"])
    df["x"] = df["e"] * df["dlusdc"]
    df["f"] = df["e"] * df["dffr"]
    df["a"] = df.groupby(level=0)["ln_asset"].shift(1)
    return df


def fit_x(d, bandwidth):
    f = PanelOLS(d["dep"], d.drop(columns="dep"), entity_effects=True, time_effects=True,
                 drop_absorbed=True, check_rank=False).fit(cov_type="kernel", kernel="bartlett",
                                                           bandwidth=bandwidth)
    return {"beta": f.params["x"], "se": f.std_errors["x"], "pval": f.pvalues["x"], "nobs": int(f.nobs)}


def lp(df, y="ln_dep", scale=100, lags=2, extra=None, horizons=range(H + 1)):
    g = df.groupby(level=0)
    yy = df[y] * scale
    base = g[y].shift(1) * scale
    dy = yy - base
    rows = []
    for h in horizons:
        cols = {"dep": yy.groupby(level=0).shift(-h) - base, "x": df["x"], "f": df["f"], "a": df["a"]}
        for k in range(1, lags + 1):
            cols[f"lag{k}"] = dy.groupby(level=0).shift(k)
        for name, s in (extra or {}).items():
            cols[name] = s
        d = pd.DataFrame(cols).dropna()
        r = fit_x(d, h + 1)
        r.update({"h": h, "lo90": r["beta"] - 1.645 * r["se"], "hi90": r["beta"] + 1.645 * r["se"],
                  "n_banks": d.index.get_level_values(0).nunique()})
        rows.append(r)
    return pd.DataFrame(rows)[["h", "beta", "se", "pval", "lo90", "hi90", "nobs", "n_banks"]]
