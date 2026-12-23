"""
Market basket analysis: which products are bought together?

Pipeline:
  1. Load (once) about 1 million invoice lines from a UK online gift retailer
     (UCI Online Retail II, December 2009 to December 2011).
  2. Clean: drop cancellations, returns, zero prices and non-product lines
     (postage, fees, manual adjustments). Each invoice is one basket.
  3. Keep products that appear in enough baskets to say anything reliable.
  4. Count how often every pair of products shares a basket (a sparse
     matrix product does this for all pairs at once).
  5. Score each pair with support, confidence and lift, and keep the strong ones.
  6. Write data/rules.json, which the explorer page reads.

Run:  python build/build_rules.py
"""

from __future__ import annotations

import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_FILE = DATA_DIR / "online_retail_II.xlsx"
CACHE = DATA_DIR / "transactions.pkl"
OUT_FILE = DATA_DIR / "rules.json"
DATA_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

NON_PRODUCT = {"POST", "DOT", "M", "BANK CHARGES", "AMAZONFEE", "ADJUST", "ADJUST2",
               "TEST001", "TEST002", "C2", "D", "CRUK", "PADS", "B", "S", "GIFT"}
MIN_BASKETS = 150       # a product must be in at least this many baskets
MIN_PAIR = 60           # a pair must share at least this many baskets
MIN_CONFIDENCE = 0.10   # at least 10% of baskets with A also contain B
MIN_LIFT = 2.0          # and B is at least twice as likely as average
TOP_PER_PRODUCT = 8


def download_data() -> None:
    if RAW_FILE.exists():
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(DATA_URL) as resp:
        payload = resp.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        name = next(n for n in zf.namelist() if n.lower().endswith(".xlsx"))
        RAW_FILE.write_bytes(zf.read(name))


def load_raw() -> pd.DataFrame:
    if CACHE.exists():
        return pd.read_pickle(CACHE)
    download_data()
    sheets = pd.read_excel(RAW_FILE, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    df = pd.concat(sheets.values(), ignore_index=True)
    df.to_pickle(CACHE)
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={"Invoice": "invoice", "StockCode": "item", "Description": "name",
                            "Quantity": "qty", "Price": "price"})
    df = df[~df["invoice"].astype(str).str.startswith("C")]
    df = df[(df["qty"] > 0) & (df["price"] > 0)]
    df["item"] = df["item"].astype(str).str.upper().str.strip()
    df = df[~df["item"].isin(NON_PRODUCT)]
    df = df[df["item"].str.match(r"^\d")]          # product codes start with a digit
    df["revenue"] = df["qty"] * df["price"]
    return df[["invoice", "item", "name", "qty", "revenue"]]


def product_names(df: pd.DataFrame) -> pd.Series:
    """The most common description for each stock code, tidied to title case."""
    names = (df.dropna(subset=["name"])
             .groupby("item")["name"].agg(lambda s: s.str.strip().value_counts().index[0]))
    return names.str.title().str.replace(r"\s+", " ", regex=True).str.rstrip(" .,")


def pair_counts(baskets: pd.DataFrame) -> tuple[sparse.csr_matrix, np.ndarray, list[str], int]:
    """Basket x item matrix B (1 if the item is in the basket); B.T @ B counts shared baskets."""
    inv_codes, inv_index = np.unique(baskets["invoice"], return_inverse=True)
    item_codes, item_index = np.unique(baskets["item"], return_inverse=True)
    B = sparse.csr_matrix((np.ones(len(baskets), dtype=np.int32), (inv_index, item_index)),
                          shape=(len(inv_codes), len(item_codes)))
    B.data[:] = 1
    co = (B.T @ B).tocsr()
    item_baskets = np.asarray(B.sum(axis=0)).ravel()
    return co, item_baskets, list(item_codes), len(inv_codes)


