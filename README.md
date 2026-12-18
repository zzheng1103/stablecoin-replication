# 不發幣，做通路：重現資料包

2026 TABF 前瞻金融研究競賽，團隊「財政幣贏」（國立政治大學）書面報告之重現程式與資料。

本資料包可由原始資料重現報告中的所有實證結果：局部投影法估計（圖 2）、壓力測試（表 1）、LCR 情境分析（表 2），以及附錄 A 的穩健性檢定（表 A1、A2）。

## 快速開始

```bash
pip install -r requirements.txt
python run_all.py
```

所有結果輸出至 `output/`。在一般筆電上全部跑完約需 3–5 分鐘，其中安慰劑檢定（重抽 500 次）最花時間。

程式請在資料包根目錄執行。若要單獨執行某一步，例如：

```bash
python code/04_lp_main.py
python code/05_placebo.py main
```

## 資料夾結構

```
├── run_all.py               依序執行 03–10
├── requirements.txt
├── data_raw/                原始資料（已下載，可直接使用）
│   ├── fdic_financials.csv      FDIC 銀行季報（2019Q1–2026Q3）
│   ├── fdic_institutions.csv    FDIC 銀行基本資料
│   ├── usdc_daily.csv           USDC 每日流通量（DefiLlama）
│   ├── stablecoin_daily.csv     穩定幣總流通量（DefiLlama）
│   ├── fred_FEDFUNDS.csv        聯邦基金利率（FRED，月資料）
│   └── exposed_banks.csv        往來銀行名單、FDIC 編號與來源
├── code/
│   ├── common.py                共用設定、樣本篩選與 LP 估計函式
│   ├── 01_download_data.py      重新下載原始資料（選用）
│   ├── 02_find_exposed_banks.py 由 FDIC 資料查找往來銀行編號（選用）
│   ├── 03_build_panel.py        建構銀行季度追蹤資料
│   ├── 04_lp_main.py            主規格 LP 估計與圖 2
│   ├── 05_placebo.py            安慰劑檢定（隨機化推論）
│   ├── 06_robustness.py         規格與樣本調整（表 A2）
│   ├── 07_pretrend_surprise.py  事前趨勢與 USDC 意外變動（表 A1）
│   ├── 08_asymmetric.py         USDC 漲跌不對稱檢定（表 A1）
│   ├── 09_stress_test.py        壓力測試與集中度上限（表 1）
│   └── 10_lcr.py                LCR 情境分析（表 2）
└── output/                  執行後產生
```

## 報告內容與程式對照

| 報告位置 | 內容 | 程式 | 輸出檔 |
|---|---|---|---|
| 3.1 節、圖 2 | 主規格 LP：β<sup>h</sup> = 0.15、0.27、0.35、0.31、0.29 | `04_lp_main.py` | `fig2_lp_deposit.png`、`table_lp_main.csv` |
| 4 節 | 樣本規模（往來銀行 4 家、對照銀行 1,186 家） | `04_lp_main.py` | 螢幕輸出 |
| 3.2 節、表 1 | 其他存款流失率 r<sub>0</sub> = 2.4%、三種情境之集中度上限 | `09_stress_test.py` | `table1_stress_cap.csv` |
| 3.3 節、表 2 | 維持 LCR 所需 HQLA 配置比例 | `10_lcr.py` | `table2_lcr.csv` |
| 表 A1 | 安慰劑檢定（p < 0.002） | `05_placebo.py main` | `table_placebo_main.csv` |
| 表 A1 | 事前趨勢、控制前期 USDC、USDC 意外變動 | `07_pretrend_surprise.py` | `table_A1_pretrend_surprise.csv` |
| 表 A1 | 不對稱檢定 | `08_asymmetric.py` | `table_asymmetric.csv` |
| 表 A2 | 各項規格與樣本調整、個別銀行、高集中度 | `06_robustness.py` | `table_A2_robustness_h2.csv`、`table_robustness_full.csv` |
| 表 A2 | 6 家樣本、高集中度之安慰劑檢定 | `05_placebo.py six`、`05_placebo.py high_conc` | `table_placebo_six.csv`、`table_placebo_high_conc.csv` |

## 模型

主規格（報告式 (1)）：

