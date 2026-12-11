#!/usr/bin/env python3
"""Draws the account-card mockup (today vs proposed) as SVG and PNG.

Mockup only: made-up numbers in the shape of the founder's 2026-12-11 screenshots. Not app code.
Needs `cairosvg` (pip) and the Inter font. Run:  python3 render_mockup.py  (writes next to this file).
"""
import os
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
W = 360          # popover width in points
PAD = 12         # popover side padding
CARD_W = W - 2 * PAD
FONT = "Inter, Helvetica, Arial, sans-serif"
GLYPH_FONT = "DejaVu Sans, sans-serif"

# Colours, close to the 2.7 popover.
INK = "#1d1d1f"
INK2 = "#6e6e73"
INK3 = "#9a9aa0"
CARD = "#ffffff"
CARD_BORDER = "#e3e3e6"
TILE = "#f3f3f5"
TRACK = "#e2e2e6"
RED = "#b5452f"
GREEN = "#3f7d3a"
BLUE = "#4f6bd8"
TEAL = "#1f8a8a"
AMBER = "#b7791f"
ULTRA = "#c8714a"
PRO = "#a8892a"
STRIPES = {"P6": "#a0397a", "P7": "#4a5fc1", "P8": "#a8892a"}
LIMIT_COLOR = {"Session": GREEN, "Weekly": BLUE, "Fable": "#8b5cf6", "Duet": TEAL}
BAR_COLOR = {"Session": GREEN, "Weekly": BLUE, "Fable": GREEN, "Duet": TEAL}


class Svg:
    def __init__(self):
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, fill, r=0, stroke=None, sw=1, opacity=1):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" fill-opacity="{opacity}"{st}/>')

    def text(self, x, y, s, size=11, weight=400, fill=INK, anchor="start", italic=False, glyph=False):
        style = ' font-style="italic"' if italic else ""
        family = GLYPH_FONT if glyph else FONT
        self.add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{fill}" text-anchor="{anchor}"{style}>{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke, sw=1, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def circle(self, cx, cy, r, fill, stroke=None):
        st = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{st}/>')

    def bar(self, x, y, w, h, pct, color):
        self.rect(x, y, w, h, TRACK, r=h / 2)
        if pct > 0:
            self.rect(x, y, max(h, w * min(pct, 100) / 100), h, color, r=h / 2)


def chip(svg, x, y, label, color, filled=True):
    w = 7 + len(label) * 5.6 + 7
    svg.rect(x - w, y - 11, w, 15, color if filled else "none", r=7.5, stroke=None if filled else color)
    svg.text(x - w / 2, y, label, size=9, weight=700, fill="#fff" if filled else color, anchor="middle")


def icon_box(svg, x, y, color, glyph):
    svg.rect(x, y, 20, 20, color, r=5, opacity=0.16)
    svg.text(x + 10, y + 14, glyph, size=10, weight=700, fill=color, anchor="middle", glyph=True)


def header(svg, x, y, acct):
    svg.rect(x, y + 3, 14, 9, "none", r=2, stroke=STRIPES[acct["p"]], sw=1.4)
    svg.text(x + 20, y + 12, acct["p"], size=10, weight=600, fill=INK2)
    svg.text(x + 38, y + 12, acct["email"], size=11.5, weight=600)
    chip(svg, x + CARD_W - 26, y + 13, acct["plan"], ULTRA if acct["plan"] == "Ultra" else PRO)
    return y + 22


# ---------------------------------------------------------------- today (2.7)
def today_card(svg, x, y, acct):
    inner_x = x + 18
    inner_w = CARD_W - 26
    h = 22 + 8 + len(acct["limits"]) * 50 + 22 + 22 + 10
    svg.rect(x, y, CARD_W, h, CARD, r=10, stroke=CARD_BORDER)
    svg.rect(x + 7, y + 8, 4, h - 16, STRIPES[acct["p"]], r=2)
    cy = header(svg, inner_x, y + 8, acct) + 6
    for lim in acct["limits"]:
        svg.rect(inner_x, cy, inner_w, 44, TILE, r=9)
        icon_box(svg, inner_x + 8, cy + 8, LIMIT_COLOR[lim["name"]], lim["glyph"])
        svg.text(inner_x + 36, cy + 18, lim["name"], size=10.5, weight=600)
        svg.text(inner_x + 36 + len(lim["name"]) * 6.4 + 6, cy + 18, f'{100 - lim["used"]}% left', size=10.5, weight=500)
        svg.text(inner_x + inner_w - 8, cy + 18, lim["reset_long"], size=9.5, fill=INK2, anchor="end")
        color = RED if lim["used"] >= 90 else BAR_COLOR[lim["name"]]
        svg.bar(inner_x + 36, cy + 27, inner_w - 36 - 46, 7, lim["used"], color)
        svg.text(inner_x + inner_w - 8, cy + 34, f'{lim["used"]}%', size=10.5, weight=500,
                 fill=RED if lim["used"] >= 90 else INK, anchor="end")
        cy += 50
    svg.text(inner_x + 2, cy + 12, "ϟ", size=10, fill=INK3, glyph=True)
    svg.text(inner_x + 16, cy + 12, "Extra usage", size=10.5, fill=INK2)
    svg.text(inner_x + inner_w, cy + 12, "Off", size=10.5, fill=INK2, anchor="end")
    cy += 22
    svg.text(inner_x + 2, cy + 12, "◷", size=10, fill=INK3, glyph=True)
    svg.text(inner_x + 16, cy + 12, acct["updated"], size=10, fill=INK2)
    svg.text(inner_x + 136, cy + 12, "↺ Limit resets", size=10, weight=600, fill=ULTRA, glyph=True)
    return y + h


