"""Corrected estimate-package reader (28 Dec 2026, after both sealed tests; see AMENDMENTS.md).

`packages.py` is the reader the locked test ran with and stays as it was. It has two faults, found by an independent audit:
1. it needed a four-digit line number, so lines numbered 1 to 999 without leading zeros were skipped;
2. an item note that begins "MATERIAL ..." or "CHANGE ORDER ..." was taken for a section heading and stopped the reading.
Real headings start at the left margin (x < 60); notes are indented (x > 100)."""
import re

from .packages import HEAD, NUM, num, rows_of

HEADING = re.compile(r"^(CONTRACT TIME STATEMENT|WORK PERFORMED THIS PERIOD|MATERIAL|CHANGE ORDER|STOCKPILE|SUBCONTRACT)")
LINE = re.compile(r"^\w{1,5}$")
CODE = re.compile(r"^\w{8}$")


def parse_pages(pages):
    """Same output as packages.parse_pages."""
    head, items, on = {}, [], False
    for pi, words in enumerate(pages):
        for r in rows_of(words):
            s = " ".join(w[4] for w in r)
            if pi == 0:
                for k, pat in HEAD.items():
                    m = re.search(pat, s)
                    if m and k not in head:
                        head[k] = m.group(1)
                m = re.search(r"ITEM EARNINGS\s+\$([\d,.]+)", s)
                if m and "earned" not in head:
                    head["earned"] = num(m.group(1))
            if "CONTRACT LINE ITEMS" in s:
                on = True
                continue
            if r[0][0] < 60 and "CONTRACT ID" not in s and HEADING.search(s):
                on = False
            if on and len(r) > 4 and r[0][0] < 30 and r[1][0] < 100 and LINE.match(r[0][4]) and CODE.match(r[1][4]):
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
