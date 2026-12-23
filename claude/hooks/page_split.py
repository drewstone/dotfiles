"""How much of a page's height is prose, and how much is charts, tables, tiles, images and code.

page_author.py refuses a page Write that is mostly prose (verdict()) and stamps every page with its split (line()).
Heights are estimates from the file alone, for a 760 px reading column: prose at 13 words a 24 px line; a chart, image
or canvas at its declared height, else 260 px; a table at 30 px a row. A chart or diagram is a top-level <svg> with at
least three shapes, a <canvas>, or an empty element whose id or class names a chart or plot (a script draws it). A page
the report skill's brief kit renders (<script id="brief" type="application/json">) is measured from its spec, block by
block. The page-author stamp, <head>, <script> and <style> count as nothing.
A page names its job (the report skill's references/page-jobs.md) with <meta name="page-job" content="<job>">. The
chart floor holds for a status or measure page and for a page that names no job; every page keeps the prose ceiling.
"""
import json
import math
import re
from html.parser import HTMLParser

COLUMN_PX, WORDS_PER_LINE, LINE_PX, ROW_PX, VISUAL_PX = 760, 13, 24, 30, 260
PROSE_MAX = 0.5  # at most half a page's height is prose
CHART_MIN = 0.25  # a page with numbers gives charts at least a quarter of it
NUMBERS_FOR_CHARTS = 10  # numeric tokens that make a page a page with numbers
SMALL_PX = 400  # a page shorter than this is a note, not a page, and is never refused
EXEMPT = re.compile(r'<meta\s+name="page-prose"\s+content="([^"]+)"', re.I)
JOB = re.compile(r'<meta\s+name="page-job"\s+content="([^"]+)"', re.I)
JOBS = ("status", "pick", "decide", "explain", "verify", "show", "research", "measure")
CHART_JOBS = {"status", "measure"}  # the jobs a chart serves; a pick, design review or explanation owes no chart floor

