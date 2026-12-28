"""Take the README's pictures of the viewer into docs/pictures/.
Usage: readme_shots.py [NAME...]   (default: all of them, from the live site; needs Google Chrome)
Each picture is one link into the viewer, so it can be taken again after the interface changes. No schematic
sheet is shown: those are CC BY-NC-ND and are not part of this repo."""
import io, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs', 'pictures')
URL = 'https://amigainfo.com/'
READY = '() => !!(window.__abv && window.__abv.ready)'
D3 = '() => { const s = window.__abv.d3(); return !!(s && s.open && s.painted) }'

def wait(g, js, secs=60):
    """Asked from here, as the live site's Content-Security-Policy refuses wait_for_function."""
    end = time.time() + secs
    while not g.evaluate(js):
        if time.time() > end: sys.exit(f'{g.url}: not ready after {secs} s')
        time.sleep(.2)

def move(g, zoom=0, tilt=0, turn=0):
    """In 3D: wheel in by `zoom` notches, then drag to tilt (up is lower) and turn."""
    r = g.locator('#c3').bounding_box(); x, y = r['x'] + r['width'] / 2, r['y'] + r['height'] / 2
    g.mouse.move(x, y)
    for _ in range(zoom): g.mouse.wheel(0, -100); g.wait_for_timeout(60)
    g.mouse.down(); g.mouse.move(x + turn, y + tilt, steps=6); g.mouse.up()
    g.mouse.move(5, 5)   # off the board, so no tooltip shows

def close(ref, mm, **kw):
    """Look at one part from `mm` away."""
    def go(g):
        g.evaluate("([r, d]) => { const a = window.__abv, b = a.model().parts.find(p => p.ref === r).bb; a.d3peek((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, d) }", [ref, mm])
        g.wait_for_timeout(1000); move(g, **kw)
    return go

# The 3D pictures of parts are framed off the middle of the board, and checked.
MIDDLE = """() => { const a = window.__abv, o = a.model().data.outline.flat(), xs = o.filter((_, i) => i % 2 == 0), ys = o.filter((_, i) => i % 2);
  const mid = v => (Math.min(...v) + Math.max(...v)) / 2, p = a.d3at(mid(xs), mid(ys), 0), r = document.getElementById('c3').getBoundingClientRect();
  return !!p && p[0] > -40 && p[1] > -40 && p[0] < r.width + 40 && p[1] < r.height + 40 }"""

def apart(g):
    g.evaluate("() => { const r = document.getElementById('t3apart'); r.value = r.max; r.dispatchEvent(new Event('input')) }")
    move(g, zoom=3, tilt=-55, turn=70)

BUS = '&signal=_AS&signal=R_W&signal=_CDAC&signal=_RESET&signal=A_21&signal=D_24'
SHOTS = {   # name: (link, what to do once it is open)
    'start': ('', None),
    'follow': ('#board=a4000&part=U152&signal=_KBRST', None),
    'traces': ('#board=a4000' + BUS, None),
    '3d': ('#board=a4000&part=U152&signal=_KBRST&view=3d', close('U152', 75, turn=-60)),
    '3d-traces': ('#board=a4000' + BUS + '&view=3d', close('U890', 120, turn=60)),
    'layers': ('#board=a4000' + BUS + '&view=3d', apart),
    'port': ('#board=a1200-r2b&part=CN9', None),
}

def shoot(item):
    name, (link, then) = item
    with sync_playwright() as p:
        g = p.chromium.launch(channel='chrome').new_page(viewport={'width': 1360, 'height': 800}, device_scale_factor=1.5, color_scheme='dark')
        g.route('**/plausible*/**', lambda r: r.abort())   # not a visit to count
        g.goto(URL + link); wait(g, READY)
        if 'view=3d' in link: wait(g, D3)
        no = g.get_by_role('button', name="Don't count me")
        if no.is_visible(): no.click()
        if then: then(g)
        g.wait_for_timeout(2500)
        if name.startswith('3d') and g.evaluate(MIDDLE): sys.exit(f'{name}: the middle of the board is in the picture; frame it closer')
        png = g.screenshot()
    f = os.path.join(OUT, name + '.webp')
    Image.open(io.BytesIO(png)).convert('RGB').save(f, quality=84, method=6)
    return f'{f}: {os.path.getsize(f) // 1024} kB'

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(shoot, [(n, SHOTS[n]) for n in sys.argv[1:] or SHOTS]): print(line)
