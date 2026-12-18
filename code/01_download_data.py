import os
import time
import requests
import pandas as pd

OUT = "data_raw"
START_YEAR = 2019
END_YEAR = 2026
FDIC_KEY = os.environ.get("FDIC_API_KEY", "")
FDIC_FIELDS = "CERT,REPDTE,ASSET,DEP,DEPDOM,LNLSNET,CHBAL,EQ"

os.makedirs(OUT, exist_ok=True)


def get_json(url, params=None):
    for i in range(3):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 200:
            return r.json()
        print("HTTP", r.status_code, r.text[:300])
        time.sleep(3)
    raise RuntimeError(f"下載失敗: {url}")


def download_stablecoin():
    js = get_json("https://stablecoins.llama.fi/stablecoincharts/all")
    rows = []
    for d in js:
        tot = d.get("totalCirculatingUSD", {}) or {}
        rows.append({"date": pd.to_datetime(int(d["date"]), unit="s"),
                     "sc_usd": tot.get("peggedUSD")})
    df = pd.DataFrame(rows).dropna()
    df.to_csv(f"{OUT}/stablecoin_daily.csv", index=False)
    print("穩定幣市值:", len(df), "天,", df["date"].min().date(), "到", df["date"].max().date())


def download_usdc():
    js = get_json("https://stablecoins.llama.fi/stablecoins", {"includePrices": "false"})
    assets = js.get("peggedAssets", [])
    hit = [a for a in assets if str(a.get("symbol", "")).upper() == "USDC"]
    if not hit:
        raise RuntimeError("找不到 USDC 的 id,請到 DefiLlama 網站確認")
    sid = hit[0]["id"]
    print("USDC 在 DefiLlama 的 id:", sid)
    js = get_json("https://stablecoins.llama.fi/stablecoincharts/all", {"stablecoin": sid})
    rows = []
    for d in js:
        tot = d.get("totalCirculatingUSD", {}) or {}
        rows.append({"date": pd.to_datetime(int(d["date"]), unit="s"),
                     "usdc_usd": tot.get("peggedUSD")})
    df = pd.DataFrame(rows).dropna()
    df.to_csv(f"{OUT}/usdc_daily.csv", index=False)
    print("USDC:", len(df), "天,", df["date"].min().date(), "到", df["date"].max().date())


def download_fred(series):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
    df = pd.read_csv(url)
    df.columns = ["date", series]
    df.to_csv(f"{OUT}/fred_{series}.csv", index=False)
    print(series, ":", len(df), "筆")


def quarter_ends():
    out = []
    for y in range(START_YEAR, END_YEAR + 1):
        for md in ["0331", "0630", "0930", "1231"]:
            out.append(f"{y}{md}")
    return out


def download_fdic_financials():
    url = "https://api.fdic.gov/banks/financials"
    frames = []
    for q in quarter_ends():
        offset = 0
        got = []
        while True:
            params = {"filters": f"REPDTE:{q}", "fields": FDIC_FIELDS,
                      "limit": 10000, "offset": offset, "format": "json"}
            if FDIC_KEY:
                params["api_key"] = FDIC_KEY
            js = get_json(url, params)
            data = [d["data"] for d in js.get("data", [])]
            got += data
            total = js.get("meta", {}).get("total", 0)
            offset += 10000
            if offset >= total or not data:
                break
        if not got:
            print(q, "尚無資料,跳過")
            continue
        frames.append(pd.DataFrame(got))
        print(q, ":", len(got), "家銀行")
        time.sleep(0.5)
    df = pd.concat(frames, ignore_index=True)
    missing = [f for f in FDIC_FIELDS.split(",") if f not in df.columns]
    if missing:
        print("注意:這些欄位沒抓到,請查 FDIC 欄位表:", missing)
    df.to_csv(f"{OUT}/fdic_financials.csv", index=False)


def download_fdic_institutions():
    url = "https://api.fdic.gov/banks/institutions"
    rows, offset = [], 0
    while True:
        params = {"fields": "CERT,NAME,CITY,STALP,ACTIVE", "limit": 10000,
                  "offset": offset, "format": "json"}
        if FDIC_KEY:
            params["api_key"] = FDIC_KEY
        js = get_json(url, params)
        data = [d["data"] for d in js.get("data", [])]
        rows += data
        offset += 10000
        if offset >= js.get("meta", {}).get("total", 0) or not data:
            break
    pd.DataFrame(rows).to_csv(f"{OUT}/fdic_institutions.csv", index=False)
    print("銀行名冊:", len(rows), "家")


if __name__ == "__main__":
    download_stablecoin()
    download_usdc()
    download_fred("FEDFUNDS")
    download_fdic_institutions()
    download_fdic_financials()
    print("完成,檔案在", OUT)
