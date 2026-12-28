"""Compare every number on the two built pages with web/*.json. Written apart from build.py: it reads the page as text,
works each figure out again from the data, and fails if a figure differs or if any digit on the page is left unexplained."""
import html, json, re, sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

R = Path(__file__).resolve().parent.parent
J = lambda n: json.loads((R / "web" / n).read_text(encoding="utf8"))
A, W, M, D = J("auctions.json"), J("results.json"), J("money.json"), J("december_2026.json")
raw = (R / "site/details/index.html").read_text(encoding="utf8")
front = (R / "site/index.html").read_text(encoding="utf8")


def words(page, skip="script|style|head|noscript"):
    page = re.sub(rf"<({skip})\b.*?</\1>", " ", page, flags=re.S)
    page = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page)))
    return re.sub(r" ([.,)%])", r"\1", page)


text = words(raw)


def up(x, d=0):
    return format(Decimal(str(x)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP), ",")


def P(x, d=0):
    return up(Decimal(str(x)) * 100, d) + "%"


usd = lambda x: "$" + up(abs(x))
WORD = "zero one two three four five six seven eight nine ten eleven twelve".split()
errors, used, left = [], 0, text


def want(pattern, *values):
    """The pattern must appear once, and its groups must equal the values."""
    global left, used
    hits = list(re.finditer(pattern, left))
    if not hits:
        errors.append(f"not on the page: {pattern}")
        return
    for h in hits:
        if list(h.groups()) != [str(v) for v in values]:
            errors.append(f"{pattern}: page {h.groups()}, data {values}")
        used += len(h.groups())
    left = re.sub(pattern, " # ", left)


N = r"(\$?[\d,]+(?:\.\d+)?%?)"
g = A["auctions"][0]
B, items = g["bidders"], g["items"]
flips = sum(a["flipped"] for a in A["auctions"])
one_in = WORD[round(W["headline"]["contracts"] / W["headline"]["flips"])]
want(r"in about one in (\w+) finished contracts", one_in)
want(r"(\w+) real contracts, picked by hand. (\w+) flipped. The true rate is about one in (\w+)", WORD[len(A["auctions"])].capitalize(), WORD[flips].capitalize(), one_in)
let = date.fromisoformat(g["let"])
want(rf"Opened (\d+ \w+ \d+), {N} bidders, {N} items", f"{let.day} {let:%B %Y}", g["bidders_in_contract"], g["items_in_contract"])
for j, b in enumerate(B):
    want(rf"{j + 1} {'Highway 19 Construction ' if '19' in b['name'] else '[^0-9#$]+?'}(Lowest|\+\$[\d,]+) (\$[\d,]+)(?= |$)", "Lowest" if j == 0 else "+" + usd(b["bid"] - B[0]["bid"]), usd(b["bid"]))
want(rf"lead in {N} replays", "4,000")

pads = next(i for i in items if "BEARING" in i["name"])
gap, end, adv = B[1]["bid"] - B[0]["bid"], B[0]["final"] - B[1]["final"], pads["prices"][1] - pads["prices"][0]
cut = pads["planned"] - pads["final"]
back = cut * adv - gap - end
want(r"(\w+) rubber pads changed", WORD[int(cut)].capitalize())
want(rf"low bid was {N}. The next was {N}, a gap of {N}", usd(B[0]["bid"]), usd(B[1]["bid"]), usd(gap))
want(rf"called for {N} new bearing pads", up(pads["planned"]))
want(rf"asked {N} for each and the runner-up asked {N}. That {N} difference helped the low bidder {N} times", usd(pads["prices"][0]), usd(pads["prices"][1]), usd(adv), up(pads["planned"]))
want(rf"Only (\w+) pads were paid for. The other (\w+) took {N} of the lead", WORD[int(pads["final"])], WORD[int(cut)], usd(cut * adv))
want(rf"gave back {N}. At the amounts paid, the runner-up's prices come out {N} lower, about {N} of the job", usd(back), usd(end), P(end / B[1]["final"]))
want(rf"gave this contract a {N} chance", P(g["flip_chance"]))
want(rf"Lead on bid day \+{N} {N} pads not paid for \u2212{N} Two smaller changes \+{N} Lead at the amounts paid \u2212{N}", usd(gap), up(cut), usd(cut * adv), usd(back), usd(end))

T = W["tests"]
c, r = [t["corrected"] for t in T], [t["as_run"] for t in T]
want(rf"We saved {N} forecasts", up(sum(t["forecasts"] for t in T)))
want(rf"picks the right one {N} of the time in the first test and {N} in the second", *[P(x["auc"]["rerun"]) for x in c])
want(rf"winning gap alone gets {N} and {N}", *[P(x["auc"]["gap"]) for x in c])
for t, x in zip(T, c):
    want(rf"Contracts let in {t['lettings'][:4]}\u2013{t['lettings'][5:]} {N} finished contracts, {N} flipped", up(x["contracts"]), x["flips"])
