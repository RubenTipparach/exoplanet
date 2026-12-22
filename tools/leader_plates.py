"""Turn the leaders' renders into what the pages load: two WebP plates and a head-and-shoulders picture each.

Run after tools/blender/build_leaders.py: python3 tools/leader_plates.py <folder of renders> [faction ...]
"""
import pathlib, sys
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs/mockups/people"


def main():
    src = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*-person.png")):
        id = f.stem.split("-")[0]
        if sys.argv[2:] and id not in sys.argv[2:]: continue
        person, place = Image.open(f).convert("RGBA"), Image.open(src / f"{id}-place.png").convert("RGB")
        person.save(OUT / f"{id}-person.webp", quality=88, alpha_quality=95, method=6); place.save(OUT / f"{id}-place.webp", quality=82, method=6)
        whole = place.convert("RGBA"); whole.alpha_composite(person); w, h = whole.size; s = round(h * .56); x, y = (w - s) // 2, round(h * .06)
        whole.crop((x, y, x + s, y + s)).resize((256, 256), Image.LANCZOS).convert("RGB").save(OUT / f"{id}.webp", quality=86, method=6); print(id)


main()
