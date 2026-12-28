// node web/check.mjs : the browser replay must land near the full model, and final totals must give the recorded result.
import fs from "node:fs";
import { flipChance, totals } from "./replay.mjs";
const { auctions } = JSON.parse(fs.readFileSync(new URL("./auctions.json", import.meta.url)));
let bad = 0, worst = 0;
for (const a of auctions) {
  const p = [1, 2, 3, 4, 5].map((s) => flipChance(a, 4000, s)), miss = Math.max(...p.map((x) => Math.abs(x - a.flip_chance)));
  const plan = totals(a, a.items.map((i) => i.planned), "rest_planned"), fin = totals(a, a.items.map((i) => i.final), "rest_final");
  const okPlan = plan.every((t, j) => Math.abs(t - a.bidders[j].bid) < 2 + 1e-5 * t), okFin = fin.every((t, j) => Math.abs(t - a.bidders[j].final) < 2 + 1e-5 * t);
  const flip = Math.min(...fin.slice(1)) < fin[0];
  const ok = miss <= 0.03 && okPlan && okFin && flip === a.flipped; if (!ok) bad++; worst = Math.max(worst, miss);
  console.log(ok ? "ok  " : "FAIL", a.contract, a.county.padEnd(13), "items", String(a.items.length).padStart(2), "of", String(a.items_in_contract).padStart(3), "model", (100 * a.flip_chance).toFixed(1).padStart(5), "browser", p.map((x) => (100 * x).toFixed(1)).join(" "), "flipped", a.flipped);
}
console.log("worst miss, points:", (100 * worst).toFixed(1)); process.exit(bad ? 1 : 0);
