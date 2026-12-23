import { searchProducts, recommendationsFor, productIndex, pct, times, explain } from "./basket.js";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const gbp = (v) => `£${Math.round(v).toLocaleString("en-GB")}`;
let data, products, active = -1;

function renderKpis() {
  const m = data.meta;
  const tiles = [
    ["Orders analysed", m.baskets.toLocaleString("en-GB")],
    ["Products with enough sales to analyse", m.products_analysed.toLocaleString("en-GB")],
    ["Product pairs scored", m.pairs_scored.toLocaleString("en-GB")],
    ["Items in a typical order", m.median_basket_items.toFixed(0)],
  ];
  $("#kpis").innerHTML = tiles.map(([l, v]) =>
    `<div class="kpi"><div class="label">${l}</div><div class="value">${v}</div></div>`).join("");
}

function linkTo(code, name) {
  return `<a data-code="${esc(code)}" href="#${encodeURIComponent(code)}">${esc(name)}</a>`;
}

function showProduct(code) {
  const p = productIndex(data).get(code);
  if (!p) return;
  const recs = recommendationsFor(data, code);
  const maxConf = Math.max(...recs.map((r) => r.confidence), 0.01);
  const body = recs.length ? `
    <p class="sub">${esc(explain(p.name, recs[0].name, recs[0].confidence, recs[0].lift))}</p>
    <div class="scroll"><table>
      <thead><tr><th>Also bought</th><th style="width:34%">Share of ${esc(p.name.toLowerCase())} orders that include it</th><th class="n">Lift</th><th class="n">Orders with both</th></tr></thead>
      <tbody>${recs.map((r) => `<tr><td>${linkTo(r.code, r.name)}</td>
        <td><div class="meter"><span>${pct(r.confidence)}</span><div class="bar" style="width:${(r.confidence / maxConf) * 75}%"></div></div></td>
        <td class="n">${times(r.lift)}</td><td class="n">${r.together.toLocaleString("en-GB")}</td></tr>`).join("")}</tbody>
    </table></div>` : `<p class="empty">No product is bought with this one often enough to recommend.</p>`;
  $("#product").innerHTML = `<h3>${esc(p.name)}</h3>
    <p class="meta">Stock code ${esc(p.code)} · in ${p.baskets.toLocaleString("en-GB")} orders · ${gbp(p.revenue)} revenue</p>${body}`;
  if (location.hash.slice(1) !== encodeURIComponent(code)) history.replaceState(null, "", `#${encodeURIComponent(code)}`);
}

function renderSuggest(list) {
  const box = $("#suggest");
  active = -1;
  if (!list.length) { box.hidden = true; box.innerHTML = ""; return; }
  box.innerHTML = list.map((p, i) => `<button type="button" role="option" data-code="${esc(p.code)}" data-i="${i}">
    <span>${esc(p.name)}</span><small>${p.baskets.toLocaleString("en-GB")} orders</small></button>`).join("");
  box.hidden = false;
}

function pick(code) {
  $("#suggest").hidden = true;
  $("#q").value = productIndex(data).get(code)?.name ?? "";
  showProduct(code);
}

function renderBundles() {
  const idx = productIndex(data);
  $("#bundles tbody").innerHTML = data.bundles.map(([a, b, n, lift, cab, cba], i) =>
    `<tr><td>${i + 1}</td><td>${linkTo(a, idx.get(a).name)}</td><td>${linkTo(b, idx.get(b).name)}</td>
     <td class="n">${n.toLocaleString("en-GB")}</td><td class="n">${times(lift)}</td><td class="n">${pct(cab)}</td><td class="n">${pct(cba)}</td></tr>`
  ).join("");
}

function renderChips() {
  const picks = ["lunch bag red retrospot", "white hanging heart", "jumbo bag pink polkadot", "regency cakestand", "cake cases", "alarm clock bakelike"];
  const idx = picks.map((q) => searchProducts(products, q, 1)[0]).filter(Boolean);
  $("#chips").innerHTML = idx.map((p) => `<button type="button" data-code="${esc(p.code)}">${esc(p.name)}</button>`).join("");
}

async function main() {
  data = await (await fetch("data/rules.json")).json();
  products = data.products.map(([code, name, baskets, revenue]) => ({ code, name, baskets, revenue }));
  renderKpis();
  renderBundles();
  renderChips();

  const q = $("#q");
  q.addEventListener("input", () => renderSuggest(searchProducts(products, q.value)));
  q.addEventListener("keydown", (e) => {
    const items = [...$("#suggest").querySelectorAll("button")];
    if (!items.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      active = (active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
      items.forEach((b, i) => b.classList.toggle("active", i === active));
    } else if (e.key === "Enter") {
      e.preventDefault();
      pick(items[Math.max(active, 0)].dataset.code);
    } else if (e.key === "Escape") {
      $("#suggest").hidden = true;
    }
  });
  document.addEventListener("click", (e) => {
    const el = e.target.closest("[data-code]");
    if (el) { e.preventDefault(); pick(el.dataset.code); if (el.closest("table")) $("#product").scrollIntoView({ behavior: "smooth" }); }
    else if (!e.target.closest(".search")) $("#suggest").hidden = true;
  });

  const start = decodeURIComponent(location.hash.slice(1));
  pick(productIndex(data).has(start) ? start : searchProducts(products, "lunch bag red retrospot", 1)[0].code);
}

main();
