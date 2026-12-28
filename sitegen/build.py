"""Build the website from web/*.json. Every number on the page comes through here; none is typed into the template.

python sitegen/build.py          write site/index.html (the short page), site/details/index.html, site/auctions.json, site/replay.js
python sitegen/build.py --check  fail if any of them is out of date
python sitegen/build.py --share  also write work/share.html and work/launch.html (pictures and video)"""
import datetime as dt, html, json, re, sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

R = Path(__file__).resolve().parent.parent
REPO = "https://github.com/FishMan2341/true-low"
load = lambda p: json.loads((R / p).read_text(encoding="utf8"))
esc = html.escape
DASH = "\u2013"
LINE = "The cheapest road bid doesn't always stay the cheapest."
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def day(s, year=True):
    d = dt.date.fromisoformat(s)
    return f"{d.day} {d:%B}" + (f" {d.year}" if year else "")


def money(x, sign=False):
    return ("\u2212" if x < 0 else "+" if sign else "") + f"${abs(round(x)):,}"


def short(x):
    return f"${x / 1e6:.1f}M" if x >= 1e6 else f"${x / 1e3:.0f}k"


def fixed(x, d):
    """Round halves up, as a reader would, not to even."""
    return str(Decimal(str(x)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP))


def pct(x, d=0):
    return fixed(Decimal(repr(x)) * 100, d) + "%"


def number(x):
    return f"{x:,.0f}" if abs(x) >= 100 or x == round(x) else f"{x:,.1f}"


def company(name, P):
    """Names are printed in capitals on the bid tabulation. Same words, easier to read, legal ending dropped."""
    for e in P["legal"]:
        if name.endswith(e):
            name = name[:-len(e)]
    if name.endswith(" COMPANY") and len(name.split()) > 4:
        name = name[:-8]
    return " ".join(w if w in P["keep_upper"] else "and" if w == "AND" else "of" if w == "OF" else "-".join(p.capitalize() for p in w.split("-")) for w in name.split())


def auctions(P):
    """web/auctions.json with readable names and, per contract, the items that moved the low bidder's lead most."""
    out = load("web/auctions.json")
    for a in out["auctions"]:
        B = a["bidders"]
        rival = min(range(1, len(B)), key=lambda j: B[j]["final"])
        for b in B:
            b["short"] = company(b["name"], P)
        effect = [(i["final"] - i["planned"]) * (i["prices"][rival] - i["prices"][0]) for i in a["items"]]
        top = [k for k in sorted(range(len(effect)), key=lambda k: -abs(effect[k])) if abs(effect[k]) >= 1][:5]
        a["rival"] = rival
        a["top"] = [dict(item=k, plain=P["items"][a["items"][k]["code"]], unit=P["units"][a["items"][k]["unit"]], effect=round(effect[k], 2)) for k in top]
    return out


def lanes(a):
    """The road as it stands on bid day, so the page reads without JavaScript."""
    B, low, worst = a["bidders"], a["bidders"][0]["bid"], scale(a)
    out = ""
    for j, b in enumerate(B):
        gap = b["bid"] - low
        out += (f'<li class="lane{" low" if j == 0 else ""}{" first" if j == 0 else ""}" style="--y:{j}"><span class="rank">{j + 1}</span><span class="who"><span>{esc(b["short"])}</span></span>'
                f'<span class="track"><i class="bar" style="transform:scaleX({gap / worst:.4f})"></i><span class="gap" style="left:{100 * gap / worst:.2f}%">{"Lowest" if j == 0 else money(gap, True)}</span></span><span class="sum">{money(b["bid"])}</span></li>')
    return out


def scale(a):
    B = a["bidders"]
    lo = min(b["final"] for b in B)
    return max(max(b["bid"] for b in B) - B[0]["bid"], max(b["final"] for b in B) - lo)


