"""Repaint the arcade SVGs (pac-man, breakout, 3D city) in the sunset palette.

Reads the generated files in dist/ and writes *-sunset.svg next to them.
"""
import colorsys
import re
import sys

DIST = sys.argv[1] if len(sys.argv) > 1 else "dist"

# GitHub dark contribution levels -> sunset levels (empty, 1, 2, 3, 4)
GRID = {
    "#161b22": "#1E1838",
    "#0e4429": "#4A2C6E",
    "#006d32": "#8C5FB8",
    "#26a641": "#E07BA6",
    "#39d353": "#FFD6A5",
    "#0d1117": "#120F22",
    "#8b949e": "#A79FC9",
}


def swap_hex(text):
    return re.sub(r"#[0-9a-fA-F]{6}\b", lambda m: GRID.get(m.group(0).lower(), m.group(0)), text)


def sunset_hue(r, g, b):
    """Move green tones to lavender/pink, keep their light and dark shading."""
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    deg = h * 360
    if 70 <= deg <= 170 and s > 0.2:
        # darker blocks lean lavender, brighter ones lean pink
        new = 275 + 55 * min(max((l - 0.15) / 0.45, 0), 1)
        r2, g2, b2 = colorsys.hls_to_rgb((new % 360) / 360, min(l * 1.25, 0.82), min(s * 0.7, 0.6))
        return round(r2 * 255), round(g2 * 255), round(b2 * 255)
    return r, g, b


def swap_rgb(text):
    def rep(m):
        r, g, b = (int(x) for x in m.group(1).split(","))
        return "rgb({}, {}, {})".format(*sunset_hue(r, g, b))
    text = re.sub(r"rgb\(\s*(\d+\s*,\s*\d+\s*,\s*\d+)\s*\)", rep, text)

    def rep_hex(m):
        v = m.group(0)
        r, g, b = int(v[1:3], 16), int(v[3:5], 16), int(v[5:7], 16)
        return "#{:02X}{:02X}{:02X}".format(*sunset_hue(r, g, b))
    return re.sub(r"#[0-9a-fA-F]{6}\b", rep_hex, text)


JOBS = [
    ("pacman-contribution-graph-dark.svg", "pacman-sunset.svg", swap_hex),
    ("breakout-contribution-graph-dark.svg", "breakout-sunset.svg", swap_hex),
    ("profile-night-green.svg", "city-sunset.svg",
     lambda t: swap_rgb(t).replace("#00000f", "#0D0A1C").replace("#00000F", "#0D0A1C")),
]

for src, dst, fn in JOBS:
    try:
        text = open(f"{DIST}/{src}", encoding="utf-8").read()
    except FileNotFoundError:
        print("missing", src)
        continue
    open(f"{DIST}/{dst}", "w", encoding="utf-8").write(fn(text))
    print("wrote", dst)
