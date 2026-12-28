"""
Market basket analysis of 9,835 real supermarket baskets.

1. Load data/groceries.csv: one row per basket and item (30 days at one grocery outlet).
2. Keep items that appear in enough baskets to say anything reliable.
3. Count how often every pair shares a basket (one sparse matrix product).
4. Score each pair with support, confidence and lift, and keep the strong ones.
5. Check the pairs on baskets that weren't used to find them.
6. Write data/rules.json, which the explorer page reads.

Run:  python build/build_rules.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

DATA = Path(__file__).resolve().parent.parent / "data"

MIN_BASKETS = 100       # an item must be in at least this many baskets
MIN_PAIR = 40           # a pair must share at least this many baskets
MIN_CONFIDENCE = 0.10   # at least 10% of baskets with A also contain B
MIN_LIFT = 1.5          # and B is at least 1.5 times as likely as average
TOP_PER_PRODUCT = 8


def pair_counts(baskets: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, list[str], int]:
    """Basket x item matrix B (1 if the item is in the basket); B.T @ B counts shared baskets."""
    b_codes, b_index = np.unique(baskets["basket"], return_inverse=True)
    items, i_index = np.unique(baskets["item"], return_inverse=True)
    B = sparse.csr_matrix((np.ones(len(baskets), dtype=np.int64), (b_index, i_index)),
                          shape=(len(b_codes), len(items)))
    B.data[:] = 1
    co = (B.T @ B).toarray()
    return co, np.diag(co).copy(), [str(i) for i in items], len(b_codes)


def score_pairs(co, item_baskets, items, n_baskets, min_pair=MIN_PAIR) -> pd.DataFrame:
    """One row per ordered pair (A -> B) with support, confidence and lift."""
    a, b = np.nonzero(co >= max(min_pair, 1))
    a, b = a[a != b], b[a != b]
    both = co[a, b]
    return pd.DataFrame({
        "a": [items[i] for i in a], "b": [items[i] for i in b], "together": both,
        "support": both / n_baskets,
        "confidence": both / item_baskets[a],
        "lift": both * n_baskets / (item_baskets[a] * item_baskets[b]),
    })


def strong_pairs(baskets: pd.DataFrame, n_baskets: int, keep, min_pair=MIN_PAIR) -> pd.DataFrame:
    """Strong rules, with shares measured against every basket, not only those left after filtering."""
    co, counts, items, _ = pair_counts(baskets[baskets["item"].isin(keep)])
    p = score_pairs(co, counts, items, n_baskets, min_pair)
    return p[(p["confidence"] >= MIN_CONFIDENCE) & (p["lift"] >= MIN_LIFT)]


def holdout_check(df: pd.DataFrame, keep, seed: int = 0) -> dict:
    """Find strong pairs in a random half of the baskets, then measure them in the other half."""
    ids = np.random.default_rng(seed).permutation(df["basket"].unique())
    first = df[df["basket"].isin(ids[: len(ids) // 2])]
    second = df[~df["basket"].isin(ids[: len(ids) // 2])]
    found = strong_pairs(first, first["basket"].nunique(), keep, MIN_PAIR // 2)
    found = found[found["a"] < found["b"]]
    co, counts, items, _ = pair_counts(second[second["item"].isin(keep)])
    pos, n = {x: i for i, x in enumerate(items)}, second["basket"].nunique()
    lifts = np.array([co[pos[r.a], pos[r.b]] * n / (counts[pos[r.a]] * counts[pos[r.b]]) for r in found.itertuples()])
    return {"pairs_found": len(lifts), "still_above_chance": int((lifts > 1).sum()),
            "median_lift_first_half": round(float(found["lift"].median()), 2),
            "median_lift_second_half": round(float(np.median(lifts)), 2)}


def build() -> dict:
    df = pd.read_csv(DATA / "groceries.csv").drop_duplicates(["basket", "item"])
    n = df["basket"].nunique()
    sizes = df.groupby("basket").size()
    counts = df["item"].value_counts()
    keep = sorted(counts[counts >= MIN_BASKETS].index)
    aisle = df.drop_duplicates("item").set_index("item")["aisle"]

    co, item_baskets, items, _ = pair_counts(df[df["item"].isin(keep)])
    pairs = score_pairs(co, item_baskets, items, n)
    strong = strong_pairs(df, n, keep)

    recs = {i: [[r.b, round(r.confidence, 4), round(r.lift, 2), int(r.together)]
                for r in strong[strong["a"] == i].sort_values("lift", ascending=False).head(TOP_PER_PRODUCT).itertuples()]
            for i in items}
    top = strong.assign(key=[tuple(sorted(p)) for p in zip(strong["a"], strong["b"])])
    top = top.sort_values(["lift", "a"], ascending=[False, True]).drop_duplicates("key").head(30)
    bundles = [[r.a, r.b, int(r.together), round(r.lift, 2), round(r.together / counts[r.a], 4),
                round(r.together / counts[r.b], 4)] for r in top.itertuples()]

    # What a shop would recommend if it only looked at the most common partner
    common = pairs.sort_values("confidence").groupby("a").tail(1)
    by_lift = strong.sort_values("lift").groupby("a").tail(1)
    return {
        "meta": {
            "source": "Groceries, arules R package (Hahsler, Hornik and Reutterer, 2006), GPL-3",
            "baskets": int(n), "products_total": int(df["item"].nunique()), "products_analysed": len(items),
            "median_basket_items": float(sizes.median()), "mean_basket_items": round(float(sizes.mean()), 2),
            "single_item_share": round(float((sizes == 1).mean()), 4),
            "pairs_scored": int(len(pairs) // 2),
            "products_with_recommendations": sum(1 for v in recs.values() if v),
            "most_common_partner": {"products": len(common),
                                    "whole_milk": int((common["b"] == "whole milk").sum()),
                                    "different_answers": int(common["b"].nunique())},
            "strongest_partner": {"products": len(by_lift),
                                  "whole_milk": int((by_lift["b"] == "whole milk").sum()),
                                  "different_answers": int(by_lift["b"].nunique())},
            "holdout": holdout_check(df, keep),
            "thresholds": {"min_baskets": MIN_BASKETS, "min_pair": MIN_PAIR,
                           "min_confidence": MIN_CONFIDENCE, "min_lift": MIN_LIFT},
        },
        "products": [[i, i[0].upper() + i[1:], int(counts[i]), str(aisle[i])] for i in items],
        "recs": recs,          # item -> [[other item, confidence, lift, baskets together], ...]
        "bundles": bundles,    # [a, b, together, lift, conf a->b, conf b->a]
    }


def main() -> None:
    data = build()
    (DATA / "rules.json").write_text(json.dumps(data, separators=(",", ":")))
    print(json.dumps(data["meta"], indent=1))
    for a, b, both, lift, ab, ba in data["bundles"]:
        print(f"{both:4d}  {lift:5.2f}x  {ab:.0%}/{ba:.0%}  {a} + {b}")


if __name__ == "__main__":
    main()