def dots(rows, lo, hi):
    """Dot-and-range chart rows. rows: (label, value, range or None, class)."""
    x = lambda v: 100 * (v - lo) / (hi - lo)
    out = ""
    for label, v, ci, cls in rows:
        rng = f'<i class="ci" style="left:{x(ci[0]):.2f}%;width:{x(ci[1]) - x(ci[0]):.2f}%"></i>' if ci else ""
        tip = f"{label}: {pct(v)}" + (f", likely range {pct(ci[0])} to {pct(ci[1])}" if ci else "")
        out += (f'<tr class="{cls}"><th scope="row">{label}</th><td class="plot"><div title="{tip}">{rng}<i class="dot" style="left:{x(v):.2f}%"></i></div></td>'
                f'<td class="num">{pct(v)}</td><td class="num soft">{pct(ci[0]) + " to " + pct(ci[1]) if ci else ""}</td></tr>')
    return out


def values():
    P, W, M, D = load("sitegen/plain.json"), load("web/results.json"), load("web/money.json"), load("web/december_2026.json")
    A = auctions(P)["auctions"]
    H, T, pool = W["headline"], W["tests"], W["pooled"]
    g = A[0]
    assert g["county"] == "Grayson"

    # the worked example
    low, riv = g["bidders"][0], g["bidders"][g["rival"]]
    pads = g["items"][g["top"][0]["item"]]
    lead0, lead1 = riv["bid"] - low["bid"], riv["final"] - low["final"]
    others = [t["effect"] for t in g["top"][1:]]
    assert abs(lead0 + g["top"][0]["effect"] + sum(others) - lead1) < 1 and len(others) == 2 and abs(lead1 + g["difference"]) < 1
    steps, at, chart = [("Lead on bid day", lead0, True), (f"{number(pads['planned'] - pads['final'])} pads not paid for", g["top"][0]["effect"], False), ("Two smaller changes", sum(others), False), ("Lead at the amounts paid", lead1, True)], 0, ""
    lo, hi = -15000, 15000
    for label, v, total in steps:
        a, b = (0, v) if total else (at, at + v)
        at = b
        l, r = min(a, b), max(a, b)
        chart += (f'<tr class="{"total " if total else ""}{"down" if v < 0 else "up"}"><th scope="row">{label}</th><td class="plot"><div title="{label}: {money(v, True)}"><i class="zero"></i><i class="fall" style="left:{100 * (l - lo) / (hi - lo):.2f}%;width:{100 * (r - l) / (hi - lo):.2f}%"></i></div></td><td class="num">{money(v, True)}</td></tr>')

    # the two tests, on the corrected counts
    tests = ""
    for t in T:
        c, r = t["corrected"], t["as_run"]
        assert all(r["marks"].values()) and all(c["marks"].values())
        rows = [("True Low", c["auc"]["rerun"], c["auc_range"]["rerun"], "us"), ("One formula", c["one_formula"]["auc"], c["one_formula"]["auc_ci"], ""), ("Winning gap", c["auc"]["gap"], c["auc_range"]["gap"], "")]
        tests += (f'<figure><h3>Contracts let in {t["lettings"].replace("-", DASH)}</h3><p class="soft">{c["contracts"]:,} finished contracts, {c["flips"]} flipped</p><table class="chart score"><thead><tr><th scope="col">Method</th><th scope="col" class="axis"><span>50% coin toss</span><span>100%</span></th><th scope="col" class="num">Picks right</th><th scope="col" class="num">Likely range</th></tr></thead><tbody>'
                  + dots(rows, .5, 1) + "</tbody></table></figure>")
    c0, c1 = T[0]["corrected"], T[1]["corrected"]
    r0, r1 = T[0]["as_run"], T[1]["as_run"]
    f0, f1 = c0["one_formula"], c1["one_formula"]
    pts = lambda v: f"{100 * v:.0f}"

    # nine ways of counting
    names = ["Paid at the bid price (used here)", "Plus the same item at a new price", "Every line for the item, any price", "Deleted items kept as planned", "All change orders removed", "Lump-sum items kept as planned", "Items never paid at bid price kept as planned", "No item may halve or double", "Watering, erosion control and crash trucks left out"]
    keys = ["Quantity paid at the bid price", "Also count the same item", "Count every line", "Items deleted by change order", "Remove all change-order", "Lump-sum items", "Items never paid", "No item may", "Leave out watering"]
    rules = []
    for n, k, d in zip(names, keys, W["definitions"], strict=True):
        assert d["rule"].startswith(k), d["rule"]
        rules.append((n, d["sets"]["2021-2022"]["rate"], d["sets"]["2023-2024"]["rate"], n.endswith("(used here)")))
    rules.sort(key=lambda r: -r[1])
    ways = "".join(f'<tr class="{"us" if u else ""}"><th scope="row">{n}</th><td class="plot"><div title="{n}: {pct(a, 1)} and {pct(b, 1)}"><i class="dot later" style="left:{100 * b / .16:.2f}%"></i><i class="dot" style="left:{100 * a / .16:.2f}%"></i></div></td><td class="num">{pct(a, 1)}</td><td class="num soft">{pct(b, 1)}</td></tr>' for n, a, b, u in rules)
    rate = [r[1] for r in rules]
    assert pct(min(rate), 1) in H["condition"] and pct(max(rate), 1) in H["condition"]

    # money, second rule
    m = {s["lettings"]: s for s in M["sets"] if "renegotiated" in s["rule"]}
    m0, m1 = m["2021-2022"], m["2023-2024"]

    # December 2026
    groups, title = "", dict(low="Low", medium="Medium", high="High")
    edge = lambda x: pct(x)
    for G in D["groups"]:
        n, cs = G["name"], sorted((c for c in D["contracts"] if c["group"] == G["name"]), key=lambda c: c["gap_percent"])
        rng = f"forecast up to {edge(G['flip_chance_to'])}" if n == "low" else f"forecast over {edge(G['flip_chance_from'])}" if n == "high" else f"forecast {edge(G['flip_chance_from'])} to {edge(G['flip_chance_to'])}"
        rows = ""
        for c in cs:
            note = "" if c["prices_rebuild_totals"] else '<sup><a href="#n1">1</a></sup>'
            note += '<sup><a href="#n2">2</a></sup>' if c["history_share"] < .6 else ""
            work = c["work"].replace(" With Right And/Or Left Turn Lanes", "").replace("Surfacing/Roadway Restoration", "Surfacing or Road Restoration").replace(" & ", " and ").capitalize()
            rows += f'<tr><th scope="row"><b>{esc(c["county"])}</b>{note} <span>{esc(work)}</span></th><td class="num">{short(c["low_bid"])}</td><td class="num">{c["bidders"]}</td><td class="num">{fixed(c["gap_percent"], 2 if c["gap_percent"] < 1 else 1)}%</td></tr>'
        groups += (f'<section class="group" aria-labelledby="g-{n}"><h3 id="g-{n}">{title[n]}</h3><p class="rate"><b>{pct(G["flips"] / G["contracts"], 1)}</b> flipped in the past</p><div class="share" aria-hidden="true"><i style="width:{pct(G["flips"] / G["contracts"], 1)}"></i></div>'
                   f'<p class="soft">{G["flips"]} of {G["contracts"]} test contracts, {rng}</p><details open><summary>{len(cs)} December jobs</summary><table class="jobs"><thead><tr><th scope="col">County and work</th><th scope="col" class="num">Low bid</th><th scope="col" class="num">Bidders</th><th scope="col" class="num">Gap</th></tr></thead><tbody>{rows}</tbody></table></details></section>')
    mid = [b for b in pool["bins"] if b["group"] in ("(0.1, 0.2]", "(0.2, 0.3]")]
    odd = [c for c in D["contracts"] if not c["prices_rebuild_totals"]]
    thin = [c for c in D["contracts"] if c["history_share"] < .6]
    assert len(odd) == 2 and len(thin) == 1
    dates = sorted({c["let"] for c in D["contracts"]})
    draws = int(re.search(r"draws = (\d+)", (R / "web/replay.mjs").read_text(encoding="utf8"))[1])
    flipped = sum(a["flipped"] for a in A)
    one_in = round(1 / H["rate"])
    v = dict(
        repo=REPO, contracts=f'{H["contracts"]:,}', flips=H["flips"], rate=pct(H["rate"], 1), rate_lo=pct(H["rate_range"][0], 1), rate_hi=pct(H["rate_range"][1], 1), one_in=WORDS[one_in],
        hand=WORDS[len(A)], Hand=WORDS[len(A)].capitalize(), flipped=WORDS[flipped], Flipped=WORDS[flipped].capitalize(), draws=f"{draws:,}",
        tabs="".join(f'<button type="button" data-i="{i}" aria-pressed="{"true" if i == 0 else "false"}">{esc(a["county"])}</button>' for i, a in enumerate(A)),
        options="".join(f'<option value="{i}">{esc(a["county"])}: {esc(a["work"].lower())}</option>' for i, a in enumerate(A)),
        g_work=g["work"], g_county=g["county"], g_let=day(g["let"]), g_bidders=g["bidders_in_contract"], g_items=g["items_in_contract"], g_contract=g["contract"], lanes=lanes(g), g_n=len(g["bidders"]),
        g_low=money(low["bid"]), g_second=money(riv["bid"]), g_gap=money(lead0), g_planned=number(pads["planned"]), g_paid=WORDS[int(pads["final"])], g_cut=WORDS[int(pads["planned"] - pads["final"])], g_Cut=WORDS[int(pads["planned"] - pads["final"])].capitalize(),
        g_p0=money(pads["prices"][0]), g_p1=money(pads["prices"][g["rival"]]), g_adv=money(pads["prices"][g["rival"]] - pads["prices"][0]), g_lost=money(-g["top"][0]["effect"]), g_back=money(sum(others)), g_end=money(-lead1), g_f0=money(low["final"]), g_f1=money(riv["final"]), g_share=pct(-lead1 / riv["final"]), g_chance=pct(g["flip_chance"]), g_chart=chart,
        tests=tests, s0=pct(c0["auc"]["rerun"]), s1=pct(c1["auc"]["rerun"]), q0=pct(f0["auc"]), q1=pct(f1["auc"]), w0=pct(c0["auc"]["gap"]), w1=pct(c1["auc"]["gap"]),
        rs0=pct(r0["auc"]["rerun"], 1), rs1=pct(r1["auc"]["rerun"], 1), rw0=pct(r0["auc"]["gap"], 1), rw1=pct(r1["auc"]["gap"], 1), cs0=pct(c0["auc"]["rerun"], 1), cs1=pct(c1["auc"]["rerun"], 1), cw0=pct(c0["auc"]["gap"], 1), cw1=pct(c1["auc"]["gap"], 1),
        lead_lo0=pts(c0["lead_over_gap_range"][0]), lead_hi0=pts(c0["lead_over_gap_range"][1]), lead_lo1=pts(c1["lead_over_gap_range"][0]), lead_hi1=pts(c1["lead_over_gap_range"][1]),
        f_lead=f'{100 * (pool["auc"]["rerun"] - pool["auc"]["one_formula"]):.1f}', f_lo=f'{100 * pool["lead_of_rerun_ci"]["one_formula"][0]:.1f}', f_hi=f'{100 * pool["lead_of_rerun_ci"]["one_formula"][1]:.1f}',
        ways=ways, nways=WORDS[len(rules)], ways_lo=pct(min(rate), 1), ways_hi=pct(max(rate), 1), base0=pct(c0["rate"], 1), base1=pct(c1["rate"], 1),
        med0=f'${round(m0["median"], -3):,.0f}', med1=f'${round(m1["median"], -3):,.0f}', medp0=f'{m0["median_percent"]:.1f}%', medp1=f'{m1["median_percent"]:.1f}%', all0=pct(m0["share_of_dollars_paid"], 1), done0=pct(T[0]["finished_share"]), done1=pct(T[1]["finished_share"]),
        groups=groups, jobs=len(D["contracts"]), dec=f"{dt.date.fromisoformat(dates[0]).day}{DASH}{day(dates[-1])}", said1=pct(mid[0]["said"]), got1=pct(mid[0]["happened"]), said2=pct(mid[1]["said"]), got2=pct(mid[1]["happened"]), single=WORDS[len(D["not_scored"])].capitalize(), thin=pct(thin[0]["history_share"]),
        forecasts=f'{sum(t["forecasts"] for t in T):,}', retrieved=day(load("web/auctions.json")["retrieved"]))
    v |= front(v, low, riv, pads, H, D)
    return {k: str(x) for k, x in v.items()}


