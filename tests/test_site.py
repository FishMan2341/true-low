import html, json, re, shutil, subprocess, sys
from pathlib import Path
import pytest
R = Path(__file__).resolve().parent.parent
run = lambda *a: subprocess.run(a, cwd=R, check=True)


def test_site_is_built_from_the_current_data():
    run(sys.executable, "sitegen/build.py", "--check")


def test_every_number_on_the_page_matches_the_data():
    run(sys.executable, "sitegen/check_numbers.py")


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_page_replay_matches():
    run("node", "sitegen/check_replay.mjs")


PAGES = ("index.html", "details/index.html")
read = lambda p: (R / p).read_text(encoding="utf8")


def screens(page):
    """The words a reader sees, screen by screen. Scripts, picture descriptions and the no-JavaScript text are left out."""
    body = re.sub(r"(?s)<(script|picture|noscript)\b.*?</\1>", " ", page[page.index("<body"):])
    parts = re.split(r"(?=<section\b|<footer\b)", body)
    return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", p))).strip() for p in parts]


def test_front_page_is_short():
    page = read("site/index.html")
    n = [len([w for w in s.split() if re.search(r"\w", w)]) for s in screens(page)]
    assert sum(n) <= 250 and max(n) <= 60, n
    line = html.unescape(re.search(r"<h1>(.*?)</h1>", page)[1])
    assert len(line.split()) <= 10
    assert screens(page)[0] == f"True Low {line} Scroll"
    assert page.count("<button") == 1 and "<table" not in page and page.count('href="details/"') == 1


def test_front_page_numbers_come_from_the_data():
    """No figure is typed into the short page's template or its script, apart from "1 in" and "in 100"."""
    for s in screens(read("sitegen/index.template.html")):
        assert not re.search(r"\d", re.sub(r"{{\w+}}|\b1 in {{|\bin 100\b", "", s.replace("1 in {{", "{{"))), s
    assert not re.search(r"\d{2,}", read("site/front.js"))


def test_required_notices_are_on_both_pages():
    for p in PAGES:
        text = " ".join(screens(read(f"site/{p}")))
        assert "Data: Texas Department of Transportation. Not affiliated with or endorsed by it." in text, p
    assert "not the bridge in the story" in read("site/index.html")


def test_no_company_is_named_on_the_front_page():
    page = read("site/index.html").lower()
    for a in json.loads(read("site/auctions.json"))["auctions"]:
        for b in a["bidders"]:
            assert b["name"].lower() not in page and b["short"].lower() not in page


def test_links_and_old_addresses_work():
    pages = {p: read(f"site/{p}") for p in PAGES}
    ids = {p: set(re.findall(r'\bid="([^"]+)"', t)) for p, t in pages.items()}
    for p, t in pages.items():
        links = re.findall(r'(?:href|src)="([^"]+)"', t) + [u.split()[0] for s in re.findall(r'srcset="([^"]+)"', t) for u in s.split(",")]
        for link in links:
            if link.startswith("http"):
                continue
            path, _, anchor = link.partition("#")
            target = ((R / "site" / p).parent / path).resolve() if path else R / "site" / p
            target = target / "index.html" if target.is_dir() else target
            assert target.exists(), (p, link)
            if anchor:
                assert anchor in ids[target.relative_to(R / "site").as_posix()], (p, link)
    old = set(re.search(r"\^#\(([\w|]+)\)", pages["index.html"])[1].split("|"))
    assert {"play", "test", "limits", "december", "method"} <= old <= ids["details/index.html"]
    assert not old & ids["index.html"]


def test_details_page_keeps_everything_the_old_page_had():
    """Every id and every heading of the page as it stood before the move."""
    page = read("site/details/index.html")
    ids = set(re.findall(r'\bid="([^"]+)"', page))
    assert {"hero", "play", "tabs", "pick", "steps", "lanes", "go", "told", "items", "canvas", "all", "full", "test", "limits", "december", "method", "n1", "n2"} <= ids
    for h in ("rubber pads changed the order", "Two tests on jobs it had never seen", "One formula gets nearly as good a score", "Small print on the tests", "What this does not show", "The flip rate runs from", "The idea is not new", "jobs bid in December 2026", "How a forecast is made", "How a flip is counted", "Data and terms", "Who made it"):
        assert h in page, h
