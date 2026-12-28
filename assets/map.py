"""Draws the map in the README: land as contribution-graph squares, the places I worked in green.

    pip install shapely && python assets/map.py

Coastlines: Natural Earth (public domain).
"""
import json, math, pathlib, urllib.request
from shapely import STRtree, box
from shapely.geometry import shape

OUT = pathlib.Path(__file__).parent
SRC = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson'
FONT = '-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif'
# land, text, quiet text, line, then the four greens of the contribution graph
THEMES = {
    'dark': ('#2a313c', '#f0f6fc', '#9198a1', '#3d444d', ('#033a16', '#196c2e', '#2ea043', '#56d364')),
    'light': ('#dde3e9', '#1f2328', '#59636e', '#c4ccd5', ('#aceebb', '#4ac26b', '#2da44e', '#116329')),
}
HOME = (30.83, 28.95)
# name, short name, dates, (lat, lon), travelled there?, order
PLACES = [
    ('James Madison University', 'James Madison', 'Harrisonburg, summer 2025', (38.45, -78.87), True, 2),
    ('Virginia Tech', 'Virginia Tech', 'From home, spring 2025', (37.23, -80.41), False, 1),
    ('University of Louisville', 'Louisville', 'Kentucky, summer 2024', (38.25, -85.76), True, 0),
]
WEST, EAST, NORTH = -104, 50, 64


