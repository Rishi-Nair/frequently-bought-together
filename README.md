# Frequently Bought Together

**Business question:** an online gift shop sells over 4,700 products. Which products do customers buy together, and how can the shop use that for "you might also like" blocks, bundles and cross-sell emails?

**Answer in one line:** customers don't mainly buy *matching* products, they buy **the same product in several designs**. 29 of the 30 most common pairs are one item in a different colour, pattern or size (lunch bags, jumbo bags, cake cases, tea-light holders). So the best cross-sell on a product page is "the same thing in other designs", and the natural bundle is a mixed set, not a themed kit.

**▶ Live explorer: https://rishi-nair.github.io/frequently-bought-together/**

![The explorer: pick a product and see what goes in the same basket](docs/explorer.png)

## What it does

- **Search any of 1,789 products** and see what customers put in the same basket, with the share of orders and the lift for each.
- **Click through** from one product to the next to follow how the catalogue connects.
- **Top 30 bundles**: the pairs bought together most often, with the link strength in both directions.
- Every number is explained in plain English on the page.

## Key findings

From 39,516 real orders, December 2009 to December 2011:

| Product | Most often bought with | Share of its orders | Lift |
|---|---|---:|---:|
| Red Hanging Heart T-Light Holder | White Hanging Heart T-Light Holder | 71% | 5.0× |
| Jumbo Bag Pink Polkadot | Jumbo Bag Red Retrospot | 64% | 6.1× |
| Sweetheart Ceramic Trinket Box | Strawberry Ceramic Trinket Box | 75% | 11.9× |
| Lunch Bag Red Retrospot | Lunch Bag Black Skull | 39% | 6.5× |
| Pack Of 72 Retrospot Cake Cases | 60 Teatime Fairy Cake Cases | 38% | 7.0× |

- **Ranges sell, not single items.** A customer buying one lunch bag design usually buys several others: six other lunch bag designs each appear in about a third of red retrospot lunch bag orders.
- **The links are lopsided.** 71% of red heart holder orders include the white one, but only 23% of white heart orders include the red one. The white holder is the anchor product; the red one is the add-on. Recommendations should flow from the add-on to the anchor, and promotions should feature the anchor.
- **Orders are big.** A typical order has 15 different products, because many customers are small shops buying stock. That is why links are so strong, and why "mix any 10 designs" bundles fit how they already buy.

## What the shop would do with it

| Finding | Action | How to measure it |
|---|---|---|
| The same product is bought in many designs | Show "other designs in this range" first on every product page; add a "complete the set" button | Items per order, range sell-through |
| Mixed sets are the natural bundle | "Pick any 6 lunch bags" and "mix 10 jumbo bags" multibuy offers | Order value on bundle pages vs. single items |
| Links are lopsided | Lead promotions with anchor products (white heart holder, red retrospot bags); recommend add-ons after them | Click-through on recommendations |
| Strong pairs are predictable | Post-purchase email: "customers who bought X added Y", using the top pairs | Email revenue per send |

## How it works

1. **Clean** ([`build/build_rules.py`](build/build_rules.py)): drop cancellations, returns, zero prices and non-product lines (postage, fees, adjustments). Each invoice becomes one basket of distinct products.
2. **Filter**: keep products that appear in at least 150 orders (1,789 products), so every link rests on enough data.
3. **Count every pair at once**: build a basket × product matrix *B* with a 1 where a basket contains a product. Then *Bᵀ B* gives the number of baskets every pair shares, for all 1.6 million possible pairs in one sparse matrix product.
4. **Score each pair**:
   - **support** = share of all orders containing both,
   - **confidence (A → B)** = share of orders with A that also contain B,
   - **lift** = confidence divided by B's overall share of orders: how much more often than chance.
5. **Keep strong rules**: at least 60 orders together, confidence at least 10% and lift at least 2. For each product, keep the top 8 by confidence.
6. **Write `data/rules.json`** (about 400 KB). The page ([`index.html`](index.html), [`js/app.js`](js/app.js)) is plain JavaScript with no libraries, so it loads instantly on GitHub Pages.

This is the classic *association rules* method (the idea behind the Apriori algorithm), done with a sparse matrix because only pairs are needed.

## Run it yourself

```bash
pip install -r requirements.txt
python build/build_rules.py     # downloads the data on first run (45 MB), rebuilds data/rules.json
python3 -m http.server 8000     # then open http://localhost:8000
```

## Tests

```bash
pytest       # 4 tests: pair counting, support / confidence / lift on a hand-worked example, filters, cleaning and product names
npm test     # 4 tests: search, recommendations, plain-English wording, and consistency checks on the built rules file
```

## Limits

- "Bought together" isn't "bought because of". A pair with high lift is a good recommendation candidate; an A/B test on the product page shows whether it actually adds sales.
- Many customers are wholesalers with large orders, so links are stronger than they would be for a shop selling mainly to consumers.
- Products with fewer than 150 orders are left out, so new or niche items get no recommendations yet.

## Tools

Python, pandas, SciPy sparse matrices, plain JavaScript (ES modules), Node test runner, pytest, GitHub Pages.

## Data

Daqing Chen, *Online Retail II* dataset, UCI Machine Learning Repository (2019). https://doi.org/10.24432/C5CG6D. Licensed CC BY 4.0.
