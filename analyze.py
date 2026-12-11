"""Reproduce every number in the brief from the tagged reviews.

Inputs : data/raw/appstore_reviews.csv (from collect_reviews.py)
         data/tags/plaud_*.txt        (one line per Plaud review: idx segment work_use asks)
Outputs: data/plaud_tagged.csv        (review id, date, rating, tags; no review text)
         results.json                 (every figure quoted in the brief)
         report/charts/*.svg
"""
import csv
import glob
import json
import re
import statistics as st
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
SEGMENTS = {"M": "General business meetings", "S": "Sales and field", "C": "Consulting and coaching",
            "R": "Research and writing", "H": "Healthcare", "L": "Legal", "E": "Education",
            "P": "Personal", "U": "Unclear"}
ASKS = {"int": "Integrations and export", "app": "App quality and bugs", "acc": "Transcript and speaker accuracy",
        "team": "Team sharing and multi-device", "lang": "Language detection", "price": "Price and minutes",
        "hw": "Hardware and battery", "priv": "Privacy and compliance", "sup": "Support and billing"}

# ---------- load ----------
raw = [r for r in csv.DictReader(open(ROOT / "data/raw/appstore_reviews.csv")) if r["app"] == "Plaud"]
raw.sort(key=lambda r: r["date"])  # tag files index reviews in this order
tags = {}
for f in glob.glob(str(ROOT / "data/tags/plaud_*.txt")):
    for line in open(f):
        if line.startswith("#") or not line.strip():
            continue
        i, seg, work, asks = line.split()
        tags[int(i)] = (seg, int(work), [] if asks == "-" else asks.split(","))
assert len(tags) == len(raw), "every review needs exactly one tag line"

rows = []
for i, r in enumerate(raw):
    seg, work, asks = tags[i]
    rows.append({**r, "idx": i, "segment": seg, "work_use": work, "asks": asks, "rating": int(r["rating"])})

