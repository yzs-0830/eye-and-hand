"""Per-slide metrics for a deck made of HTML slide files.

Usage:
  python3 deck_metrics.py <deck> [--key HEX ...]

<deck> is one of:
  - a single .html file whose slides are <section> or <div> elements with "slide" in their class;
  - a folder of slide .html files (one slide per file);
  - a folder containing project/slides/*.html (with an optional project/deck.json whose "order" lists the slide ids).

Body length = Chinese characters + English words, excluding notes (<aside>) and inline SVG.
Key = elements in a key colour: by default the key colours of the four themes
(朱墨本 #B53A22, 冰淇淋 #B23B53 / #D96E7E, 鳶尾花 #4B2A8C), plus any element whose class
contains "key", including SVG shapes filled or stroked in a key colour. Pass --key to count
your own colours instead. Borders are included, so treat the count as an upper bound. 藍曬 emphasises with paper white, which cannot be told from
other white text here; read it by eye.
Time cue = a note starting with 「（約 N 秒）」.
"""
import argparse, glob, json, os, re, statistics

DEFAULT_KEYS = ["#B53A22", "#B23B53", "#D96E7E", "#4B2A8C"]


def slide(sid, h, keys):
    notes = " ".join(re.findall(r"<aside[^>]*>(.*?)</aside>", h, re.S))
    nonotes = re.sub(r"<aside[^>]*>.*?</aside>", "", h, flags=re.S)
    body = re.sub(r"<svg.*?</svg>", "", nonotes, flags=re.S)
    title = (re.search(r"<h[12][^>]*>(.*?)</h[12]>", body, re.S)
             or re.search(r'<(?:p|div)[^>]*class="(?:t|title)\b[^"]*"[^>]*>(.*?)</(?:p|div)>', body, re.S))
    key = len(re.findall(r'class="[^"]*\bkey\b', nonotes)) + sum(nonotes.upper().count(k.upper()) for k in keys)
    text = re.sub(r"<[^>]+>", " ", body)
    size = lambda s: len(re.findall(r"[一-鿿]", s)) + len(re.findall(r"[A-Za-z]+", s))
    cue = re.search(r"（約\s*(\d+)\s*秒）", notes)
    return dict(id=sid,
                title=re.sub(r"<[^>]+>", "", title.group(1)).strip() if title else "",
                body=size(text), key=key, notes=size(notes),
                sec=int(cue.group(1)) if cue else None)


def split_single(path):
    h = open(path, encoding="utf-8").read()
    h = re.sub(r"<style.*?</style>|<script.*?</script>", "", h, flags=re.S)
    starts = [m.start() for m in re.finditer(r'<(section|div)\b[^>]*class="[^"]*\bslide\b[^"]*"', h)]
    return [("%02d" % (i + 1), h[a:(starts[i + 1] if i + 1 < len(starts) else len(h))]) for i, a in enumerate(starts)]


def find_slides(target):
    if os.path.isfile(target):
        return split_single(target)
    nested = os.path.join(target, "project", "slides")
    base = nested if os.path.isdir(nested) else target
    files = {os.path.basename(p)[:-5]: p for p in glob.glob(os.path.join(base, "*.html"))}
    order = None
    deck = os.path.join(target, "project", "deck.json")
    if os.path.exists(deck):
        order = json.load(open(deck, encoding="utf-8")).get("order")
    return [(i, open(files[i], encoding="utf-8").read()) for i in (order or sorted(files)) if i in files]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--key", nargs="+", help="key colour hex values to count (default: the four themes)")
    a = ap.parse_args()
    rows = [slide(i, h, a.key or DEFAULT_KEYS) for i, h in find_slides(a.deck)]
    if not rows:
        print("No slides found.")
        return
    for r in rows:
        print("%-18s body=%4d key=%d notes=%4d sec=%-4s %s" % (r["id"], r["body"], r["key"], r["notes"], r["sec"], r["title"][:34]))
    content = [r for r in rows if r["body"] > 20]
    timed = [r for r in rows if r["sec"]]
    if content:
        print("\ncontent slides: %d  body median %d  max %d  key median %s" % (
            len(content), statistics.median(r["body"] for r in content),
            max(r["body"] for r in content), statistics.median(r["key"] for r in content)))
    if timed:
        total = sum(r["sec"] for r in timed)
        rate = statistics.median(r["notes"] / r["sec"] for r in timed)
        print("timed slides: %d  total %d s (%.1f min)  notes chars per second (median) %.1f" % (len(timed), total, total / 60, rate))


if __name__ == "__main__":
    main()