score = lambda n, v, ci: (n, P(v), P(ci[0]), P(ci[1]))
rows = [[score("True Low", x["auc"]["rerun"], x["auc_range"]["rerun"]), score("One formula", x["one_formula"]["auc"], x["one_formula"]["auc_ci"]), score("Winning gap", x["auc"]["gap"], x["auc_range"]["gap"])] for x in c]
found = re.findall(rf"(True Low|One formula|Winning gap) {N} {N} to {N}", left)
if found != rows[0] + rows[1]:
    errors.append(f"score tables: page {found}, data {rows}")
used += 18
left = re.sub(rf"(True Low|One formula|Winning gap) {N} {N} to {N}", " # ", left)
pool = W["pooled"]
want(rf"That gets {N} and {N}. Across both tests the full replay is ahead by {N} points \(likely range {N} to {N}\)", *[P(x["one_formula"]["auc"]) for x in c], up(100 * (Decimal(str(pool["auc"]["rerun"])) - Decimal(str(pool["auc"]["one_formula"]))), 1), *[up(100 * Decimal(str(v)), 1) for v in pool["lead_of_rerun_ci"]["one_formula"]])
want(rf"the scores were {N} against {N} for the gap, then {N} against {N}. Corrected, they are {N} against {N}, then {N} against {N}", *[P(x["auc"][k], 1) for s in (r, c) for x in s for k in ("rerun", "gap")])
want(rf"likely {N} to {N} points in the first test and {N} to {N} in the second", *[up(100 * Decimal(str(v))) for x in c for v in x["lead_over_gap_range"]])

rates = sorted(((d["sets"]["2021-2022"]["rate"], d["sets"]["2023-2024"]["rate"]) for d in W["definitions"]), key=lambda x: -x[0])
want(rf"The flip rate runs from {N} to {N}, depending", P(rates[-1][0], 1), P(rates[0][0], 1))
part = left[left.index("How paid amounts are counted"):left.index("Prices are held fixed")]
page = re.findall(r"(\d+\.\d%) (\d+\.\d%)", part)
if page != [(P(a, 1), P(b, 1)) for a, b in rates]:
    errors.append(f"nine rules: page {page}, data {rates}")
used += 18
left = left.replace(part, re.sub(r"\d+\.\d%", " # ", part))
m = [s for s in M["sets"] if "renegotiated" in s["rule"]]
want(rf"flip is about {N} in the first test and {N} in the second, or {N} and {N} of the job. All flips together come to {N}", *[usd(round(s["median"] / 1000) * 1000) for s in m], *[up(s["median_percent"], 1) + "%" for s in m], P(m[0]["share_of_dollars_paid"], 1))
assert P(m[0]["share_of_dollars_paid"], 1) == P(m[1]["share_of_dollars_paid"], 1)
want(rf"When we checked, {N} of the 2021\u201322 contracts were finished and {N} of the 2023\u201324 ones", *[P(t["finished_share"]) for t in T])
want(rf"rate measured on {N} finished", up(W["headline"]["contracts"]))

days = sorted({x["let"] for x in D["contracts"]})
want(rf"{N} jobs bid in December 2026", len(D["contracts"]))
want(r"opened these bids on (\d+)\u2013(\d+) December 2026", *[date.fromisoformat(d).day for d in days])
b = {x["group"]: x for x in pool["bins"]}
want(rf"given about {N} flipped {N} of the time, and those given about {N} flipped {N}", *[P(b[k][f]) for k in ("(0.1, 0.2]", "(0.2, 0.3]") for f in ("said", "happened")])
edges = dict(low="forecast up to 5%", medium="forecast 5% to 30%", high="forecast over 30%")
short = lambda x: f"${up(x / 1e6, 1)}M" if x >= 1e6 else f"${up(x / 1e3)}k"
for G in D["groups"]:
    n = G["name"]
    jobs = sorted((x for x in D["contracts"] if x["group"] == n), key=lambda x: x["gap_percent"])
    want(rf"{n.capitalize()} {N} flipped in the past {N} of {N} test contracts, ({edges[n]}) {N} December jobs", P(Decimal(G["flips"]) / G["contracts"], 1), G["flips"], G["contracts"], edges[n], len(jobs))
    for x in jobs:
        want(rf"{x['county']}((?: \d)?) [A-Z][a-z ,-]+ (?:{re.escape(short(x['low_bid']))}) {x['bidders']} {re.escape(up(x['gap_percent'], 2 if x['gap_percent'] < 1 else 1))}%", " 1" if not x["prices_rebuild_totals"] else " 2" if x["history_share"] < .6 else "")