with open(ROOT / "data/plaud_tagged.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["idx", "review_id", "country", "date", "rating", "version", "segment", "work_use", "asks"])
    for r in rows:
        w.writerow([r["idx"], r["review_id"], r["country"], r["date"], r["rating"], r["version"],
                    r["segment"], r["work_use"], ";".join(r["asks"])])

def text(r):
    return f"{r['title']} {r['text']}"

def count_asks(rs):
    c = Counter()
    for r in rs:
        c.update(r["asks"])
    return c

# ---------- figures ----------
work = [r for r in rows if r["work_use"]]
other = [r for r in rows if not r["work_use"]]
res = {
    "reviews_all_apps": sum(1 for _ in csv.DictReader(open(ROOT / "data/raw/appstore_reviews.csv"))),
    "plaud_reviews": len(rows),
    "date_range": [rows[0]["date"], rows[-1]["date"]],
    "work_reviews": len(work),
    "work_share_pct": round(len(work) / len(rows) * 100),
    "avg_rating_work": round(st.mean(r["rating"] for r in work), 1),
    "avg_rating_other": round(st.mean(r["rating"] for r in other), 1),
    "work_segments": {SEGMENTS[k]: v for k, v in Counter(r["segment"] for r in work).most_common()},
    "work_asks": {ASKS[k]: v for k, v in count_asks(work).most_common()},
}

# rating by half-year
halves = {}
for r in rows:
    y, m = r["date"][:4], int(r["date"][5:7])
    key = f"{y} H{1 if m <= 6 else 2}"
    halves.setdefault(key, []).append(r["rating"])
res["rating_by_half"] = {k: {"avg": round(st.mean(v), 2), "n": len(v)} for k, v in sorted(halves.items()) if len(v) >= 30}
recent = [r for r in rows if r["date"] >= "2026-09"]
res["rating_sep_dec_2026"] = {"avg": round(st.mean(r["rating"] for r in recent), 2), "n": len(recent)}

# speaker-label complaints after the 4.0 update (Oct 2026 on)
spk = [r for r in rows if r["date"] >= "2026-10" and re.search(r"speaker", text(r), re.I)
       and r["rating"] <= 3]
res["speaker_complaints_oct_dec_2026"] = {"n": len(spk), "one_star": sum(r["rating"] == 1 for r in spk),
                                          "ids": [r["idx"] for r in spk]}
welsh = [r for r in rows if re.search(r"welsh", text(r), re.I)]
res["welsh_language_reviews"] = {"n": len(welsh), "from": welsh[0]["date"][:7], "to": welsh[-1]["date"][:7]}
billing = [r for r in rows if re.search(r"cancel|charged|refund", text(r), re.I)]
res["billing_complaints"] = len(billing)

# competitor keyword comparison (keyword match, not hand-read)
allrows = list(csv.DictReader(open(ROOT / "data/raw/appstore_reviews.csv")))
kw = {"team_or_integration": r"\b(team|teams|colleague\w*|share|sharing|shared|workspace|admin|integrat\w*|salesforce|hubspot|crm|outlook|calendar|notion|slack|zapier|api|mcp)\b"}
res["competitor_keyword_share_pct"] = {}
for app in ["Plaud", "Otter", "Granola", "Fireflies", "Read AI", "Notta"]:
    rs = [r for r in allrows if r["app"] == app]
    n = sum(bool(re.search(kw["team_or_integration"], text(r), re.I)) for r in rs)
    res["competitor_keyword_share_pct"][app] = {"pct": round(n / len(rs) * 100), "n": len(rs)}

# sizing range (inputs explained in the README)
inputs = {"paying_users": 1_500_000, "work_share": 0.40, "extra_seats_per_team": 4, "seat_price_usd_yr": 300}
res["sizing_inputs"] = inputs
work_users = inputs["paying_users"] * inputs["work_share"]
res["sizing_new_arr_usd"] = {f"{p}%": round(work_users * p / 100 * inputs["extra_seats_per_team"] * inputs["seat_price_usd_yr"])
                             for p in (1, 2, 5)}

json.dump(res, open(ROOT / "results.json", "w"), indent=2)
print(json.dumps(res, indent=2))

# ---------- charts (plain SVG, print-ready) ----------
BLUE, GRAY, INK, INK2, GRID = "#257de0", "#c4c4c4", "#191919", "#666666", "#e6e6e6"
FONT = "font-family='Helvetica, Arial, sans-serif'"
out = ROOT / "report/charts"
out.mkdir(parents=True, exist_ok=True)

def hbar(items, path, highlight, width=520, label_w=200, row_h=26):
    vmax = max(v for _, v in items)
    plot_w = width - label_w - 40
    h = row_h * len(items) + 10
    s = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {width} {h}' width='{width}' height='{h}' {FONT}>"]
    for i, (lab, v) in enumerate(items):
        y = 5 + i * row_h
        bw = max(2, v / vmax * plot_w)
        col = BLUE if lab in highlight else GRAY
        s.append(f"<text x='{label_w - 8}' y='{y + 15}' text-anchor='end' font-size='12' fill='{INK}'>{lab}</text>")
        s.append(f"<rect x='{label_w}' y='{y + 3}' width='{bw:.1f}' height='16' rx='3' fill='{col}'/>")
        s.append(f"<text x='{label_w + bw + 6}' y='{y + 15}' font-size='12' fill='{INK2}'>{v}</text>")
    s.append("</svg>")
    path.write_text("".join(s))

asks_items = list(res["work_asks"].items())
hbar(asks_items, out / "work_asks.svg",
     highlight={"Integrations and export", "Team sharing and multi-device", "Transcript and speaker accuracy"})
seg_items = [(k, v) for k, v in res["work_segments"].items() if k not in ("Personal", "Education", "Unclear")]
hbar(seg_items, out / "work_segments.svg", highlight={"Sales and field"})

# rating trend: one series, half-years
pts = list(res["rating_by_half"].items()) + [("Sep–Dec 26", res["rating_sep_dec_2026"])]
W, H, L, R, T, B = 540, 190, 40, 45, 24, 40
ymin, ymax = 3.0, 4.6
def px(i): return L + i * (W - L - R) / (len(pts) - 1)
def py(v): return T + (ymax - v) / (ymax - ymin) * (H - T - B)
s = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}' {FONT}>"]
for g in (3.0, 3.5, 4.0, 4.5):
    s.append(f"<line x1='{L}' x2='{W - R}' y1='{py(g):.1f}' y2='{py(g):.1f}' stroke='{GRID}' stroke-width='1'/>")
    s.append(f"<text x='{L - 6}' y='{py(g) + 4:.1f}' text-anchor='end' font-size='10' fill='{INK2}'>{g:.1f}</text>")
s.append("<polyline fill='none' stroke='%s' stroke-width='2' points='%s'/>" % (
    BLUE, " ".join(f"{px(i):.1f},{py(v['avg']):.1f}" for i, (_, v) in enumerate(pts))))
for i, (k, v) in enumerate(pts):
    s.append(f"<circle cx='{px(i):.1f}' cy='{py(v['avg']):.1f}' r='4.5' fill='{BLUE}' stroke='#fff' stroke-width='2'/>")
    s.append(f"<text x='{px(i):.1f}' y='{H - 22}' text-anchor='middle' font-size='10' fill='{INK2}'>{k}</text>")
    s.append(f"<text x='{px(i):.1f}' y='{H - 9}' text-anchor='middle' font-size='9' fill='{INK2}'>n={v['n']}</text>")
    s.append(f"<text x='{px(i):.1f}' y='{py(v['avg']) - 10:.1f}' text-anchor='middle' font-size='11' fill='{INK}'>{v['avg']:.2f}</text>")
s.append("</svg>")
(out / "rating_trend.svg").write_text("".join(s))
print("charts written")
