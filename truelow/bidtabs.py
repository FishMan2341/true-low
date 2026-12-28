"""Parse TxDOT fixed-width bid tabulations: every bidder's unit price for every item."""
import re


def num(s):
    return float(s.replace(",", "").replace("$", ""))


def code8(raw):
    """Bid-tab item code -> 8-digit code used in estimate packages (drops the 3-digit special provision)."""
    return raw.zfill(8) if len(raw) <= 8 else raw[:-3].zfill(8)


def parse_bidtab(text):
    """Return (header dict, [(bidder, total, name)], [(code, desc, unit, qty, eng, {bidder: price})]) or None."""
    def g(p):
        m = re.search(p, text, re.M)
        return m.group(1) if m else None

    head = dict(cn=g(r"CONTRACT NUMBER\s+(\S+)"), job=(g(r"CONTROL\s+(\d{4}-\d\d-\d{3})") or "").replace("-", ""),
                date=g(r"DATE\s+(\d\d/\d\d/\d\d)"), type=g(r"^TYPE\s+(.*?)\s{2,}"), county=g(r"COUNTY\s+(.*?)\s{2,}"),
                est=g(r"\$\s*([\d,]+\.\d\d)\s+\*+ESTIMATE"))
    if not (head["cn"] and head["job"] and head["date"]):
        return None
    head["est"] = num(head["est"]) if head["est"] else None
    bidders = [(int(a), num(b), c.strip()) for a, b, c in
               re.findall(r"BIDDER\s+(\d+)\s+\$\s*([\d,]+\.\d\d)\s+(.*?)\s*$", text, re.M)]
    items, cols, ok = [], None, False
    for l in text.splitlines():
        if "ENG EST" in l:
            cols = [int(x) for x in re.findall(r"BIDDER\s+(\d+)", l)]
            continue
        if not cols:
            continue
        m = re.match(r"^\s{40,}BIDDERS\s+(\d+)(.*)$", l)
        if m:  # continuation line: bidders 4+, three per line
            if ok:
                for j, x in enumerate(re.findall(r"[\d,]*\.\d+", m.group(2))):
                    items[-1][5][int(m.group(1)) + j] = num(x)
            continue
        if re.match(r"^[ A-Z0-9]\s*\d{7,11}\s", l[:15]):
            ok = False
            mm = re.match(r"^(.{14})(.{40})\s*(\S+)\s+([\d,]+\.\d+)\s+(.*)$", l)
            if not mm:
                continue
            pr = [num(x) for x in re.findall(r"[\d,]*\.\d+", mm.group(5))]
            if len(pr) != len(cols) + 1:
                continue
            raw = re.sub(r"^[A-Z]\s*", "", l[:14].strip()).split()[-1]
            items.append((code8(raw), mm.group(2).strip(), mm.group(3), num(mm.group(4)), pr[0], dict(zip(cols, pr[1:]))))
            ok = True
    return head, bidders, items
