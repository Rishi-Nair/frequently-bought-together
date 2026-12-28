import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { searchProducts, recommendationsFor, pct, times, explain } from "../js/basket.js";

const data = {
  products: [["1", "Beef", 3000, "fresh products"], ["2", "Root vegetables", 2500, "fruit and vegetables"],
             ["3", "Other vegetables", 2000, "fruit and vegetables"]],
  recs: { "1": [["2", 0.39, 6.5, 1202]], "2": [], "3": [] },
  bundles: [],
};
const products = data.products.map(([code, name, baskets, aisle]) => ({ code, name, baskets, aisle }));

test("search matches every word, most popular first", () => {
  assert.deepEqual(searchProducts(products, "vegetables").map((p) => p.code), ["2", "3"]);
  assert.deepEqual(searchProducts(products, "root fruit").map((p) => p.code), ["2"]);
  assert.deepEqual(searchProducts(products, "   "), []);
});

test("recommendations join product details", () => {
  const r = recommendationsFor(data, "1");
  assert.equal(r[0].name, "Root vegetables");
  assert.equal(r[0].confidence, 0.39);
  assert.deepEqual(recommendationsFor(data, "3"), []);
});

test("formatting and explanation", () => {
  assert.equal(pct(0.394), "39%");
  assert.equal(times(6.54), "6.5×");
  assert.equal(explain("A", "B", 0.39, 6.5), "39% of baskets with a also have b. That is 6.5× the rate in all baskets.");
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
    // sorted by lift, highest first
    for (let i = 1; i < list.length; i++) assert.ok(list[i - 1][2] >= list[i][2]);
  }
  assert.equal(d.bundles.length, 30);
});
