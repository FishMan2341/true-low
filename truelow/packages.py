"""Parse TxDOT contractor's estimate packages (PDF): bid quantity, net change-order quantity, quantity paid to date."""
import re

NUM = re.compile(r"^-?[\d,]*\.\d+-?$")
HEAD = dict(cn=r"CONTRACT:\s*(\d{8})", etype=r"ESTIMATE TYPE:\s*(\w+)", acc=r"ACCEPTED DATE:\s*(\S+)",
            report=r"REPORT DATE:\s*(\d\d/\d\d/\d\d)", let=r"LETTING DATE:\s*(\S+)")


def num(s):
    neg = "-" in s
    return (-1 if neg else 1) * float(s.replace(",", "").strip("-"))


def rows_of(words):
    """Cluster (x0, y0, x1, y1, text, ...) words into visual rows, each sorted left to right."""
    rows = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        c = (w[1] + w[3]) / 2
        if rows and abs(c - rows[-1][0]) < 3:
            rows[-1][1].append(w)
        else:
            rows.append([c, [w]])
    return [sorted(r, key=lambda w: w[0]) for _, r in rows]


def parse_pages(pages):
    """pages: list of word lists. Returns (header, [(line, code, desc, unit, price, bid_qty, co_qty, paid_qty, amount)])."""
    head, items, on = {}, [], False
    for pi, words in enumerate(pages):
        for r in rows_of(words):
            s = " ".join(w[4] for w in r)
            if pi == 0:
                for k, pat in HEAD.items():
                    m = re.search(pat, s)
                    if m and k not in head:
                        head[k] = m.group(1)
            if "CONTRACT LINE ITEMS" in s:
                on = True
                continue
            if "CONTRACT ID" not in s and re.search(
                    r"^(CONTRACT TIME STATEMENT|WORK PERFORMED THIS PERIOD|MATERIAL|CHANGE ORDER|STOCKPILE|SUBCONTRACT)", s):
                on = False
            if on and len(r) > 4 and re.match(r"^\d{4} \w{8} ", s + " "):
                v = [num(w[4]) for w in r if NUM.match(w[4]) and w[0] > 360]
                if len(v) != 5:
                    continue
                desc = " ".join(w[4] for w in r[2:] if 130 < w[0] < 330)
                unit = " ".join(w[4] for w in r[2:] if 330 <= w[0] <= 370 and not NUM.match(w[4]))
                items.append((r[0][4], r[1][4], desc, unit, *v))
    return head, items


def parse_pdf(path):
    import pymupdf
    with pymupdf.open(path) as d:
        return parse_pages([p.get_text("words") for p in d])