# ---------------------------------------------------------------- proposed
def meter_row(svg, x, y, w, name, glyph, color, used_pct, left_text, reset, sub=False, bar_color=None):
    """One line per limit: icon, name, left, thin bar, reset."""
    rh = 18 if sub else 22
    if sub:
        svg.line(x + 9, y - 4, x + 9, y + 7, CARD_BORDER, 1.2)
        svg.line(x + 9, y + 7, x + 17, y + 7, CARD_BORDER, 1.2)
        name_x = x + 22
        svg.text(name_x, y + 11, name, size=9.5, weight=500, fill=INK2)
    else:
        icon_box(svg, x, y, color, glyph)
        name_x = x + 27
        svg.text(name_x, y + 14, name, size=10.5, weight=600)
    ty = y + (11 if sub else 14)
    svg.text(x + 146, ty, left_text, size=9.5 if sub else 10.5, weight=600 if not sub else 500,
             fill=RED if used_pct >= 90 else (INK2 if sub else INK), anchor="end")
    bar_x, bar_w = x + 154, w - 154 - 58
    svg.bar(bar_x, ty - 6, bar_w, 5 if sub else 6, used_pct, RED if used_pct >= 90 else (bar_color or color))
    svg.text(x + w, ty, reset, size=9.5, fill=INK2, anchor="end")
    return y + rh + 2


def offer_pill(svg, x, y, label, color, muted=False):
    w = 14 + len(label) * 5.55
    fill = "#f4f4f6" if muted else color
    svg.rect(x, y, w, 18, fill, r=9, opacity=1 if muted else 0.13,
             stroke="#d6d6da" if muted else None)
    svg.text(x + w / 2, y + 12.5, label, size=9.5, weight=600, fill=INK3 if muted else color, anchor="middle",
             glyph="↺" in label)
    return x + w + 6


def proposed_card(svg, x, y, acct):
    inner_x = x + 18
    inner_w = CARD_W - 26
    rows = acct["limits"] + acct.get("duet", [])
    n_main = len([r for r in rows if not r.get("sub")])
    n_sub = len([r for r in rows if r.get("sub")])
    offers = acct.get("offers", [])
    h = 8 + 22 + 6 + 8 + n_main * 24 + n_sub * 20 + 2 + (26 if offers else 0) + 22 + 8
    svg.rect(x, y, CARD_W, h, CARD, r=10, stroke=CARD_BORDER)
    svg.rect(x + 7, y + 8, 4, h - 16, STRIPES[acct["p"]], r=2)
    cy = header(svg, inner_x, y + 8, acct) + 6
    # one tile holds every meter, so a new kind adds one 24 pt line, not a 50 pt tile
    tile_h = 8 + n_main * 24 + n_sub * 20 - 2
    svg.rect(inner_x, cy, inner_w, tile_h, TILE, r=9)
    ry = cy + 5
    for r in rows:
        ry = meter_row(svg, inner_x + 6, ry, inner_w - 14, r["name"], r.get("glyph", ""),
                       LIMIT_COLOR.get(r.get("kind", r["name"]), TEAL), r["used"], r["left"], r["reset"],
                       sub=r.get("sub", False), bar_color=BAR_COLOR.get(r.get("kind", r["name"])))
    cy += tile_h + 6
    if offers:
        ox = inner_x
        for o in offers:
            ox = offer_pill(svg, ox, cy + 2, o["label"], o["color"], o.get("muted", False))
        cy += 26
    svg.text(inner_x + 2, cy + 12, "◷", size=10, fill=INK3, glyph=True)
    svg.text(inner_x + 16, cy + 12, acct["updated"], size=10, fill=INK2)
    svg.text(inner_x + 118, cy + 12, "⚡ Extra off", size=10, fill=INK3, glyph=True)
    svg.text(inner_x + inner_w, cy + 12, "↺ Limit resets", size=10, weight=600, fill=ULTRA, anchor="end", glyph=True)
    return y + h


