import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { searchProducts, recommendationsFor, pct, times, explain } from "../js/basket.js";

const data = {
  products: [["1", "Lunch Bag Red Retrospot", 3000, 70000], ["2", "Lunch Bag Black Skull", 2500, 50000],
             ["3", "Red Retrospot Cake Cases", 2000, 30000]],
  recs: { "1": [["2", 0.39, 6.5, 1202]], "2": [], "3": [] },
  bundles: [],
};
const products = data.products.map(([code, name, baskets, revenue]) => ({ code, name, baskets, revenue }));

test("search matches every word, best sellers first", () => {
  assert.deepEqual(searchProducts(products, "retrospot").map((p) => p.code), ["1", "3"]);
  assert.deepEqual(searchProducts(products, "lunch skull").map((p) => p.code), ["2"]);
  assert.deepEqual(searchProducts(products, "   "), []);
});

test("recommendations join product details", () => {
  const r = recommendationsFor(data, "1");
  assert.equal(r[0].name, "Lunch Bag Black Skull");
  assert.equal(r[0].confidence, 0.39);
  assert.deepEqual(recommendationsFor(data, "3"), []);
});

test("formatting and explanation", () => {
  assert.equal(pct(0.394), "39%");
  assert.equal(times(6.54), "6.5×");
  assert.equal(explain("A", "B", 0.39, 6.5), "39% of orders with A also include B, 6.5× more often than in an average order.");
});

test("built rules file is consistent", () => {
  const d = JSON.parse(readFileSync(new URL("../data/rules.json", import.meta.url)));
  const codes = new Set(d.products.map((p) => p[0]));
  assert.equal(d.products.length, d.meta.products_analysed);
  for (const [code, list] of Object.entries(d.recs)) {
    assert.ok(codes.has(code));
    assert.ok(list.length <= 8);
    for (const [other, conf, lift, together] of list) {
      assert.ok(codes.has(other) && other !== code);
      assert.ok(conf >= d.meta.thresholds.min_confidence && lift >= d.meta.thresholds.min_lift);
      assert.ok(together >= d.meta.thresholds.min_pair);
    }
    // sorted by confidence, highest first
    for (let i = 1; i < list.length; i++) assert.ok(list[i - 1][1] >= list[i][1]);
  }
  assert.equal(d.bundles.length, 30);
});