SKIP = {"script", "style", "head", "title", "noscript", "template"}
SHAPES = {"rect", "path", "line", "circle", "polyline", "polygon", "ellipse"}
CHARTISH = re.compile(r"(chart|plot|graph|spark|viz|heatmap)", re.I)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
BLOCKS = ("p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "div", "dd", "dt", "blockquote", "section", "figcaption")
BRIEF = re.compile(r'<script[^>]*id="brief"[^>]*type="application/json"[^>]*>(.*?)</script>', re.I | re.S)
NUMBER = re.compile(r"(?<![\w#-])\d[\d,.]*(?:\s?(?:%|ms|s|m|h|GB|MB|x))?")


def _px(value):
    m = re.match(r"\s*([\d.]+)\s*(px)?\s*$", value or "")
    return float(m[1]) if m else None


def _svg_height(attrs):
    h = _px(attrs.get("height"))
    if h:
        return h
    box = (attrs.get("viewbox") or "").replace(",", " ").split()
    try:
        w, vh = float(box[2]), float(box[3])
        return vh * min(1.0, COLUMN_PX / w) if w > 0 else VISUAL_PX
    except (IndexError, ValueError):
        return VISUAL_PX


def _prose_px(words):
    return math.ceil(words / WORDS_PER_LINE) * LINE_PX if words else 0


class _Html(HTMLParser):
    def __init__(self, label=0):
        super().__init__(convert_charrefs=True)
        self.px = dict.fromkeys(("text", "charts", "tables", "tiles", "images", "code"), 0.0)
        self.stack, self.skip, self.svg, self.table, self.pre, self.words, self.pending = [], 0, None, None, 0, 0, None
        self.prose = []
        self.label = label  # a run of at most this many words names a part of a drawing; it is not prose

    def _flush(self):
        if self.words > self.label:
            self.px["text"] += _prose_px(self.words)
        self.words = 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in VOID:
            if tag == "img" and not self.skip:
                self._flush()
                self.px["images"] += _px(a.get("height")) or VISUAL_PX
            return
        counted = tag in SKIP or a.get("id") == "page-author"
        self.pending = None if tag != "svg" else self.pending  # a container with markup of its own is not script-drawn
        if tag == "svg" and self.svg is None and not self.skip:
            self._flush()
            self.svg = [_svg_height(a), 0, len(self.stack)]
        elif self.svg is not None and tag in SHAPES:
            self.svg[1] += 1
        elif tag == "canvas" and not self.skip:
            self._flush()
            self.px["charts"] += _px(a.get("height")) or VISUAL_PX
        elif tag == "table" and self.table is None and not self.skip:
            self._flush()
            self.table = [0, len(self.stack)]
        elif tag == "tr" and self.table is not None:
            self.table[0] += 1
        elif tag == "pre":
            self._flush()
            self.pre += 1
        elif tag in ("video", "iframe") and not self.skip:
            self._flush()
            self.px["images"] += _px(a.get("height")) or VISUAL_PX
        elif tag in ("div", "figure", "section") and self.svg is None and not self.skip \
                and CHARTISH.search(a.get("id", "") + " " + a.get("class", "")):
            height = re.search(r"height:\s*([\d.]+)px", a.get("style", ""))
            self.pending = (tag, len(self.stack), float(height[1]) if height else VISUAL_PX)
        if counted:
            self.skip += 1
        self.stack.append((tag, counted))
        if tag in BLOCKS:
            self._flush()

    def handle_endtag(self, tag):
        while self.stack:
            name, counted = self.stack.pop()
            self.skip -= counted
            depth = len(self.stack)
            if self.pending and self.pending[:2] == (name, depth):
                self.px["charts"] += self.pending[2]
                self.pending = None
            if name == "svg" and self.svg is not None and self.svg[2] == depth:
                if self.svg[1] >= 3 and self.svg[0] >= 40:  # an icon is neither chart nor text
                    self.px["charts"] += self.svg[0]
                self.svg = None
            elif name == "table" and self.table is not None and self.table[1] == depth:
                self.px["tables"] += self.table[0] * ROW_PX + 6
                self.table = None
            elif name == "pre":
                self.pre = max(0, self.pre - 1)
            if name == tag:
                break
        if tag in BLOCKS:
            self._flush()

    def handle_data(self, data):
        if self.skip or self.svg is not None:
            return
        self.prose.append(data)
        if self.table is not None:
            return
        if self.pre:
            self.px["code"] += data.count("\n") * 18
        else:
            self.words += len(data.split())


def _words(value):
    """Words in every string under value, tags stripped."""
    if isinstance(value, str):
        return len(re.sub(r"<[^>]+>", " ", value).split())
    if isinstance(value, dict):
        return sum(_words(v) for v in value.values())
    if isinstance(value, list):
        return sum(_words(v) for v in value)
    return 0


def _n(block, *keys):
    for key in keys:
        if isinstance(block.get(key), list):
            return len(block[key])
    return 0


CHART_BLOCKS = {  # the brief kit's drawn blocks: height in px from their rows
    "grouped": lambda b: _n(b, "rows") * 30 + 70, "hbars": lambda b: _n(b, "rows") * 28 + 40,
    "stack": lambda b: 110, "waterfall": lambda b: _n(b, "rows") * 28 + 60, "strip": lambda b: 90,
    "timeline": lambda b: _n(b, "lanes") * 44 + 70, "hist": lambda b: 230, "dots": lambda b: 210,
    "heatmap": lambda b: _n(b, "rows") * 24 + 60, "lines": lambda b: 260, "hills": lambda b: _n(b, "rows") * 56 + 30,
    "flow": lambda b: 210,
}


def _measured(html_text, label=0):
    parser = _Html(label)
    try:
        parser.feed(html_text)
        parser.close()
    except Exception:  # a page the parser cannot finish is measured as far as it read
        pass
    parser._flush()
    return parser


def _brief_block(block, px):
    kind = block.get("type")
    if kind == "picture":  # the author's drawing: its labels belong to it, and a line of text or more is prose
        drawn = _measured(block.get("html") or "", WORDS_PER_LINE).px
        if not drawn["charts"] and not drawn["images"]:
            drawn["charts"] = VISUAL_PX
        for k, v in drawn.items():
            px[k] += v
        return
    if kind in CHART_BLOCKS:
        px["charts"] += CHART_BLOCKS[kind](block)
    elif kind == "tiles":
        px["tiles"] += 130
    elif kind == "table":
        px["tables"] += (_n(block, "rows") + 1) * ROW_PX
    elif kind == "cols":
        inner = dict.fromkeys(px, 0.0)
        for child in block.get("blocks") or []:
            _brief_block(child, inner)
        for k, v in inner.items():  # side-by-side panels share the height
            px[k] += v / max(1, int(block.get("cols") or 2))
    else:  # text, callout and the card blocks (board, events, steps, bets, decisions) read as prose
        px["text"] += _prose_px(_words(block)) + 16 * max(1, _n(block, "rows", "items"))


def _brief(spec):
    px = dict.fromkeys(("text", "charts", "tables", "tiles", "images", "code"), 0.0)
    px["text"] += _prose_px(_words({k: v for k, v in spec.items() if k not in ("sections", "stats")}))
    if spec.get("stats"):
        px["tiles"] += 130
    for section in spec.get("sections") or []:
        px["text"] += _prose_px(_words([section.get("title", ""), section.get("lede", "")]))
        for block in section.get("blocks") or []:
            _brief_block(block, px)
    return px


def split(html_text):
    """{"px": height per kind, "share": fraction per kind, "prose": text+code fraction, "numbers": numeric tokens}."""
    brief = BRIEF.search(html_text)
    try:
        spec = json.loads(brief[1]) if brief else None
    except ValueError:
        spec = None
    if isinstance(spec, dict):
        px, numbers = _brief(spec), len(NUMBER.findall(brief[1]))
    else:
        parser = _measured(html_text)
        px, numbers = parser.px, len(NUMBER.findall(" ".join(parser.prose)))
    total = sum(px.values())
    share = {k: (v / total if total else 0.0) for k, v in px.items()}
    return {"px": px, "share": share, "total": total, "prose": share["text"] + share["code"], "numbers": numbers}


def line(result):
    """'text 48% · charts 31% · tables 21%': the kinds at 1% or more, largest first."""
    parts = sorted(((v, k) for k, v in result["share"].items() if v >= 0.005), reverse=True)
    return " · ".join(f"{k} {round(v * 100)}%" for v, k in parts) or "empty"


def verdict(html_text):
    """None when the page may be written; else the reason it may not, naming its measured split."""
    if EXEMPT.search(html_text):
        return None
    r = split(html_text)
    if r["total"] < SMALL_PX:
        return None
    short = []
    if r["prose"] > PROSE_MAX:
        short.append(f"{round(r['prose'] * 100)}% prose, over the {round(PROSE_MAX * 100)}% limit")
    gallery = r["share"]["images"] >= 0.5  # screenshots or slides under review carry their own picture
    job = (JOB.search(html_text) or [None, ""])[1].strip().lower()
    charted = job in CHART_JOBS or job not in JOBS  # an unnamed or unknown job keeps the floor
    if charted and r["numbers"] >= NUMBERS_FOR_CHARTS and r["share"]["charts"] < CHART_MIN and not gallery:
        short.append(f"{round(r['share']['charts'] * 100)}% charts for {r['numbers']} numbers, under the "
                     f"{round(CHART_MIN * 100)}% floor")
    if not short:
        return None
    named = f"a {job} page" if job in JOBS else "a page that names no job"
    return (f"This page measures {line(r)}: {' and '.join(short)}; it is {named}. A page is at most half prose, and a status "
            "or measure page with numbers, or one that names no job, gives charts at least a quarter of its height. "
            "Name the job first (the report skill's references/page-jobs.md) as "
            f'<meta name="page-job" content="{"|".join(JOBS)}">: a pick, show, explain, verify, decide or research page '
            "takes the form its job needs and owes no chart floor. For a status or measure page, draw each comparison, "
            "series, breakdown and timeline as a chart (the brief kit's blocks, or inline SVG), keep tables for lookups, "
            "and cut the prose a chart now says. A page that is prose by nature, such as a letter to send, declares "
            '<meta name="page-prose" content="<why>">.')


if __name__ == "__main__":
    import sys
    for path in sys.argv[1:]:
        text = open(path, errors="replace").read()
        r = split(text)
        print(f"{round((1 - r['prose']) * 100):3d}% visual  {'REFUSE' if verdict(text) else 'ok    '}  {line(r):52s}  "
              f"{path.rsplit('/', 1)[-1][:56]}")