def draw(land, tree, theme, W, cell, south, small):
    land_c, ink, quiet, line, green = THEMES[theme]
    kx = W / (EAST - WEST)
    ky = kx * 1.24
    H = round((NORTH - south) * ky / cell) * cell
    snap = lambda p: (int((p[1] - WEST) * kx // cell), int((NORTH - p[0]) * ky // cell))
    mid = lambda c: ((c[0] + 0.5) * cell - cell * 0.1, (c[1] + 0.5) * cell - cell * 0.1)
    size, gap = (12, 21) if small else (14, 46)
    home = snap(HOME)
    pins = [snap(p[3]) for p in PLACES]
    if pins[0] == pins[1] or pins[0][0] == pins[1][0]:
        pins[0] = (pins[1][0] + 1, pins[1][1] - 1)
    hx, hy = mid(home)
    # Labels stand in the Atlantic, one under the other
    lx = (-65 - WEST) * kx
    ly = [mid(pins[0])[1] + i * gap + (4 if small else 0) for i in range(3)]
    ly[0] = mid(pins[0])[1]
    # Squares step aside for the words over Egypt
    hole = (hx - (26 if small else 62), hy + cell * 1.6, hx + (62 if small else 92), hy + (28 if small else 58))

    glow = {}
    for c in [home, *pins]:
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                lvl = 3 - abs(dx) - abs(dy)
                if lvl >= 0:
                    k = (c[0] + dx, c[1] + dy)
                    glow[k] = max(glow.get(k, 0), lvl)
    squares, lit = [], []
    side = round(cell * 0.8, 1)
    for x in range(math.ceil(W / cell)):
        for y in range(round(H / cell)):
            px, py = x * cell, y * cell
            b = box(WEST + px / kx, NORTH - (py + cell) / ky, WEST + (px + cell) / kx, NORTH - py / ky)
            on = sum(land[i].intersection(b).area for i in tree.query(b)) / b.area
            pin = (x, y) in pins or (x, y) == home
            if on < 0.45 and not pin:
                continue
            if hole[0] < px + side and px < hole[2] and hole[1] < py + side and py < hole[3]:
                continue
            if (x, y) in glow:
                lit.append(f'<rect class="g{glow[(x, y)]}" x="{px:g}" y="{py:g}" width="{side}" height="{side}" rx="{cell * 0.17:.1f}"/>')
            else:
                squares.append(f'M{px:g} {py:g}h{side}v{side}h-{side}z')

    routes, labels = [], []
    for i, (name, short, when, _, went, order) in enumerate(PLACES):
        x, y = mid(pins[i])
        peak = H * (0.21 - 0.085 * order)
        top = (y + hy) / 2 - ((y + hy) / 2 - peak) / 0.75
        d = f'M{hx:.1f} {hy:.1f}C{hx - (hx - x) * 0.25:.1f} {top:.1f} {x + (hx - x) * 0.25:.1f} {top:.1f} {x:.1f} {y:.1f}'
        t = 0.5 + order * 1.1
        # A mask draws the line in, so a dashed one can be drawn too
        routes.append(
            f'<mask id="m{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><path class="draw" style="animation-delay:{t}s" pathLength="1" d="{d}"/></mask>'
            f'<path class="route" mask="url(#m{i})" d="{d}"{"" if went else " stroke-dasharray=" + chr(34) + "2 5" + chr(34)}/>'
            f'<rect class="fly" x="{-cell * 0.4:.1f}" y="{-cell * 0.4:.1f}" width="{side}" height="{side}" rx="{cell * 0.17:.1f}">'
            f'<animateMotion path="{d}" dur="12s" begin="{4 + order * 4}s" repeatCount="indefinite" calcMode="linear" keyPoints="0;1;1" keyTimes="0;0.3;1"/>'
            f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;0.02;0.28;0.3;1" dur="12s" begin="{4 + order * 4}s" repeatCount="indefinite"/></rect>')
        Y = ly[i]
        elbow = f'M{x:.1f} {y + cell * 0.7:.1f}V{Y:.1f}H{lx - 7:.1f}' if i else f'M{x + cell * 0.8:.1f} {y:.1f}H{lx - 7:.1f}'
        text = f'<text class="b" x="{lx:.1f}" y="{Y + size * 0.35:.1f}">{short if small else name}</text>'
        if not small:
            text += f'<text class="q" x="{lx:.1f}" y="{Y + size * 0.35 + 18:.1f}">{when}</text>'
        labels.append(f'<g class="in" style="animation-delay:{t + 0.8}s"><path class="lead" d="{elbow}"/>{text}</g>')
    hsize = hy + cell * 1.6 + size
    who = f'<text class="b" x="{hole[0] + 6:.1f}" y="{hsize:.1f}">Alamein{"" if small else ", Egypt"}</text>'
    if not small:
        who += f'<text class="q" x="{hole[0] + 6:.1f}" y="{hsize + 18:.1f}">My B.Sc. and M.Sc.</text>'
    alt = 'Map of where I have worked: from Alamein, Egypt to the University of Louisville in 2024, Virginia Tech (remote) and James Madison University in 2025.'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{alt}">
<style>
text{{font-family:{FONT};font-size:{size}px}}
.b{{fill:{ink};font-weight:600}}.q{{fill:{quiet};font-size:13px}}
.g0{{fill:{green[0]}}}.g1{{fill:{green[1]}}}.g2{{fill:{green[2]}}}.g3{{fill:{green[3]}}}
.lead{{fill:none;stroke:{quiet};stroke-opacity:.55}}
.route{{fill:none;stroke:{green[2]};stroke-width:{1.4 if small else 1.8};stroke-linecap:round}}
.draw{{fill:none;stroke:#fff;stroke-width:6;stroke-dasharray:1;animation:draw 1.1s cubic-bezier(.4,0,.2,1) both}}
.in{{animation:in .5s ease-out both}}
.fly{{fill:{green[3]};opacity:0}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
@keyframes in{{from{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.draw,.in{{animation:none}}.fly{{display:none}}}}
</style>
<path fill="{land_c}" d="{''.join(squares)}"/>
{''.join(lit)}
{''.join(routes)}
{''.join(labels)}
{who}
</svg>
'''
    (OUT / f'map-{theme}{"-small" if small else ""}.svg').write_text(svg)


if __name__ == '__main__':
    cached = pathlib.Path('/tmp/ne_50m_land.geojson')
    if not cached.exists():
        urllib.request.urlretrieve(SRC, cached)
    land = [shape(f['geometry']).buffer(0) for f in json.loads(cached.read_text())['features']]
    tree = STRtree(land)
    for theme in THEMES:
        draw(land, tree, theme, 846, 9, 9, False)
        draw(land, tree, theme, 360, 5, 9, True)
