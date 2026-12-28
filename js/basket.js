// Pure helpers for the explorer, kept apart from the page so they can be tested.

/** Items whose name or aisle contains every word typed, most popular first. */
export function searchProducts(products, query, limit = 12) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  return products
    .filter((p) => {
      const hay = `${p.name} ${p.aisle}`.toLowerCase();
      return words.every((w) => hay.includes(w));
    })
    .sort((a, b) => b.baskets - a.baskets)
    .slice(0, limit);
}

/** Recommendations for an item, joined to its details. */
export function recommendationsFor(data, code) {
  const byCode = productIndex(data);
  return (data.recs[code] || []).map(([other, confidence, lift, together]) => ({
    ...byCode.get(other), confidence, lift, together,
  }));
}

let cache = null;
export function productIndex(data) {
  if (cache && cache.data === data) return cache.map;
  const map = new Map(data.products.map(([code, name, baskets, aisle]) => [code, { code, name, baskets, aisle }]));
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
  return `${pct(confidence)} of baskets with ${aName.toLowerCase()} also have ${bName.toLowerCase()}. ` +
    `That is ${times(lift)} the rate in all baskets.`;
}