want(r"(\w+) more jobs had one bidder", WORD[len(D["not_scored"])].capitalize())
want(rf"2\. Only {N} of this job", P(min(x["history_share"] for x in D["contracts"])))
want(rf"Do this {N} times", "4,000")
H = W["headline"]
want(rf"That is {N} of {N} contracts let in 2021\u20132024, or {N} \(likely range {N} to {N}\)", H["flips"], up(H["contracts"]), P(H["rate"], 1), *[P(x, 1) for x in H["rate_range"]])
ret = date.fromisoformat(A["retrieved"])
want(r"retrieved (\d+ \w+ \d+)", f"{ret.day} {ret:%B %Y}")
want(rf"at most {N} items per contract", max(len(a["items"]) for a in A["auctions"]))
want(r"within three points of the full model on all (\w+)", WORD[len(A["auctions"])])
for known in (r"50% coin toss 100%", r"0% 16%", r"2021\u201322 2023\u201324", r"Katkhuda \(2016\)", r"A 2022 Michigan", r"1\. The item prices", r"FishMan2341"):
    left = re.sub(known, " # ", left)
for x in re.finditer(r"\S*\d\S*", left):
    errors.append("unexplained: ..." + left[max(0, x.start() - 50):x.end() + 20])

# the contract list, the head and the no-script note
for a, o in zip(A["auctions"], re.findall(r"<option value=\"(\d+)\">([^:]+):", raw), strict=True):
    if a["county"] != o[1]:
        errors.append(f"contract list: {o}")
want_raw = [f"about one in {one_in} finished contracts", f"prices came to {usd(B[1]['final'])} and the low bidder's to {usd(B[0]['final'])}"]
errors += [f"not in the page source: {w}" for w in want_raw if w not in html.unescape(raw)]

# the short page: same rule, every figure explained or it fails
left = words(front, "script|style|head|picture")
eight = round(W["headline"]["contracts"] / W["headline"]["flips"])
low, second = B[0], B[1]
assert low["bid"] == min(b["bid"] for b in B) and second["bid"] == sorted(b["bid"] for b in B)[1] and second["final"] == min(b["final"] for b in B)
want(rf"Winner {N} rubber pads at {N} each Second place {N} rubber pads at {N} each", up(pads["planned"]), usd(pads["prices"][0]), up(pads["planned"]), usd(pads["prices"][1]))
plan_says = f"The plan for this bridge had {up(pads['planned'])} rubber pads. Add up every part, and the winner is {usd(gap)} cheaper."
real_says = f"Texas paid for only {up(pads['final'])} pads. Now second place's prices add up to {usd(end)} less. Two smaller changes count too."
want(rf"had {N} rubber pads. Add up every part, and the winner is {N} cheaper", up(pads["planned"]), usd(gap))
want(rf"Winner {N} Second place {N}", usd(low["bid"]), usd(second["bid"]))
want(rf"paid for only {N} pads. Now second place's prices add up to {N} less", up(pads["final"]), usd(end))
want(rf"1 in {N} That is about how often the winner stopped being the cheapest. We checked {N} finished", eight, up(H["contracts"]))
rate = {G["name"]: up(Decimal(100 * G["flips"]) / G["contracts"]) for G in D["groups"]}
want(rf"Looked safe {N} in 100 lost the lead Looked shaky {N} in 100 lost the lead", rate["low"], rate["high"])
for x in re.finditer(r"\S*\d\S*", left):
    errors.append("short page, unexplained: ..." + left[max(0, x.start() - 50):x.end() + 20])
moved = sum(1 for i in items if i["final"] != i["planned"] and i["prices"][0] != i["prices"][1])
game = json.loads(re.search(r'id="data">(.*?)</script>', front)[1])
checks = {
    "two smaller changes": moved == 3,
    "game, plan": game["plan"] == dict(pads=pads["planned"], totals=[low["bid"], second["bid"]], told=plan_says),
    "game, real": game["real"] == dict(pads=pads["final"], totals=[low["final"], second["final"]], told=real_says),
    "game totals add up": all(abs(sum(i[k] * i["prices"][j] for i in items) - B[j][t]) < 1 for k, t in (("planned", "bid"), ("final", "final")) for j in (0, 1)),
    "pads drawn": front.count("<i>?</i>") == pads["planned"] and front.split('id="pads"')[1].split("</div>")[0].count("<i></i>") == pads["planned"],
    "one in eight drawn": front.split('road eight"')[1].split("</div>")[0].count("<i") == eight and front.count('class="hit"') == 1,
    "bars": f'--w:{rate["low"]}%' in front and f'--w:{rate["high"]}%' in front,
    "description": front.count(f"In about 1 in {eight} finished Texas road jobs") == 2,
}
errors += [f"short page: {k}" for k, ok in checks.items() if not ok]
print(f"{used} figures compared with web/*.json, {len(errors)} problems")
print("\n".join(errors))
sys.exit(bool(errors))
