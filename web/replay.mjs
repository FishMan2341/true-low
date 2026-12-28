// Browser-sized replay of one auction. No dependencies. Works in a page or in Node.
// ratio of an item = final / planned quantity, drawn from its 101 history points; items of one family move together (correlation .5).
export function rng(seed) { // mulberry32
  let a = seed >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const normal = (u) => Math.sqrt(-2 * Math.log(1 - u())) * Math.cos(2 * Math.PI * u());
function cdf(z) { // standard normal, error under 1e-7
  const t = 1 / (1 + 0.2316419 * Math.abs(z));
  const p = Math.exp(-z * z / 2) * 0.3989422804 * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
  return z > 0 ? 1 - p : p;
}
/** Draw one set of final quantities, one per item. */
export function drawQuantities(auction, u, rho = 0.5) {
  const z = {};
  return auction.items.map((i) => {
    if (!(i.family in z)) z[i.family] = normal(u);
    const x = cdf(Math.sqrt(rho) * z[i.family] + Math.sqrt(1 - rho) * normal(u));
    return i.planned * i.history[Math.min(100, Math.floor(x * 101))];
  });
}
/** Total of every bidder at given quantities. rest: "rest_planned", "rest_expected" (replays) or "rest_final" (what happened). */
export function totals(auction, quantities, rest) {
  return auction.bidders.map((b, j) => auction.items.reduce((s, i, k) => s + quantities[k] * i.prices[j], b[rest]));
}
/** Share of replays in which some rival's total is below the low bidder's (bidder 0). */
export function flipChance(auction, draws = 4000, seed = 1) {
  const u = rng(seed); let flips = 0;
  for (let n = 0; n < draws; n++) {
    const t = totals(auction, drawQuantities(auction, u), "rest_expected");
    if (Math.min(...t.slice(1)) < t[0]) flips++;
  }
  return flips / draws;
}