def popover_frame(svg, x, y, h, title):
    svg.text(x + W / 2, y - 14, title, size=15, weight=700, anchor="middle")
    svg.rect(x + 100, y + 12, 160, 28, "#e9e9ec", r=14)
    svg.rect(x + 102, y + 14, 78, 24, ULTRA, r=12)
    svg.text(x + 141, y + 30, "Usage", size=10.5, weight=600, fill="#fff", anchor="middle")
    svg.text(x + 221, y + 30, "Costs", size=10.5, weight=500, fill=INK2, anchor="middle")
    return y + 52


def callout(svg, x, y, w, title, lines, pointer_to=None):
    h = 30 + len(lines) * 16
    svg.rect(x + 2, y + 3, w, h, "#000", r=10, opacity=0.08)
    svg.rect(x, y, w, h, "#ffffff", r=10, stroke="#cfcfd4")
    svg.text(x + 12, y + 19, title, size=11, weight=700)
    for i, ln in enumerate(lines):
        bold = ln.startswith("**")
        svg.text(x + 12, y + 37 + i * 16, ln.strip("*"), size=10, weight=600 if bold else 400,
                 fill=INK if bold else INK2)
    if pointer_to:
        px, py = pointer_to
        svg.line(x, y + 14, px, py, "#b9b9c0", 1, dash="3,3")
        svg.circle(px, py, 3, "#b9b9c0")
    return y + h


ACCOUNTS_TODAY = [
    {"p": "P6", "email": "ahmed@pixelventures.ai", "plan": "Ultra", "updated": "Updated 10 min ago",
     "limits": [
         {"name": "Weekly", "glyph": "▦", "used": 99, "reset_long": "Resets in 15 hr 47 min"},
         {"name": "Fable", "glyph": "✦", "used": 24, "reset_long": "Resets in 15 hr 47 min"}]},
    {"p": "P7", "email": "claude@pixelventures.ai", "plan": "Ultra", "updated": "Updated 5 min ago",
     "limits": [
         {"name": "Weekly", "glyph": "▦", "used": 100, "reset_long": "Resets in 21 hr 47 min"},
         {"name": "Fable", "glyph": "✦", "used": 6, "reset_long": "Resets in 21 hr 47 min"}]},
    {"p": "P8", "email": "claude1@pixelventures.ai", "plan": "Pro", "updated": "Updated 2 min ago",
     "limits": [
         {"name": "Session", "glyph": "●", "used": 0, "reset_long": "Resets in 1 hr 27 min"},
         {"name": "Weekly", "glyph": "▦", "used": 96, "reset_long": "Resets Tue 3:00 PM"}]},
]

ACCOUNTS_PROPOSED = [
    {"p": "P6", "email": "ahmed@pixelventures.ai", "plan": "Ultra", "updated": "10 min ago",
     "limits": [
         {"name": "Weekly", "glyph": "▦", "used": 99, "left": "1% left", "reset": "15h 47m"},
         {"name": "Fable", "glyph": "✦", "used": 24, "left": "76% left", "reset": "15h 47m"}],
     "duet": [
         {"name": "Duet credit", "kind": "Duet", "glyph": "$", "used": 2, "left": "$490 left", "reset": "15h 47m"},
         {"name": "24-hour", "kind": "Duet", "used": 90, "left": "$7.51 left", "reset": "2h 10m", "sub": True}],
     "offers": [{"label": "↺ Fable reset ×1", "color": "#7c3aed"}]},
    {"p": "P7", "email": "claude@pixelventures.ai", "plan": "Ultra", "updated": "5 min ago",
     "limits": [
         {"name": "Weekly", "glyph": "▦", "used": 100, "left": "0% left", "reset": "21h 47m"},
         {"name": "Fable", "glyph": "✦", "used": 6, "left": "94% left", "reset": "21h 47m"}],
     "duet": [
         {"name": "Duet credit", "kind": "Duet", "glyph": "$", "used": 24, "left": "$380 left", "reset": "21h 47m"}],
     "offers": [{"label": "↺ Full reset ×1", "color": ULTRA},
                {"label": "↺ Fable reset ×2", "color": "#7c3aed"},
                {"label": "$25 credits", "color": AMBER}]},
    {"p": "P8", "email": "claude1@pixelventures.ai", "plan": "Pro", "updated": "2 min ago",
     "limits": [
         {"name": "Session", "glyph": "●", "used": 0, "left": "100% left", "reset": "1h 27m"},
         {"name": "Weekly", "glyph": "▦", "used": 96, "left": "4% left", "reset": "Tue 3 PM"}]},
]