y<sub>i,t+h</sub> − y<sub>i,t−1</sub> = α<sub>i</sub><sup>h</sup> + δ<sub>t</sub><sup>h</sup> + β<sup>h</sup>(D<sub>i</sub> × ΔlnUSDC<sub>t</sub>) + γ<sup>h</sup>(D<sub>i</sub> × ΔFFR<sub>t</sub>) + Σ<sub>k=1,2</sub> ρ<sub>k</sub><sup>h</sup> Δy<sub>i,t−k</sub> + θ<sup>h</sup> ln A<sub>i,t−1</sub> + ε<sub>i,t+h</sub>，h = 0, …, 4

- y<sub>i,t</sub> = 100 × ln（總存款）
- ΔlnUSDC<sub>t</sub>：USDC 季底流通量之對數差分 × 100
- ΔFFR<sub>t</sub>：聯邦基金利率季平均值之一階差分（百分點）
- 銀行與時間固定效果；Driscoll-Kraay 標準誤（Bartlett kernel，頻寬 h + 1）
- 估計套件：`linearmodels.PanelOLS`

## 樣本建構

- **期間**：2019Q1–2026Q3，共 31 季。
- **往來銀行（D<sub>i</sub> = 1）**：Signature、Silvergate、Customers、Cross River（FDIC CERT 57053、27330、34444、58410）。名單與依據見 `data_raw/exposed_banks.csv`。
- **對照組（D<sub>i</sub> = 0）**：總資產達 10 億美元以上之其他銀行（以銀行季觀察值篩選）。
- **排除合併事件**：對照組中，任一季總資產對數變動絕對值超過 0.4 之銀行，整家排除。
- **Flagstar Bank** 排除（2022 年 12 月併入 NYCB，2023 年 3 月承接 Signature 存款）。
- **Silvergate、Signature** 樣本期間截至 2022Q4（2023 年 3 月清算、接管）。

## 壓力測試參數

| 情境 | 依據 | 期初 → 期末（十億美元） | 流失率 |
|---|---|---|---|
| 溫和 | Signature 加密資產相關存款，2022Q3 → 2022Q4（FTX 事件） | 25.14 → 17.79 | 29% |
| 嚴重 | Silvergate 數位資產客戶存款，2022Q3 → 2022Q4 | 11.9 → 3.8 | 68% |
| 極端 | Signature 加密資產相關存款，2023/3/8 → 接管時 | 16.52 → 約 4.0 | 76% |

資料來源：Signature Bank 2022 年第 4 季財報新聞稿（2023/1/17）與 2023/3/8 營運更新新聞稿；Silvergate Bank 2022 年第 4 季財報；S&P Global Market Intelligence 報導。

其他存款流失率 r<sub>0</sub>：以 2022Q2 為基準，計算對照組每家銀行於 2022Q3–2023Q2 存款最低點的跌幅，取中位數（2.37%，報告取 2.4%）。

LCR 起始值：兆豐銀行 2026 年第 2 季關鍵指標（HQLA 9,945.6 億元、淨現金流出 9,255.0 億元、LCR 107.46%）。

## 重新下載原始資料（選用）

`data_raw/` 已附上分析使用的資料（下載日：2026 年 12 月 10 日）。如需重新下載：

```bash
export FDIC_API_KEY=你的金鑰    # 選填；未設定也可下載，但可能較慢
python code/01_download_data.py
```

DefiLlama 與 FRED 資料會持續更新，重新下載後的最近期數值可能與報告略有差異。`exposed_banks.csv` 為人工確認後的名單；`02_find_exposed_banks.py` 只產生候選清單（`output/exposed_banks_candidates.csv`），不會覆寫它。

## 注意事項

- 安慰劑檢定使用固定隨機種子（20261215），結果可完全重現。
- 圖中文字使用中文字型；若系統沒有微軟正黑體或 PingFang，圖片中的中文可能顯示為方框，不影響數值結果。
- 實證結果宜解讀為往來銀行存款對穩定幣市場變動的**敏感度**，而非嚴格的因果效果，說明見報告附錄 A。

## 引用

財政幣贏（鄭御良、林品妤、高雅貞、周沛岑；指導教授：朱琇妍）。2026。《不發幣，做通路：兆豐承接企業美元穩定幣收付的經營策略與量化風控》。TABF 前瞻金融研究競賽書面報告。
