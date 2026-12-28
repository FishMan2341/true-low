// The playable auction. The replay itself is replay.js, an exact copy of web/replay.mjs.
import { rng, drawQuantities, totals } from "./replay.js";
const $ = (id) => document.getElementById(id), DRAWS = 4000, SEED = 1;
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const usd = (x, sign) => (x < 0 ? "\u2212" : sign ? "+" : "") + "$" + Math.abs(Math.round(x)).toLocaleString("en-US");
const amount = (x) => x.toLocaleString("en-US", { maximumFractionDigits: Math.abs(x) >= 100 || Number.isInteger(x) ? 0 : 1 });
const nth = ["", "second", "third", "fourth", "fifth", "sixth", "seventh"];
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const day = (s) => new Date(s + "T00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

let all = [], a, plan, paid, sim, rows = [], cells = [], state, run = 0, at = 0, shown = 0;

/** Every replay in the order flipChance draws them: the margin of the winner over its best rival, and the first few in full. */
function replays(auction, draws = DRAWS, seed = SEED) {
  const u = rng(seed), lead = new Float64Array(draws), first = []; let flips = 0;
  for (let n = 0; n < draws; n++) {
    const q = drawQuantities(auction, u), t = totals(auction, q, "rest_expected");
    lead[n] = Math.min(...t.slice(1)) - t[0];
    if (lead[n] < 0) flips++;
    if (n < 12) first.push({ q, t });
  }
  return { lead, first, flips };
}

function load(i) {
  run++; at = i; a = all[i];
  const B = a.bidders;
  plan = { q: a.items.map((x) => x.planned), t: B.map((b) => b.bid) };
  paid = { q: a.items.map((x) => x.final), t: B.map((b) => b.final) };
  a.scale = Math.max(Math.max(...plan.t) - Math.min(...plan.t), Math.max(...paid.t) - Math.min(...paid.t));
  sim = a.sim ??= replays(a);
  bins();
  $("job").innerHTML = "";
  $("job").append(el("b", "", `${a.work}, ${a.county} County.`), ` Opened ${day(a.let)}, ${a.bidders_in_contract} bidders, ${a.items_in_contract} items.${a.extreme ? " This one is an extreme case, not a typical job." : ""}`);
  for (const b of $("tabs").children) b.setAttribute("aria-pressed", b.dataset.i == i);
  $("pick").value = i;
  const L = $("lanes"); L.style.setProperty("--n", B.length); L.textContent = "";
  rows = B.map((b, j) => {
    const li = el("li", "lane" + (j ? "" : " low")), rank = el("span", "rank"), track = el("span", "track"), bar = el("i", "bar"), gap = el("span", "gap"), sum = el("span", "sum"), who = el("span", "who");
    who.append(el("span", "", b.short)); who.title = b.name; track.append(bar, gap); li.append(rank, who, track, sum); L.append(li);
    return { li, rank, bar, gap, sum };
  });
  const T = $("items").tBodies[0]; T.textContent = "";
  cells = a.top.map((t) => {
    const tr = el("tr"), th = el("th", "", t.plain), bar = el("td"), q = el("span", "q"), fill = el("i"), qty = el("td", "num qty"), eff = el("td", "num eff", usd(t.effect, true));
    th.scope = "row"; th.title = a.items[t.item].name; q.append(fill); bar.append(q); tr.append(th, bar, qty, eff); T.append(tr);
    return { tr, fill, qty, eff, t };
  });
  const tr = el("tr", "sumrow"), th = el("th"), td = el("td", "num"); th.scope = "row"; th.colSpan = innerWidth > 640 ? 3 : 2; tr.append(th, td); T.append(tr); cells.foot = { th, td };
  if ($("all").open) full();
  show("bid");
}

/** Draw one moment: totals t, amounts q. Ranks follow the totals, so bidders change lanes when they really cross. */
function paint(t, q) {
  state = { t: [...t], q: [...q] };
  const low = Math.min(...t), order = t.map((_, j) => j).sort((x, y) => t[x] - t[y] || x - y);
  order.forEach((j, r) => {
    const R = rows[j], gap = t[j] - low, w = Math.min(1, gap / a.scale);
    R.li.style.setProperty("--y", r); R.rank.textContent = r + 1; R.sum.textContent = usd(t[j]);
    R.bar.style.transform = `scaleX(${w})`; R.gap.style.left = 100 * w + "%"; R.gap.textContent = r ? usd(gap, true) : "Lowest";
    R.li.classList.toggle("first", !r); R.li.classList.toggle("took", !r && j > 0);
  });
  for (const c of cells) {
    const i = a.items[c.t.item], v = q[c.t.item], ratio = i.planned ? v / i.planned : 1;
    c.fill.style.transform = `scaleX(${Math.min(1, ratio * 0.4)})`;
    c.qty.replaceChildren(amount(v) === amount(i.planned) ? amount(v) : `${amount(i.planned)} \u2192 ${amount(v)}`, " ", el("small", "", c.t.unit));
  }
}

const frame = () => new Promise(requestAnimationFrame), wait = (ms) => new Promise((r) => setTimeout(r, ms));
/** Move from the present moment to another one. False if something else took over. */
async function glide(to, ms, id, each) {
  const from = state, t0 = performance.now();
  for (;;) {
    const x = Math.min(1, (performance.now() - t0) / ms), e = 1 - (1 - x) ** 3;
    paint(from.t.map((v, j) => v + (to.t[j] - v) * e), from.q.map((v, k) => v + (to.q[k] - v) * e));
    each?.(x);
    if (x >= 1) return true;
    await frame();
    if (id !== run) return false;
  }
}

function bins() {
  const real = Math.min(...paid.t.slice(1)) - paid.t[0], s = Float64Array.from(sim.lead).sort(), N = 54;
  let lo = Math.min(0, s[DRAWS * .005 | 0], real), hi = Math.max(0, s[DRAWS * .995 | 0], real);
  const w = (hi - lo) / (N - 3), first = Math.floor(lo / w) - 1;
  const bin = (v) => Math.max(0, Math.min(N - 1, Math.floor(v / w) - first)), most = new Array(N).fill(0);
  for (const v of sim.lead) most[bin(v)]++;
  sim.bin = bin; sim.N = N; sim.zero = -first; sim.top = Math.max(...most); sim.real = real; sim.pos = 100 * (real / w - first) / N;
}

/** The pile of replays, first n of them. */
function pile(n) {
  shown = n;
  const c = $("canvas"), k = Math.min(2, devicePixelRatio || 1), W = c.clientWidth, H = c.clientHeight, g = c.getContext("2d"), count = new Array(sim.N).fill(0);
  if (c.width !== W * k | 0 || c.height !== H * k | 0) { c.width = W * k; c.height = H * k; }
  g.setTransform(k, 0, 0, k, 0, 0); g.clearRect(0, 0, W, H);
  for (let i = 0; i < n; i++) count[sim.bin(sim.lead[i])]++;
  const w = W / sim.N, room = H - 26;
  count.forEach((v, b) => { if (!v) return; const h = Math.max(1.5, v / sim.top * room); g.fillStyle = b < sim.zero ? "#fa4b80" : "#7c848d"; g.fillRect(b * w + .5, H - 2 - h, w - 1, h); });
  g.fillStyle = "#15181c"; g.fillRect(0, H - 2, W, 2); g.fillRect(sim.zero * w - 1, H - 13, 2, 13);
}

function step(s) { for (const b of $("steps").children) b.setAttribute("aria-pressed", b.dataset.s === s); }
function told(...parts) { $("told").replaceChildren(...parts.map((p) => Array.isArray(p) ? el("b", "", p[0]) : p)); }
const lost = () => [["The winner lost its lead in "], [`${sim.flips.toLocaleString("en-US")} of ${DRAWS.toLocaleString("en-US")}`], " replays."];
function foot(label, lead) { cells.foot.th.textContent = label; cells.foot.td.textContent = usd(lead, true); }

/** Jump to one of the three moments without the show. */
function show(s) {
  run++;
  const real = s === "real", B = a.bidders, low = B[0];
  step(s); paint(...(real ? [paid.t, paid.q] : [plan.t, plan.q]));
  for (const c of cells) { c.eff.classList.toggle("on", real); c.tr.classList.remove("hit"); }
  $("hero").classList.toggle("flipped", real && a.flipped);
  $("mark").hidden = !real;
  pile(s === "bid" ? 0 : DRAWS);
  $("go").textContent = real ? "Next contract" : "Replay the job";
  const lead = Math.min(...B.slice(1).map((b) => b.bid)) - low.bid;
  if (s === "bid") { told("Each bar shows how far a bid is above the lowest. The winner leads by ", [usd(lead)], "."); foot("Lead on bid day", lead); }
  if (s === "sim") { told("Each replay draws new amounts from past jobs. ", ...lost()); foot("Lead on bid day", lead); }
  if (real) {
    $("mark").style.left = sim.pos + "%"; $("mark").classList.toggle("left", sim.pos > 62);
    const end = sim.real;
    if (a.flipped) told(["It flipped."], ` At the amounts paid, the ${nth[a.rival]} bidder's prices come out `, [usd(-end) + " lower"], `. ${sim.flips.toLocaleString("en-US")} of ${DRAWS.toLocaleString("en-US")} replays flipped too.`);
    else told(["It held."], " At the amounts paid, the winner's prices are still lowest, by ", [usd(end)], `. ${sim.flips.toLocaleString("en-US")} of ${DRAWS.toLocaleString("en-US")} replays flipped.`);
    foot(`Lead after all ${a.items_in_contract} items`, end);
    const tab = $("tabs").children[at];
    if (!tab.dataset.done) { tab.dataset.done = a.flipped ? "flipped" : "held"; tab.append(el("span", "vh", a.flipped ? ", flipped" : ", held")); }
  }
}

async function play() {
  if (calm.matches) return show("real");
  show("bid");
  const id = ++run; $("go").textContent = "Skip to the end";
  // 1. replays: three slow enough to follow, then the rest in a rush
  step("sim"); told("Each replay draws new amounts from past jobs and adds up every bid again.");
  for (let n = 0; n < 3; n++) { if (!await glide(sim.first[n], [650, 550, 450][n], id)) return; pile(n + 1); await wait(110); if (id !== run) return; }
  for (let n = 3; n < 11; n++) if (!await glide(sim.first[n], 300, id, (x) => pile(Math.round(3 + (DRAWS - 3) * ((n - 3 + x) / 8) ** 2)))) return;
  pile(DRAWS); told(...lost(), " Now the real job.");
  if (!await glide(plan, 500, id)) return;
  await wait(1300); if (id !== run) return;
  // 2. what happened: one item at a time, biggest effect first
  step("real"); told(["The real job, "], "one item at a time.");
  const q = [...plan.q]; let lead = null;
  for (const c of cells) {
    const k = c.t.item, i = a.items[k], t = state.t.map((v, j) => v + (i.final - i.planned) * i.prices[j]);
    q[k] = i.final; c.tr.classList.add("hit"); c.eff.classList.add("on");
    if (!await glide({ t, q: [...q] }, 620, id)) return;
    lead = Math.min(...t.slice(1)) - t[0]; foot("Lead so far", lead);
    await wait(170); if (id !== run) return;
    c.tr.classList.remove("hit");
  }
  if (!await glide(paid, 450, id)) return;
  show("real");
}

function full() {
  const T = $("full"), B = a.bidders, head = el("tr"), hd = el("thead"), bd = el("tbody"); T.textContent = "";
  for (const h of ["Item", "Unit", "Planned", "Paid at bid price", ...B.map((b) => b.short)]) { const th = el("th", h === "Item" || h === "Unit" ? "" : "num", h); th.scope = "col"; head.append(th); }
  for (const i of a.items) { const tr = el("tr"), th = el("th", "", i.name); th.scope = "row"; tr.append(th, el("td", "", i.unit), el("td", "num", i.planned.toLocaleString("en-US")), el("td", "num", i.final.toLocaleString("en-US")), ...i.prices.map((p) => el("td", "num", "$" + p.toLocaleString("en-US", { minimumFractionDigits: 2 })))); bd.append(tr); }
  hd.append(head); T.append(hd, bd);
  const parts = [`Contract ${a.contract}. ${a.items.length} of ${a.items_in_contract} items and ${B.length} of ${a.bidders_in_contract} bidders are listed; the totals include every item.`, `The full model gave it a ${(100 * a.flip_chance).toFixed(1)}% chance of flipping on bid day.`,
    a.set === "open_to_2020" ? "It was not part of either test." : `It was in the ${a.set.replace("_", "\u2013")} test.`, "Effects on the lead are measured against the rival that ended lowest."];
  $("fullnote").textContent = parts.join(" ") + (a.extreme ? " " + a.note : "");
}

async function start() {
  all = (await (await fetch(new URL("auctions.json", import.meta.url))).json()).auctions;
  $("go").onclick = () => $("go").textContent === "Next contract" ? load((at + 1) % all.length) : $("go").textContent === "Skip to the end" ? show("real") : play();
  $("tabs").onclick = (e) => { const b = e.target.closest("button"); if (b) load(+b.dataset.i); };
  $("pick").onchange = (e) => load(+e.target.value);
  $("steps").onclick = (e) => { const b = e.target.closest("button"); if (b) show(b.dataset.s); };
  $("all").ontoggle = () => $("all").open && full();
  addEventListener("resize", () => pile(shown));
  if (innerWidth <= 1180) for (const d of document.querySelectorAll(".group details")) d.open = false;
  load(0);
  $("hero").dataset.ready = "1";
}
start().catch(() => { $("told").textContent = "The contracts did not load. Please refresh the page."; $("go").disabled = true; });