def score_pairs(co: sparse.csr_matrix, item_baskets: np.ndarray, items: list[str], n_baskets: int,
                min_pair: int = MIN_PAIR) -> pd.DataFrame:
    """One row per ordered pair (A -> B) with support, confidence and lift."""
    coo = sparse.triu(co, k=1).tocoo()
    keep = coo.data >= min_pair
    a, b, n_ab = coo.row[keep], coo.col[keep], coo.data[keep].astype(float)
    rows = []
    for x, y in ((a, b), (b, a)):
        n_x, n_y = item_baskets[x], item_baskets[y]
        rows.append(pd.DataFrame({
            "a": [items[i] for i in x], "b": [items[i] for i in y], "together": n_ab.astype(int),
            "support": n_ab / n_baskets,
            "confidence": n_ab / n_x,
            "lift": (n_ab / n_x) / (n_y / n_baskets),
        }))
    return pd.concat(rows, ignore_index=True)


def build() -> dict:
    df = clean(load_raw())
    names = product_names(df)
    baskets = df[["invoice", "item"]].drop_duplicates()
    sizes = baskets.groupby("invoice").size()
    counts = baskets["item"].value_counts()
    keep_items = counts[counts >= MIN_BASKETS].index
    baskets = baskets[baskets["item"].isin(keep_items)]

    co, item_baskets, items, n_baskets = pair_counts(baskets)
    pairs = score_pairs(co, item_baskets, items, n_baskets)
    strong = pairs[(pairs["confidence"] >= MIN_CONFIDENCE) & (pairs["lift"] >= MIN_LIFT)]

    revenue = df[df["item"].isin(keep_items)].groupby("item")["revenue"].sum()
    products = []
    recs = {}
    for code in items:
        r = (strong[strong["a"] == code]
             .sort_values(["confidence", "lift"], ascending=False)
             .head(TOP_PER_PRODUCT))
        recs[code] = [[row.b, round(row.confidence, 4), round(row.lift, 2), int(row.together)]
                      for row in r.itertuples()]
        products.append([code, names.get(code, code), int(counts[code]), round(float(revenue.get(code, 0)), 2)])

    # Top bundles: unordered pairs, ranked by how often they're bought together, among strong pairs.
    und = strong[strong["a"] < strong["b"]].copy()
    und["conf_ba"] = und.apply(lambda r: r.together / counts[r.b], axis=1)
    top = und.sort_values("together", ascending=False).head(30)
    bundles = [[r.a, r.b, int(r.together), round(r.lift, 2), round(r.confidence, 4), round(r.conf_ba, 4)]
               for r in top.itertuples()]

    with_rec = sum(1 for v in recs.values() if v)
    return {
        "meta": {
            "source": "UCI Online Retail II (Chen, 2019), CC BY 4.0",
            "baskets": int(sizes.size), "baskets_analysed": int(n_baskets),
            "products_total": int(df["item"].nunique()), "products_analysed": len(items),
            "median_basket_items": float(sizes.median()),
            "pairs_scored": int(len(pairs) // 2), "strong_rules": int(len(strong)),
            "products_with_recommendations": with_rec,
            "thresholds": {"min_baskets": MIN_BASKETS, "min_pair": MIN_PAIR,
                           "min_confidence": MIN_CONFIDENCE, "min_lift": MIN_LIFT},
        },
        "products": products,      # [code, name, baskets, revenue]
        "recs": recs,              # code -> [[other code, confidence, lift, baskets together], ...]
        "bundles": bundles,        # [a, b, together, lift, conf a->b, conf b->a]
    }


def main() -> None:
    data = build()
    OUT_FILE.write_text(json.dumps(data, separators=(",", ":")))
    print(f"Wrote {OUT_FILE} ({OUT_FILE.stat().st_size / 1024:.0f} KB)")
    print(json.dumps(data["meta"], indent=1))
    names = {p[0]: p[1] for p in data["products"]}
    for a, b, n, lift, cab, cba in data["bundles"][:15]:
        print(f"{n:5d}  lift {lift:5.1f}  {cab:.0%}/{cba:.0%}  {names[a]}  +  {names[b]}")


if __name__ == "__main__":
    main()
