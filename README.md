# Frequently Bought Together: what really goes with what in a supermarket basket

**Business question:** a shop wants to suggest "goes well with" items. If it simply counts what people buy together, does it get useful suggestions?

**Answer in one line:** no. Counting says milk goes with almost everything: it is the most common partner for **58 of 79 items**, because it is in 26% of all baskets. Measuring pairs against chance gives **33 different answers** instead of 5, and pairs that make sense: beef with root vegetables, berries with cream, flour with sugar.

![The explorer](docs/explorer.png)

## Key findings

From 9,835 real baskets over 30 days at one grocery outlet:

| Item | Goes with | Baskets with both | Share of the item's baskets | Lift |
|---|---|---:|---:|---:|
| Flour | Sugar | 49 | 29% | 8.5× |
| Ham | White bread | 50 | 20% | 4.6× |
| Berries | Whipped or sour cream | 89 | 27% | 3.8× |
| Chicken | Frozen vegetables | 66 | 16% | 3.3× |
| Beef | Root vegetables | 171 | 33% | 3.0× |

- **Popular isn't the same as linked.** Milk and soda share 394 baskets, one of the highest counts, but that is slightly *less* than chance would give (0.9×).
- **The pairs hold up.** Pairs found in a random half of the baskets were checked in the other half: 345 of 349 were still above chance, with a typical lift of 1.8× against 1.9×.
- **Baskets are small.** A typical one has 3 items, and 22% have only one.

## How it works

1. Keep the 88 items found in at least 100 baskets.
2. Count every pair with one sparse matrix product.
3. Score each pair. **Confidence** is the share of A's baskets that also have B. **Lift** is that share divided by B's share of all baskets.
4. Keep pairs with at least 40 shared baskets, confidence of 10% or more and lift of 1.5 or more, ranked by lift.
5. Write `data/rules.json`, which the page reads. The page is plain JavaScript with no libraries.

## Run it

```bash
pip install -r requirements.txt
python build/build_rules.py     # rebuilds data/rules.json
python3 -m http.server 8000     # then open http://localhost:8000
pytest && npm test
```

## Limits

- One outlet, 30 days, and data published in 2006 or earlier. Another shop needs its own baskets.
- Items are grouped into 169 types ("whole milk"), so there are no brands, prices or quantities.
- Bought together doesn't mean one causes the other. A test in the shop would show whether a suggestion adds sales.

## Data

*Groceries*, from the [arules](https://CRAN.R-project.org/package=arules) package for R, licensed GPL-3. `data/groceries.csv` is the same data converted to CSV, and stays under GPL-3. Please cite: Michael Hahsler, Kurt Hornik and Thomas Reutterer (2006), *Implications of probabilistic data modeling for mining association rules*.
