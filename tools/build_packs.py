"""Pack the seven interface skins, the 57 unit pictures and the 84 district pictures into three files the pages load. Reads
docs/mockups/ui/<faction>/*.webp, ui/units/*.png and ui/districts/*.png; writes lib/skins.css, lib/unit_pics.js and lib/district_pics.js.
Usage: python3 tools/build_packs.py [--check]"""
import base64, io, json, pathlib, sys
from PIL import Image
D = pathlib.Path('docs/mockups')
uri = lambda b: 'data:image/webp;base64,' + base64.b64encode(b).decode()


def webp(p, crop=False):
    b = io.BytesIO(); m = Image.open(p).convert('RGBA'); m = m.crop(m.getbbox()) if crop else m; m.save(b, 'WEBP', quality=86, method=4); return b.getvalue()


ids = [f['id'] for f in json.load(open('data/factions.json'))['factions']]
units = [u['id'] for u in json.load(open('data/units.json'))['units']] + [json.load(open('data/space.json'))['crew']['id']]
skins = {i: sorted((D / 'ui' / i).glob('*.webp')) for i in ids}
assert all(len(v) == 11 for v in skins.values()), {k: len(v) for k, v in skins.items()}
css, js, dj = D / 'lib/skins.css', D / 'lib/unit_pics.js', D / 'lib/district_pics.js'
districts = [f"{i}-{d['id']}" for i in ids for d in json.load(open('data/districts.json'))['districts']]
if '--check' in sys.argv:
    src = [p for v in skins.values() for p in v]
    want = [uri(p.read_bytes()) for p in src]; text = css.read_text()
    bad = [str(p) for p, w in zip(src, want) if w not in text] + [u for u in units if f'"{u}":' not in js.read_text()] + [d for d in districts if f'"{d}":' not in dj.read_text()]
    if bad: sys.exit('stale, run python3 tools/build_packs.py: ' + ', '.join(bad))
    sys.exit(0)
css.write_text('/* Written by tools/build_packs.py from ui/<faction>/*.webp. Never edited by hand. */\n' + '\n'.join(
    f'[data-skin={i}]{{' + ';'.join(f'--k-{p.stem}:url({uri(p.read_bytes())})' for p in v) + '}' for i, v in skins.items()) + '\n')
js.write_text('// Written by tools/build_packs.py from ui/units/*.png. Never edited by hand.\nwindow.UNIT_PICS = ' + json.dumps({u: uri(webp(D / f'ui/units/{u}.png')) for u in units}) + ';\n')
dj.write_text('// Written by tools/build_packs.py from ui/districts/*.png. Never edited by hand.\nwindow.DISTRICT_PICS = ' + json.dumps({d: uri(webp(D / f'ui/districts/{d}.png', True)) for d in districts}) + ';\n')
print(css.stat().st_size // 1024, 'KB skins,', js.stat().st_size // 1024, 'KB unit pictures,', dj.stat().st_size // 1024, 'KB district pictures')
