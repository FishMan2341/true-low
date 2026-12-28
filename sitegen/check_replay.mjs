// node sitegen/check_replay.mjs : the page's replay and data against web/check.mjs's inputs. Same code, same numbers, same outcomes.
import fs from "node:fs"; import assert from "node:assert/strict";
import * as web from "../web/replay.mjs"; import * as page from "../site/replay.js";
const read = (p) => JSON.parse(fs.readFileSync(new URL(p, import.meta.url)));
const W = read("../web/auctions.json").auctions, P = read("../site/auctions.json").auctions, app = fs.readFileSync(new URL("../site/app.js", import.meta.url), "utf8");
const code = (p) => fs.readFileSync(new URL(p, import.meta.url), "utf8").replaceAll("\r\n", "\n"); // Windows checkouts change line endings only
assert.ok(code("../web/replay.mjs") === code("../site/replay.js"), "site/replay.js is not a copy of web/replay.mjs");
assert.equal(W.length, P.length);
// run the page's own replays() so the count shown is the count checked
const replays = new Function("rng", "drawQuantities", "totals", "DRAWS", "SEED", app.match(/function replays\([\s\S]*?\n}\n/)[0] + "return replays")(page.rng, page.drawQuantities, page.totals, 4000, 1);
let worst = 0;
W.forEach((w, i) => {
  const p = P[i], mine = replays(p), chance = web.flipChance(w, 4000, 1);
  assert.equal(mine.flips / 4000, chance);
  worst = Math.max(worst, Math.abs(chance - w.flip_chance)); assert.ok(Math.abs(chance - w.flip_chance) <= 0.03);
  w.items.forEach((x, k) => { for (const f of ["planned", "final", "prices", "history", "family"]) assert.deepEqual(p.items[k][f], x[f]); });
  const fin = web.totals(w, w.items.map((x) => x.final), "rest_final");
  p.bidders.forEach((b, j) => { assert.equal(b.bid, w.bidders[j].bid); assert.equal(b.final, w.bidders[j].final); assert.ok(Math.abs(fin[j] - b.final) < 2 + 1e-5 * fin[j]); });
  assert.equal(Math.min(...p.bidders.slice(1).map((b) => b.final)) < p.bidders[0].final, w.flipped);
  if (w.flipped) assert.ok(Math.abs(p.bidders[0].final - p.bidders[p.rival].final - w.difference) < 1);
  for (const t of p.top) { const x = w.items[t.item]; assert.ok(Math.abs((x.final - x.planned) * (x.prices[p.rival] - x.prices[0]) - t.effect) < .01); }
  console.log("ok", w.county.padEnd(13), "page shows", String(mine.flips).padStart(4), "of 4000, model", (100 * w.flip_chance).toFixed(1).padStart(5) + "%", w.flipped ? "flipped" : "held");
});
console.log("page and web/replay.mjs agree on all", W.length, "contracts; worst miss against the full model", (100 * worst).toFixed(1), "points");
