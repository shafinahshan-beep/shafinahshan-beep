#!/usr/bin/env python3
"""Animated SVG cards for the profile README.

  python profile/render.py            render every card into profile/cards/
  STATIC=1 python profile/render.py   render finished frames, no motion

With GITHUB_TOKEN set (the Action does this) it refreshes profile/data.json first.
If that fetch fails, the last saved data is used. Replace photo.jpg to change the portrait.
"""
import base64, datetime as dt, io, json, math, os, random, urllib.request
from html import escape
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image

USER = "shafinahshan-beep"
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "cards"
STATIC = os.environ.get("STATIC") == "1"
W, HALF, GAP = 860, 422, 8   # GAP is clear space around every card
BG, PANEL, LINE = "#0B1411", "#12201A", "#22382E"
TEXT, MUTE = "#E8F3EC", "#8FA99C"
GREEN, AMBER = "#3FE08A", "#FFB547"
RAMP = ["#16251E", "#1C5A3D", "#279A62", GREEN, AMBER]
FONTS = {"d7": "unbounded-latin-700-normal", "d8": "unbounded-latin-800-normal",
         "m4": "martian-mono-latin-400-normal", "m6": "martian-mono-latin-600-normal"}
TT = {k: TTFont(ROOT / "fonts" / f"{v}.woff") for k, v in FONTS.items()}
ICONS = json.loads((ROOT / "icons.json").read_text())
random.seed(7)


