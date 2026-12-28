import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "build"))
import build_rules as b  # noqa: E402


def toy_baskets():
    # 10 baskets. A and B together in 4; A alone in 1; B alone in 1; C in 5 (with A in 1).
    rows = []
    for i in range(4):
        rows += [(f"i{i}", "A"), (f"i{i}", "B")]
    rows += [("i4", "A"), ("i4", "C"), ("i5", "B")]
    rows += [(f"i{i}", "C") for i in range(6, 10)]
    return pd.DataFrame(rows, columns=["basket", "item"])


def test_pair_counts():
    co, item_baskets, items, n = b.pair_counts(toy_baskets())
    assert n == 10 and items == ["A", "B", "C"]
    assert list(item_baskets) == [5, 5, 5]
    assert co[0, 1] == 4 and co[0, 2] == 1 and co[1, 2] == 0


def test_support_confidence_lift():
    co, item_baskets, items, n = b.pair_counts(toy_baskets())
    pairs = b.score_pairs(co, item_baskets, items, n, min_pair=1).set_index(["a", "b"])
    ab = pairs.loc[("A", "B")]
    assert ab["together"] == 4
    assert ab["support"] == pytest.approx(0.4)
    assert ab["confidence"] == pytest.approx(0.8)          # 4 of A's 5 baskets
    assert ab["lift"] == pytest.approx(0.8 / 0.5)          # B is in half of all baskets
    ac = pairs.loc[("A", "C")]
    assert ac["lift"] == pytest.approx(0.2 / 0.5)          # below 1: bought together less than chance
    assert ("B", "C") not in pairs.index                    # never together


def test_min_pair_filter():
    co, item_baskets, items, n = b.pair_counts(toy_baskets())
    pairs = b.score_pairs(co, item_baskets, items, n, min_pair=2)
    assert set(zip(pairs["a"], pairs["b"])) == {("A", "B"), ("B", "A")}


def test_shares_use_every_basket():
    # Dropping rare item C must not shrink the total that lift is measured against.
    strong = b.strong_pairs(toy_baskets(), 10, ["A", "B"], min_pair=1)
    assert strong.set_index(["a", "b"]).loc[("A", "B"), "lift"] == pytest.approx(1.6)


def test_data_file():
    df = pd.read_csv(b.DATA / "groceries.csv")
    assert df["basket"].nunique() == 9835 and df["item"].nunique() == 169
    assert not df.duplicated(["basket", "item"]).any()