def main():
    svg = Svg()
    col_gap = 56
    x_today = 40
    x_prop = x_today + W + col_gap
    x_call = x_prop + W + 40
    top = 110
    total_w = x_call + 330 + 40

    svg.text(40, 42, "PixelSwitch account cards: credits and resets (mockup for approval)", size=20, weight=700)
    svg.text(40, 66, "Left: 2.7 today. Middle: proposed. Right: what hovering shows. Numbers are made up, in the "
             "shape of your Dec 11 screenshots.", size=12, fill=INK2)

    # today
    y = popover_frame(svg, x_today, top, 0, "Today (2.7)")
    y_start = y
    for a in ACCOUNTS_TODAY:
        y = today_card(svg, x_today + PAD, y, a) + 10
    today_h = y - top + 4
    # proposed
    y = popover_frame(svg, x_prop, top, 0, "Proposed")
    anchors = {}
    for a in ACCOUNTS_PROPOSED:
        y0 = y
        y = proposed_card(svg, x_prop + PAD, y, a) + 10
        anchors[a["p"]] = y0
    prop_h = y - top + 4
    frame_h = max(today_h, prop_h)

    # redraw frames behind content: put frame rects first
    frames = Svg()
    frames.rect(x_today, top, W, frame_h, "#f7f7f8", r=14, stroke="#d0d0d4")
    frames.rect(x_prop, top, W, frame_h, "#f7f7f8", r=14, stroke="#d0d0d4")
    svg.parts = frames.parts + svg.parts

    # height notes
    svg.text(x_today + W / 2, top + frame_h + 22, f"Cards here: {today_h - 56:.0f} pt for 3 accounts, no credits shown",
             size=11, fill=INK2, anchor="middle")
    svg.text(x_prop + W / 2, top + frame_h + 22, f"Proposed: {prop_h - 56:.0f} pt with Duet credit, resets and credits",
             size=11, fill=INK2, anchor="middle")

    # callouts
    p6 = anchors["P6"]
    cy = callout(svg, x_call, p6 - 6, 330, "Hover the Duet credit line", [
        "**Claude Duet credit (promotional)**",
        "$9.87 of $500 used this week, $490.13 left",
        "Resets with Weekly, Dec 18 at 8:00 AM",
        "**24-hour limit**",
        "$67.49 of $75 used, $7.51 left",
        "Resets at 10:24 PM (in 2 hr 10 min)",
        "Doesn't count toward your plan's limits",
    ], pointer_to=(x_prop + PAD + CARD_W - 10, p6 + 92))
    cy = callout(svg, x_call, cy + 14, 330, "Hover a reset chip", [
        "**Fable reset: 1 left**",
        "Gives back what Fable used this week",
        "Expires Mar 8, 2027",
        "Use it on claude.ai: click to open Limit resets",
        "(PixelSwitch never uses a reset itself)",
        "**Held but not usable now: grey chip**",
        "e.g. no Fable usage to give back; reason on hover",
    ], pointer_to=(x_prop + PAD + 120, p6 + 147))
    p7 = anchors["P7"]
    cy = callout(svg, x_call, max(cy + 14, p7 + 40), 330, "Rules that keep it small", [
        "**Only what's available is drawn**",
        "No Duet credit, no resets, $0 credits: no line, no chip",
        "Every meter is one 24 pt line inside one tile",
        "A nested limit (24-hour) is a thinner sub-line",
        "One-shot offers are chips on one row; +N past 3",
        "Extra usage moves into the footer",
        "P8 has nothing extra, so it is shorter than today",
    ])

    total_h = max(top + frame_h + 50, cy + 30)
    body = "".join(svg.parts)
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
           f'viewBox="0 0 {total_w} {total_h}"><rect width="100%" height="100%" fill="#ffffff"/>{body}</svg>')
    svg_path = os.path.join(HERE, "cards-proposed.svg")
    png_path = os.path.join(HERE, "cards-proposed.png")
    with open(svg_path, "w") as f:
        f.write(doc)
    import cairosvg
    cairosvg.svg2png(bytestring=doc.encode(), write_to=png_path, scale=2)
    print(png_path)


if __name__ == "__main__":
    main()