# ---------- data ----------
def fetch(token):
    q = """query($u:String!){user(login:$u){
      contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{
        languages(first:10){edges{size node{name}}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    user = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    langs = {}
    for r in user["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return {"days": [[d["date"], d["contributionCount"]] for w in weeks for d in w["contributionDays"]],
            "languages": langs}


def load():
    f = ROOT / "data.json"
    if os.environ.get("GITHUB_TOKEN"):
        try:
            f.write_text(json.dumps(fetch(os.environ["GITHUB_TOKEN"])))
        except Exception as e:
            print("Could not refresh data, using the saved copy:", e)
    return json.loads(f.read_text())


def summary(days):
    counts = [c for _, c in days]
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    tail = counts[:-1] if counts[-1] == 0 else counts   # today may still be empty
    cur = 0
    for c in reversed(tail):
        if not c:
            break
        cur += 1
    return dict(total=sum(counts), current=cur, longest=best, peak=max(counts),
                active=sum(1 for c in counts if c))


# ---------- svg helpers ----------
def width(s, font, size):
    t = TT[font]
    cmap, hm = t.getBestCmap(), t["hmtx"]
    return sum(hm[cmap[ord(c)]][0] for c in s) * size / t["head"].unitsPerEm


def shade(h, k):
    c = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    c = [v * k if k <= 1 else v + (255 - v) * (k - 1) for v in c]
    return "#%02X%02X%02X" % tuple(int(min(255, v)) for v in c)


def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}"{extra}/>'


class Card:
    def __init__(self, name, h, label, w=W, bg=PANEL):
        self.name, self.h, self.w, self.label, self.bg = name, h, w, label, bg
        self.body, self.css, self.chars = [], [], {}

    def add(self, *s):
        self.body += s

    def text(self, x, y, s, font="m4", size=16, fill=TEXT, anchor="start", extra=""):
        self.chars.setdefault(font, set()).update(s)
        a = "" if anchor == "start" else f' text-anchor="{anchor}"'
        return f'<text class="{font}" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{a}{extra}>{escape(s)}</text>'

    def face(self, k):
        o = subset.Options()
        o.flavor, o.layout_features = "woff", ["kern"]
        f = TTFont(ROOT / "fonts" / f"{FONTS[k]}.woff")
        s = subset.Subsetter(o)
        s.populate(unicodes=[ord(c) for c in self.chars[k]])
        s.subset(f)
        f.flavor = "woff"
        b = io.BytesIO()
        f.save(b)
        d = base64.b64encode(b.getvalue()).decode()
        return f"@font-face{{font-family:{k};src:url(data:font/woff;base64,{d})}}.{k}{{font-family:{k},monospace}}"

    def save(self):
        still = "*{animation:none!important}.go{display:none}.lit{opacity:1!important}"
        css = "".join(self.face(k) for k in sorted(self.chars)) + "text{white-space:pre}" + "".join(self.css)
        css += still if STATIC else f"@media(prefers-reduced-motion:reduce){{{still}}}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-GAP} {-GAP} {self.w+2*GAP} {self.h+2*GAP}" width="{self.w+2*GAP}" height="{self.h+2*GAP}" '
               f'role="img" aria-label="{escape(self.label)}"><title>{escape(self.label)}</title><style>{css}</style>'
               f'<rect x=".5" y=".5" width="{self.w-1}" height="{self.h-1}" rx="14" fill="{self.bg}" stroke="{LINE}"/>'
               + "".join(self.body) + "</svg>")
        (OUT / f"{self.name}.svg").write_text(svg)


# ---------- cards ----------
def hero(s):
    c = Card("01-hero", 268, f"Rafi, backend developer and CSE student at CUET. {s['total']} contributions in the last year.", bg=BG)
    cx, cy, r, n = 158, 134, 76, 30
    img = Image.open(ROOT / "photo.jpg").convert("RGB")
    k = min(img.size)
    img = img.crop(((img.width - k) // 2, (img.height - k) // 2, (img.width + k) // 2, (img.height + k) // 2))
    b = io.BytesIO()
    img.resize((420, 420), Image.LANCZOS).save(b, "JPEG", quality=84)
    small, cell = img.resize((n, n), Image.BOX), 2 * r / n
    c.css.append("@keyframes px{from{opacity:0;transform:translateY(-46px)}to{opacity:1;transform:none}}"
                 "@keyframes in{from{opacity:0}to{opacity:1}}@keyframes blink{50%{opacity:0}}"
                 ".p{animation:px .5s cubic-bezier(.2,.8,.3,1) both}.photo{animation:in 1.1s 2.7s both}.cur{animation:blink 1s steps(1) infinite}")
    # ring: one segment per week, coloured by that week's work
    weeks = [sum(x[1] for x in s["days"][max(0, i - 7):i]) for i in range(len(s["days"]), 0, -7)][:52][::-1]
    top = max(weeks) or 1
    for i, v in enumerate(weeks):
        a = -math.pi / 2 + 2 * math.pi * i / len(weeks)
        lvl = 0 if not v else min(4, 1 + int(3.99 * v / top))
        r1, r2 = r + 9, r + 13 + 9 * (v / top) ** .5
        c.add(f'<line x1="{cx+r1*math.cos(a):.1f}" y1="{cy+r1*math.sin(a):.1f}" x2="{cx+r2*math.cos(a):.1f}" y2="{cy+r2*math.sin(a):.1f}" '
              f'stroke="{RAMP[lvl] if lvl else LINE}" stroke-width="3" stroke-linecap="round"/>')
    c.add(f'<clipPath id="c"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath><g clip-path="url(#c)">')
    for y in range(n):
        for x in range(n):
            if math.hypot(x + .5 - n / 2, y + .5 - n / 2) > n / 2 + .8:
                continue
            d = (n - y) / n * 1.5 + random.random() * .8
            c.add(f'<rect class="p" style="animation-delay:{d:.2f}s" x="{cx-r+x*cell:.1f}" y="{cy-r+y*cell:.1f}" width="{cell-.7:.1f}" height="{cell-.7:.1f}" fill="#%02x%02x%02x"/>' % small.getpixel((x, y)))
    c.add(f'<image class="photo" x="{cx-r}" y="{cy-r}" width="{2*r}" height="{2*r}" href="data:image/jpeg;base64,{base64.b64encode(b.getvalue()).decode()}"/></g>')
    orbit = ["typescript", "nodedotjs", "postgresql", "redis", "docker", "rabbitmq"]
    R = 113
    spin = lambda a, b, x, y: "" if STATIC else f'<animateTransform attributeName="transform" type="rotate" from="{a} {x} {y}" to="{b} {x} {y}" dur="70s" repeatCount="indefinite"/>'
    c.add("<g>", spin(0, 360, cx, cy))
    for i, k in enumerate(orbit):
        a = math.radians(-60 + 60 * i)
        x, y = round(cx + R * math.cos(a), 1), round(cy + R * math.sin(a), 1)
        c.add(f'<g>{spin(360, 0, x, y)}<circle cx="{x}" cy="{y}" r="11" fill="{PANEL}" stroke="{LINE}"/>'
              f'<path transform="translate({x-6:.1f} {y-6:.1f}) scale(.5)" d="{ICONS[k]["path"]}" fill="{TEXT}"/></g>')
    c.add("</g>")
    X = 330
    c.add(c.text(X, 62, "~/rafi $ whoami", size=12.5, fill=MUTE))
    c.add(c.text(X - 2, 108, "Rafi", "d7", 44))
    lines = ["Backend developer", "CSE student at CUET", "Founder of Turvonex"]
    if STATIC:
        c.add(c.text(X, 138, lines[0], "m6", 15, GREEN))
    else:
        T = 12
        for i, l in enumerate(lines):
            w = width(l, "m6", 15) + 2
            a, b2 = i / 3, (i + 1) / 3
            typed = a + .10
            kt = f"0;{a:.4f};{typed:.4f};{b2-.03:.4f};{b2-.001:.4f};1"
            c.add(f'<clipPath id="t{i}"><rect x="{X}" y="122" height="24" width="0"><animate attributeName="width" dur="{T}s" repeatCount="indefinite" keyTimes="{kt}" values="0;0;{w:.0f};{w:.0f};0;0"/></rect></clipPath>'
                  f'<g clip-path="url(#t{i})" class="{"" if i == 0 else "go"}">{c.text(X, 138, l, "m6", 15, GREEN)}</g>')
        c.css.append("@media(prefers-reduced-motion:reduce){[clip-path='url(#t0)']{clip-path:none}}")
    c.add(c.text(X, 162, "Dhaka, Bangladesh. Open to work.", size=12.5, fill=MUTE))
    c.add(f'<path d="M{X} 184H824" stroke="{LINE}"/>')
    for x, v, l in [(X, s["total"], "contributions"), (X + 150, s["current"], "day streak"), (X + 300, s["peak"], "best day")]:
        c.add(c.text(x, 213, str(v), "d7", 18, AMBER if l == "day streak" else TEXT), c.text(x, 233, l, size=12, fill=MUTE))
    c.save()


def about():
    rows = [("/about", '{ "does": "APIs, queues, infra" }'),
            ("/building", '{ "project": "BackStack" }'),
            ("/org", '{ "founder_of": "Turvonex" }'),
            ("/learning", '{ "studying": "CSE", "at": "CUET" }'),
            ("/status", '{ "open_to_work": true }')]
    c = Card("02-about", 284, "About Rafi: builds APIs, queues and infrastructure, is building BackStack, studies CSE at CUET, open to work.", w=HALF)
    c.css.append("@keyframes a{from{opacity:0}to{opacity:1}}.a{animation:a .25s both}")
    for i, (p, j) in enumerate(rows):
        y, t = 38 + 50.5 * i, .5 + i * 1.3
        c.add(f'<g class="a" style="animation-delay:{t}s">', c.text(26, y, "GET", "m6", 12.5, AMBER), c.text(64, y, p, "m6", 12.5), "</g>")
        c.add(f'<g class="a" style="animation-delay:{t+.6}s">', c.text(396, y, "200", size=12, fill=GREEN, anchor="end"), c.text(64, y + 20, j, size=12, fill=MUTE), "</g>")
    c.save()


def stack():
    c = Card("03-stack", 284, "Stack: " + ", ".join(v["name"] for v in ICONS.values()), w=HALF)
    c.css.append("@keyframes k{0%,14%,100%{transform:none}5%,8%{transform:translateY(4px)}}.k{animation:k 7s infinite}")
    step = (HALF - 40) / 4
    for i, v in enumerate(ICONS.values()):
        x, y = 20 + step * (i % 4) + step / 2 - 19, 26 + 85 * (i // 4)
        c.add(f'<rect x="{x:.1f}" y="{y+5}" width="38" height="38" rx="8" fill="#1B3528"/>'
              f'<g class="k" style="animation-delay:{.8+i*.25:.2f}s"><rect x="{x:.1f}" y="{y}" width="38" height="38" rx="8" fill="#2A5040"/>'
              f'<path transform="translate({x+11:.1f} {y+11}) scale(.667)" d="{v["path"]}" fill="{TEXT}"/></g>',
              c.text(x + 19, y + 64, v["name"], size=11.5, fill=MUTE, anchor="middle"))
    c.save()


def skyline(s):
    c = Card("04-skyline", 250, f"Last 10 weeks as a 3D skyline. Best day {s['peak']} contributions, longest streak {s['longest']} days, {s['active']} active days this year.", w=HALF, bg=BG)
    days = s["days"]
    end = dt.date.fromisoformat(days[-1][0])
    start = end - dt.timedelta((end.weekday() + 1) % 7 + 63)
    recent = [(dt.date.fromisoformat(d), v) for d, v in days if dt.date.fromisoformat(d) >= start]
    a, b, ox, oy = 17, 8.5, 146, 88
    peak = max(max(v for _, v in recent), 1)
    c.css.append("@keyframes g{from{transform:scaleY(0)}to{transform:none}}.g{animation:g .7s cubic-bezier(.2,.9,.3,1.15) both}")
    for d, v in sorted(recent, key=lambda z: ((z[0] - start).days // 7 + (z[0] - start).days % 7)):
        w, k = divmod((d - start).days, 7)
        x, y = ox + (w - k) * a, oy + (w + k) * b
        h = 2 + 74 * v / peak if v else 2
        col = RAMP[0] if not v else RAMP[min(4, 1 + int(3.99 * v / peak))]
        q, e = a - 1.2, b - .6
        c.add(f'<g class="g" style="transform-origin:{x:.0f}px {y+e:.0f}px;animation-delay:{.3+w*.12+k*.04:.2f}s">',
              poly([(x - q, y - h), (x, y + e - h), (x, y + e), (x - q, y)], shade(col, .72)),
              poly([(x + q, y - h), (x, y + e - h), (x, y + e), (x + q, y)], shade(col, .5)),
              poly([(x, y - e - h), (x + q, y - h), (x, y + e - h), (x - q, y - h)], shade(col, 1.06)), "</g>")
    c.add(c.text(26, 40, "Last 10 weeks", "d7", 14))
    for i, (v, l) in enumerate([(s["longest"], "-day longest streak"), (s["active"], " active days")]):
        c.add(c.text(396, 38 + i * 19, f"{v}{l}", size=11.5, fill=MUTE, anchor="end"))
    c.save()


def requests(s):
    c = Card("05-requests", 194, f"{s['total']} contributions in the last year, drawn as requests leaving a server.")
    days = s["days"]
    first = dt.date.fromisoformat(days[0][0])
    off = (first.weekday() + 1) % 7
    X, Y, st, T = 104, 60, 13.7, 16
    peak = s["peak"]
    lit = [i for i, (_, v) in enumerate(days) if v]
    c.add(c.text(26, 38, f"{s['total']} contributions, served", "d7", 14))
    base, on, pk = [], [], []
    hub = (62, Y + 47)
    month = None
    for i, (d, v) in enumerate(days):
        w, k = divmod(i + off, 7)
        x, y = X + w * st, Y + k * st
        m = d[5:7]
        if k == 0 and m != month:
            if month and w < 51:
                c.add(c.text(x, Y + 7 * st + 17, dt.date.fromisoformat(d).strftime("%b"), size=11.5, fill=MUTE))
            month = m
        base.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="11" height="11" rx="2.5" fill="{RAMP[0]}"/>')
        if v:
            col = RAMP[min(4, 1 + int(3.99 * v / peak))]
            j = lit.index(i)
            t0 = (.8 + 5.5 * j / len(lit)) / T
            t1 = t0 + .9 / T
            tx, ty = x + 5.5, y + 5.5
            sm = "" if STATIC else f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" keyTimes="0;{t1:.4f};{t1+.01:.4f};.96;1" values="0;0;1;1;0"/>'
            on.append(f'<rect class="lit" x="{x:.1f}" y="{y:.1f}" width="11" height="11" rx="2.5" fill="{col}">{sm}</rect>')
            if not STATIC:
                path = f"M{hub[0]} {hub[1]}C{hub[0]+150} {hub[1]-70+(j%5)*35} {tx-150:.0f} {ty:.0f} {tx:.1f} {ty:.1f}"
                pk.append(f'<circle class="go" r="4" fill="{AMBER}" opacity="0"><animateMotion dur="{T}s" repeatCount="indefinite" calcMode="linear" keyTimes="0;{t0:.4f};{t1:.4f};1" keyPoints="0;0;1;1" path="{path}"/>'
                          f'<animate attributeName="opacity" dur="{T}s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;{t0:.4f};{t1:.4f}" values="0;1;0"/></circle>')
    c.css.append("@keyframes led{50%{opacity:.25}}.led{animation:led 1.1s infinite}")
    for i in range(3):
        y = Y + 2 + i * 31
        c.add(f'<rect x="36" y="{y}" width="50" height="26" rx="5" fill="#234635" stroke="#2C5742"/><circle class="led" style="animation-delay:{i*.3}s" cx="47" cy="{y+13}" r="3.5" fill="{GREEN}"/><path d="M58 {y+13}h19" stroke="{MUTE}" stroke-width="2.5"/>')
    c.add(*base, *on, *pk)
    c.add(c.text(824, 38, f"Busiest day: {max(days, key=lambda z: z[1])[1]} on " + (lambda z: f"{z.day} {z:%B}")(dt.date.fromisoformat(max(days, key=lambda z: z[1])[0])), size=11.5, fill=MUTE, anchor="end"))
    c.save()


def languages(s):
    ranked = sorted(s["languages"].items(), key=lambda z: -z[1])
    total = sum(v for _, v in ranked) or 1
    top = ranked[:4]
    rest = total - sum(v for _, v in top)
    parts = [(n, v / total) for n, v in top] + ([("Other", rest / total)] if rest else [])
    cols = [GREEN, AMBER, "#5CC8E8", "#F07F6A", "#8FA99C"]
    c = Card("06-languages", 250, "Languages: " + ", ".join(f"{n} {p:.0%}" for n, p in parts), w=HALF)
    cx, cy, rx, ry, q, h = 112, 128, 82, 44, .56, 18
    P = lambda t, f=1, dz=0: (cx + rx * f * math.cos(t), cy + ry * f * math.sin(t) + dz)
    def arc(t0, t1, f, dz=0):
        k = max(2, int(abs(t1 - t0) / .05))
        return [P(t0 + (t1 - t0) * i / k, f, dz) for i in range(k + 1)]
    segs, t = [], -math.pi / 2
    for (n, p), col in zip(parts, cols):
        segs.append((t, t + 2 * math.pi * p, col))
        t += 2 * math.pi * p
    inner, outer, tops = [], [], []
    for t0, t1, col in segs:
        for sh in (0, 2 * math.pi):          # wall visible only where it faces the viewer
            a0, a1 = max(t0, 0 + sh), min(t1, math.pi + sh)
            if a1 > a0:
                outer.append(poly(arc(a0, a1, 1) + arc(a0, a1, 1, h)[::-1], shade(col, .55)))
            a0, a1 = max(t0, -math.pi + sh), min(t1, 0 + sh)
            if a1 > a0:
                inner.append(poly(arc(a0, a1, q) + arc(a0, a1, q, h)[::-1], shade(col, .4)))
        tops.append(poly(arc(t0, t1, 1) + arc(t0, t1, q)[::-1], col, f' stroke="{PANEL}" stroke-width="1.5"'))
    c.css.append("@keyframes r{from{opacity:0;transform:translateY(-26px)}to{opacity:1;transform:none}}.r{animation:r .8s cubic-bezier(.2,.8,.3,1) both}")
    c.add('<g class="r">', *inner, *outer, *tops, "</g>")
    c.add(c.text(26, 40, "What I write", "d7", 14))
    for i, ((n, p), col) in enumerate(zip(parts, cols)):
        y = 88 + i * 25
        c.add(f'<rect x="222" y="{y-9}" width="10" height="10" rx="3" fill="{col}"/>', c.text(242, y, n, size=12.5),
              c.text(396, y, f"{p:.0%}" if p >= .01 else "<1%", "m6", 12.5, anchor="end"))
    c.save()


def projects():
    c = Card("07-learning-engine", 186, "Learning Engine: turns long YouTube tutorials into courses of short lessons. TypeScript, Express, MongoDB, Redis, BullMQ, React.", bg=BG)
    c.add(c.text(26, 42, "Learning Engine", "d7", 18), c.text(26, 65, "Turns long YouTube tutorials into courses of short lessons.", size=12.5, fill=MUTE))
    steps, bw, gap = ["Video", "Transcript", "Plan", "Write", "Course"], 118, 54
    y = 88
    c.css.append("@keyframes s{0%,16%,100%{stroke:#2C5742}4%,10%{stroke:#FFB547}}.s{animation:s 6s infinite}")
    for i, t in enumerate(steps):
        x = 27 + i * (bw + gap)
        if i:
            c.add(f'<path d="M{x-gap} {y+18}h{gap}" stroke="#2C5742" stroke-width="1.5"/>')
        c.add(f'<rect class="s" style="animation-delay:{.4+i*1.0}s" x="{x}" y="{y}" width="{bw}" height="36" rx="8" fill="#183026" stroke="#2C5742" stroke-width="1.5"/>',
              c.text(x + bw / 2, y + 22.5, t, "m6", 12, anchor="middle"))
        if i and not STATIC:
            t0 = (.4 + i - .45) / 6
            c.add(f'<circle class="go" cy="{y+18}" r="3.5" fill="{AMBER}" opacity="0"><animate attributeName="cx" dur="6s" repeatCount="indefinite" keyTimes="0;{t0:.3f};{t0+.07:.3f};1" values="{x-gap};{x-gap};{x};{x}"/>'
                  f'<animate attributeName="opacity" dur="6s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;{t0:.3f};{t0+.07:.3f}" values="0;1;0"/></circle>')
    c.add(c.text(26, 156, "TypeScript, Express, MongoDB, Redis, BullMQ, React", size=12, fill=GREEN))
    c.save()
    for f, title, l1, l2, foot in [
        ("08-backstack", "BackStack", "A community where backend devs", "learn, solve and get reviewed.", "In development"),
        ("09-cuet-grading", "CUET grading", "A grade tool built for", "CUET students.", "JavaScript")]:
        c = Card(f, 134, f"{title}: {l1} {l2} {foot}.", w=HALF)
        c.add(c.text(26, 40, title, "d7", 16), c.text(26, 65, l1, size=12.5, fill=MUTE), c.text(26, 84, l2, size=12.5, fill=MUTE),
              c.text(26, 112, foot, size=12, fill=AMBER if "dev" in foot else GREEN))
        c.save()


def org():
    c = Card("13-turvonex", 164, "Turvonex, the organization I founded: backend systems, API architecture and developer tools.", bg=BG)
    c.add(c.text(26, 66, "Turvonex", "d7", 18), c.text(26, 90, "The organization I founded, based in Dhaka.", size=12.5, fill=MUTE),
          c.text(26, 113, "Now building BackStack", size=12, fill=AMBER))
    hx, hy = 452, 82
    for i, t in enumerate(["Backend systems", "API architecture", "Developer tools"]):
        y = 38 + 44 * i
        path = f"M{hx+20} {hy}C{hx+90} {hy} {hx+80} {y} {hx+150} {y}"
        c.add(f'<path d="{path}" fill="none" stroke="#2C5742" stroke-width="1.5"/>')
        if not STATIC:
            c.add(f'<circle class="go" r="3.5" fill="{AMBER}"><animateMotion dur="3s" begin="{i*.6}s" repeatCount="indefinite" path="{path}"/></circle>')
        c.add(f'<rect x="{hx+150}" y="{y-16}" width="222" height="32" rx="8" fill="#183026" stroke="#2C5742" stroke-width="1.5"/>', c.text(hx + 261, y + 4.5, t, "m6", 12, anchor="middle"))
    c.add(f'<rect x="{hx-20}" y="{hy-20}" width="40" height="40" rx="10" fill="{GREEN}"/>', c.text(hx, hy + 7, "T", "d8", 19, BG, "middle"))
    c.save()


def links():
    for f, t in [("10-linkedin", "LinkedIn"), ("11-email", "Email me"), ("12-repos", "All repos")]:
        c = Card(f, 42, t, w=276, bg="#1F4734")
        c.add(c.text(138, 26, t, "d7", 13, anchor="middle"))
        c.save()


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = load()
    s = {**data, **summary(data["days"])}
    hero(s); about(); stack(); skyline(s); requests(s); languages(s); projects(); org(); links()
    for p in sorted(OUT.glob("*.svg")):
        print(p.name, f"{p.stat().st_size/1024:.0f} KB")
