// Pure helpers for the explorer, kept apart from the page so they can be tested.

/** Products whose name contains every word typed, best sellers first. */
export function searchProducts(products, query, limit = 12) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return products
    .filter((p) => {
      const hay = `${p.name} ${p.code}`.toLowerCase();
      return words.every((w) => hay.includes(w));
    })
    .sort((a, b) => b.baskets - a.baskets)
    .slice(0, limit);
}

/** Recommendations for a product code, joined to product details. */
export function recommendationsFor(data, code) {
  const byCode = productIndex(data);
  return (data.recs[code] || []).map(([other, confidence, lift, together]) => ({
    ...byCode.get(other), confidence, lift, together,
  }));
}

let cache = null;
export function productIndex(data) {
  if (cache && cache.data === data) return cache.map;
  const map = new Map(data.products.map(([code, name, baskets, revenue]) => [code, { code, name, baskets, revenue }]));
  cache = { data, map };
  return map;
}

export function pct(v) {
  return `${Math.round(v * 100)}%`;
}

export function times(v) {
  return `${v.toFixed(1)}×`;
}

/** A plain-English sentence for one rule. */
export function explain(aName, bName, confidence, lift) {
  return `${pct(confidence)} of orders with ${aName} also include ${bName}, ` +
    `${times(lift)} more often than in an average order.`;
}
