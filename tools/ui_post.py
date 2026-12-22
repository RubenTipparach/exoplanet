"""Make the rendered console kit stretch without a seam, and draw its contact sheet.

Between a 9-slice piece's corners every row of the top and bottom edges, and every column of the sides, is replaced by
its own average, so a stretched piece shows no line at a cut. Run after tools/blender/build_ui_kit.py.
"""
import json, pathlib
import numpy as np
from PIL import Image

UI = pathlib.Path(__file__).resolve().parent.parent / "docs/mockups/ui"
kit = json.loads((UI / "kit.json").read_text())["pieces"]


def flatten(a, m):
    t, r, b, l = [v * 2 for v in m]
    h, w = a.shape[:2]
    a = a.astype(np.float32); a[..., :3] *= a[..., 3:] / 255
    mid = a[:, l:w - r].mean(axis=1, keepdims=True)
    a[:, l:w - r] = mid
    # The corners settle into the average just before each cut, so grain never stops dead at it.
    def ramp(n): return np.linspace(1, 0, n) ** 1.5
    k = min(30, l // 6); f = ramp(k)[None, :, None]
    a[:, l - k:l] = a[:, l - k:l] * f + mid * (1 - f); a[:, w - r:w - r + k] = a[:, w - r:w - r + k] * f[:, ::-1] + mid * (1 - f[:, ::-1])
    side = a[t:h - b].mean(axis=0, keepdims=True)
    a[t:h - b] = side
    k = min(30, t // 6); f = ramp(k)[:, None, None]
    a[t - k:t] = a[t - k:t] * f + side * (1 - f); a[h - b:h - b + k] = a[h - b:h - b + k] * f[::-1] + side * (1 - f[::-1])
    al = np.maximum(a[..., 3:], 1e-3); a[..., :3] = a[..., :3] / al * 255
    return Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8), "RGBA")


def stretch(im, m, w, h):
    """9-slice `im` (2x art) to w by h real pixels, as the browser's border-image does."""
    t, r, b, l = [v * 2 for v in m]; W, H = im.size; out = Image.new("RGBA", (w, h))
    xs, xd = [0, l, W - r, W], [0, l, w - r, w]; ys, yd = [0, t, H - b, H], [0, t, h - b, h]
    for i in range(3):
        for j in range(3):
            out.paste(im.crop((xs[i], ys[j], xs[i+1], ys[j+1])).resize((max(1, xd[i+1]-xd[i]), max(1, yd[j+1]-yd[j]))), (xd[i], yd[j]))
    return out


if __name__ == "__main__":
    import sys
    skins = [x for x in sys.argv[1:]] or ["", *json.loads((UI / "kit.json").read_text())["skins"]]; sheet = Image.new("RGBA", (2000, 380 * len(skins) + 20), (58, 66, 70, 255))
    for i, skin in enumerate(skins):
        x, y = 20, 20 + i * 380
        for name, p in kit.items():
            f = UI / skin / f"{name}.png"
            if not f.exists() and not f.with_suffix(".webp").exists(): continue                      # the ship's kit has no console deck
            if f.exists():
                im = Image.open(f).convert("RGBA"); im = flatten(np.array(im), p["slice"]) if p["slice"] else im
                if skin: im.save(f.with_suffix(".webp"), quality=90, alpha_quality=95, method=6); f.unlink()
                else: im.save(f, optimize=True)
            g = f.with_suffix(".webp") if skin else f; im = Image.open(g).convert("RGBA")
            if name == "panel": im = stretch(im, p["slice"], 900, 700)
            elif name == "plate": im = stretch(im, p["slice"], 760, 168)
            if name in ("key-hover", "key-down", "endturn-down", "tray"): continue
            im = im.resize((round(im.width * (.5 if p["slice"] else 260 / im.width)), round(im.height * (.5 if p["slice"] else 260 / im.width))), Image.LANCZOS); sheet.alpha_composite(im, (x, y)); x += im.width + 14
    sheet.convert("RGB").save(UI.parent.parent / "screenshots/ui-kit-sheet.png")