def front(v, low, riv, pads, H, D):
    """What the short page needs: the bridge job at both sets of amounts, the big number, and how often each group flipped."""
    planned, paid = int(pads["planned"]), int(pads["final"])
    groups = {g["name"]: fixed(100 * g["flips"] / g["contracts"], 0) for g in D["groups"]}
    told_plan = f"The plan for this bridge had {planned} rubber pads. Add up every part, and the winner is {v['g_gap']} cheaper."
    told_real = f"Texas paid for only {paid} pads. Now second place's prices add up to {v['g_end']} less. Two smaller changes count too."
    play = dict(plan=dict(pads=planned, totals=[round(low["bid"]), round(riv["bid"])], told=told_plan), real=dict(pads=paid, totals=[round(low["final"]), round(riv["final"])], told=told_real))
    n = round(1 / H["rate"])
    return dict(line=LINE, f_planned=planned, told_plan=told_plan, told_real=told_real, play=json.dumps(play), pads="<i></i>" * planned, asks="<i>?</i>" * planned,
                one_in_digit=n, eight='<i class="hit"></i>' + "<i></i>" * (n - 1), safe=groups["low"], shaky=groups["high"],
                story=f"In about 1 in {n} finished Texas road jobs, the winner was no longer the cheapest once the real amounts were used.",
                photo_alt="One huge concrete pillar for a new highway stands alone, with no road on it yet. Behind it are two-story houses.",
                share_alt=f"A huge concrete pillar for a new highway stands alone beside houses. The words next to it say: {LINE}")


def fill(name, v):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: v[m[1]], (R / "sitegen" / name).read_text(encoding="utf8"))


def render():
    v = values()
    return {"site/index.html": fill("index.template.html", v),
            "site/details/index.html": fill("details.template.html", v),
            "site/auctions.json": json.dumps(auctions(load("sitegen/plain.json")), ensure_ascii=False, separators=(",", ":")) + "\n",
            "site/replay.js": (R / "web/replay.mjs").read_text(encoding="utf8")}


if __name__ == "__main__":
    stale = []
    for path, text in render().items():
        p = R / path
        if "--check" in sys.argv:
            if not p.exists() or p.read_text(encoding="utf8") != text:
                stale.append(path)
        else:
            p.write_text(text, encoding="utf8", newline="\n")
    if "--share" in sys.argv:
        (R / "work").mkdir(exist_ok=True)
        for n in ("share", "launch"):
            if (R / f"sitegen/{n}.template.html").exists():
                (R / f"work/{n}.html").write_text(fill(f"{n}.template.html", values()), encoding="utf8", newline="\n")
    if stale:
        sys.exit("out of date: " + ", ".join(stale) + ". Run python sitegen/build.py")
