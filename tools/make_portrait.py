"""
Turn a photo into the ASCII "portrait" terminal card (assets/portrait.svg).

Usage:
    pip install pillow
    python tools/make_portrait.py path/to/photo.jpg          # ASCII portrait
    python tools/make_portrait.py --banner                   # big "RAFI" banner instead

Tips: a photo with a plain/dark background and good lighting gives the
cleanest result. Use --invert if your face comes out as a "negative".
"""
import argparse
from html import escape
from pathlib import Path

W, H = 400, 420                     # card size (matches about.svg height)
USER = "rafi"
OUT = Path(__file__).resolve().parent.parent / "assets" / "portrait.svg"

BANNER = r"""
██████╗  █████╗ ███████╗██╗
██╔══██╗██╔══██╗██╔════╝██║
██████╔╝███████║█████╗  ██║
██╔══██╗██╔══██║██╔══╝  ██║
██║  ██║██║  ██║██║     ██║
╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝
""".strip("\n").splitlines()

RAMP = " .:-=+*#%@"   # dark -> bright (bright chars = light pixels on dark bg)


def photo_to_lines(path, cols, invert):
    from PIL import Image, ImageOps
    img = Image.open(path).convert("L")
    img = ImageOps.autocontrast(img, cutoff=2)
    if invert:
        img = ImageOps.invert(img)
    # monospace chars are ~0.6 as wide as tall
    rows = int(img.height / img.width * cols * 0.6)
    img = img.resize((cols, rows))
    px = img.load()
    return ["".join(RAMP[px[x, y] * (len(RAMP) - 1) // 255] for x in range(cols))
            for y in range(rows)]


def frame(body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', Consolas, 'Courier New', monospace; }}
    .bar {{ fill: #8b949e; font-size: 11px; }}
    .prompt {{ fill: #3fb950; font-size: 11px; }}
    .cmd {{ fill: #e6edf3; font-size: 11px; font-weight: 700; }}
    .cursor {{ animation: blink 1s steps(1) infinite; }}
    @keyframes blink {{ 50% {{ opacity: 0 }} }}
  </style>
  <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="#0d1117" stroke="#30363d"/>
  <path d="M0.5 8.5a8 8 0 0 1 8-8h{W-17}a8 8 0 0 1 8 8V28H0.5z" fill="#161b22"/>
  <line x1="0" y1="28" x2="{W}" y2="28" stroke="#30363d"/>
  <circle cx="16" cy="14" r="5" fill="#ff5f56"/>
  <circle cx="32" cy="14" r="5" fill="#ffbd2e"/>
  <circle cx="48" cy="14" r="5" fill="#27c93f"/>
  <text x="{W//2}" y="18" text-anchor="middle" class="mono bar">{USER}@github: ~$ ./portrait.sh</text>
  <g class="art">
{body}
  </g>
  <line x1="12" y1="{H-34}" x2="{W-12}" y2="{H-34}" stroke="#30363d"/>
  <text x="16" y="{H-14}" class="mono"><tspan class="prompt">{USER}@github:~$ </tspan><tspan class="cmd">whoami Rafi</tspan><tspan class="cmd cursor"> █</tspan></text>
</svg>
'''


def lines_to_svg(lines, font, color, lh_factor=1.1, extra=0):
    lh = font * lh_factor
    block_h = lh * len(lines) + extra
    top = 28 + (H - 28 - 34 - block_h) / 2 + font
    out = []
    for i, line in enumerate(lines):
        out.append(f'    <text x="{W//2}" y="{top + i*lh:.1f}" text-anchor="middle" '
                   f'class="mono" font-size="{font}" fill="{color}" xml:space="preserve">{escape(line)}</text>')
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo", nargs="?")
    ap.add_argument("--banner", action="store_true")
    ap.add_argument("--cols", type=int, default=90)
    ap.add_argument("--invert", action="store_true")
    a = ap.parse_args()

    if a.banner or not a.photo:
        font, lh = 15, 1.0
        body = lines_to_svg(BANNER, font, "#3fb950", lh, extra=30)
        top = 28 + (H - 28 - 34 - (font * lh * len(BANNER) + 30)) / 2 + font
        tag_y = top + font * lh * (len(BANNER) - 1) + 30
        body += f'\n    <text x="{W//2}" y="{tag_y:.0f}" text-anchor="middle" class="mono" font-size="11" fill="#8b949e">backend · ai · building in public</text>'
    else:
        lines = photo_to_lines(a.photo, a.cols, a.invert)
        # fit height: shrink font if the art is too tall
        font = min(6.5, (H - 28 - 34 - 16) / (len(lines) * 1.1))
        body = lines_to_svg(lines, round(font, 2), "#c9d1d9")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(frame(body), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
