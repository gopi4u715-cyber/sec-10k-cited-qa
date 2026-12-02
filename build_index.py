"""Turn the 10-K HTML into citable chunks (chunks.json).
Each chunk keeps its Item (section) and nearest heading so answers can cite where they came from."""
import json
import re
import sys
import warnings

from bs4 import BeautifulSoup, NavigableString, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

SRC = sys.argv[1] if len(sys.argv) > 1 else "ntrs_10k_2025.html"
OUT = "chunks.json"
MAX_CHARS = 1800


def html_to_lines(path):
    soup = BeautifulSoup(open(path, "rb").read(), "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    for t in soup.find_all(style=re.compile(r"display:\s*none")):
        t.decompose()
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True).replace("\xa0", " ") for c in tr.find_all(["td", "th"])]
        cells = [c for c in cells if c and c not in ("$", ")", "%", "—")]
        tr.replace_with(NavigableString(" | ".join(cells) + "\n"))
    text = soup.get_text("\n").replace("\xa0", " ")
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n")]
    return [l for l in lines if l]


ITEM = re.compile(r"^ITEM\s+(\d+[A-C]?)\s*[–-]\s*(.+)$")


def is_heading(l):
    if len(l) > 90 or len(l) < 4 or l.endswith((".", ",", ";", ":")) or "|" in l:
        return False
    if re.fullmatch(r"[\d\s,.$%()-]+", l):
        return False
    return l[0].isupper() and len(l.split()) <= 12


def build(lines):
    start = next(i for i, l in enumerate(lines) if ITEM.match(l))  # the table of contents uses 'Item', the body uses 'ITEM'
    item, item_title, heading = "Front matter", "", ""
    chunks, buf = [], []

    def flush():
        nonlocal buf
        text = "\n".join(buf).strip()
        if len(text) > 80:
            chunks.append({"id": len(chunks), "item": item, "item_title": item_title,
                           "heading": heading, "text": text})
        buf = []

    for l in lines[start:]:
        m = ITEM.match(l)
        if m:
            flush()
            item, item_title, heading = f"Item {m.group(1)}", m.group(2).title(), ""
            continue
        if re.fullmatch(r"\d{1,3}", l):  # page numbers
            continue
        if "MANAGEMENT’S DISCUSSION AND ANALYSIS OF FINANCIAL CONDITION AND RESULTS OF OPERATIONS" == l.upper():
            continue  # running page header
        if is_heading(l):
            flush()
            heading = l
            continue
        buf.append(l)
        if sum(len(x) for x in buf) >= MAX_CHARS:
            flush()
    flush()
    return chunks


if __name__ == "__main__":
    chunks = build(html_to_lines(SRC))
    json.dump(chunks, open(OUT, "w"))
    print(f"Wrote {len(chunks)} chunks to {OUT}")
