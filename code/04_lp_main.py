import pandas as pd
import matplotlib.pyplot as plt

from common import OUT, load_panel, lp

df = load_panel()
n_t = df.loc[df["e"] == 1].index.get_level_values(0).nunique()
n_c = df.loc[df["e"] == 0].index.get_level_values(0).nunique()
print(f"往來銀行 {n_t} 家,對照銀行 {n_c} 家")

res = []
for y, scale in [("ln_dep", 100), ("cash_share", 1), ("loan_share", 1)]:
    r = lp(df, y, scale)
    r.insert(0, "outcome", y)
    res.append(r)
    print(f"\n--- {y} ---")
    print(r.round(3).to_string(index=False))
res = pd.concat(res)
res.to_csv(OUT / "table_lp_main.csv", index=False, encoding="utf-8-sig")

r = res[res["outcome"] == "ln_dep"]
plt.rcParams["font.size"] = 12
fig, ax = plt.subplots(figsize=(9, 2.9))
ax.fill_between(r["h"], r["lo90"], r["hi90"], alpha=0.22, color="#1f4e79", label="90% 信賴區間")
ax.plot(r["h"], r["beta"], marker="o", color="#1f4e79", lw=2, label="估計值")
ax.axhline(0, color="gray", lw=0.8)
for h, b in zip(r["h"], r["beta"]):
    ax.annotate(f"{b:.2f}", (h, b), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=12)
ax.set_xticks(range(5))
ax.set_xlabel("USDC 變動後的季數 h")
ax.set_ylabel("存款相對變動 (%)")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="lower right", ncol=2)
fig.tight_layout()
fig.savefig(OUT / "fig2_lp_deposit.png", dpi=200)
print("\n已輸出 output/table_lp_main.csv、output/fig2_lp_deposit.png")
