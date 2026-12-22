"""Build data/worlds.json: the 87 real exoplanets a game can be set on.

Sources (fetched, never typed by hand):
  NASA Exoplanet Archive, table pscomppars (measured and derived planet and star values)
  PHL Habitable Worlds Catalog, UPR Arecibo (which planets are potentially habitable, and their similarity index)

The roster rule, in order:
  1. every planet the Habitable Worlds Catalog flags as potentially habitable (its conservative and optimistic samples);
  2. three cold worlds under 10 Earth masses, for the methane and deep-ice settings the habitable zone cannot hold;
  3. the next planets of 0.5 to 2.5 Earth radii taking 0.2 to 2.1 times Earth's starlight, by similarity index, to 87.

Everything under `measured` comes from those tables. Everything under `setting` is ours: a surface nobody has seen,
chosen by the rules in plausible() from the measured values, and the game says so.

Usage: python3 tools/build_worlds.py [--cache DIR]
"""
import argparse, csv, json, math, pathlib, urllib.parse, urllib.request, zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
COUNT, COLD_SLOTS = 87, 5
TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?"
HWC = "https://www.hpcf.upr.edu/~abel/phl/hwc/data/hwc.csv"
QUERY = ("select pl_name,hostname,sy_dist,st_spectype,st_teff,st_rad,st_mass,st_lum,pl_rade,pl_bmasse,pl_bmasselim,pl_bmassprov,"
         "pl_orbper,pl_orbsmax,pl_insol,pl_eqt,pl_orbeccen,discoverymethod,disc_year,sy_pnum,pl_controv_flag "
         "from pscomppars where pl_rade<2.6 or pl_bmasse<11")


def fetch(url, path):
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(url, timeout=120).read())
    return path


def num(v):
    try:
        f = float(v)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def insolation(p):
    """Starlight at the planet, in units of Earth's (measured where given, else from the star and the orbit)."""
    a = p["pl_orbsmax"]
    if p["pl_insol"]:
        return p["pl_insol"]
    if a and p["st_lum"] is not None:
        return 10 ** p["st_lum"] / a ** 2
    if a and p["st_teff"] and p["st_rad"]:
        return p["st_rad"] ** 2 * (p["st_teff"] / 5772) ** 4 / a ** 2
    return None


def tidally_locked(p):
    """Peale's (1977) locking radius for an old planet: r = 0.027 (P0 t / Q)^(1/6) M^(1/3) AU, t 4.5 Gyr, Q 100."""
    a, m = p["pl_orbsmax"], p["st_mass"]
    if not a or not m:
        return False
    r_cm = 0.027 * (13.5 * 3600 * 4.5e9 * 3.156e7 / 100) ** (1 / 6) * (m * 1.989e33) ** (1 / 3)
    return a * 1.496e13 < r_cm


# Settings fixed by hand, each for a published reason rather than a rule.
FIXED = {
    "Proxima Cen b": "temperate",    # Alpha Centauri's own planet: the red-fungus homeworld (owner, 2026-12-22)
    "TRAPPIST-1 e": "temperate",     # the system's best case for surface water
    "TRAPPIST-1 h": "titan",         # about 170 K, where ethane is liquid
    "LHS 1140 b": "eyeball",         # JWST-era models: an ice world with a thawed ocean under its star
    "K2-18 b": "hycean",             # the planet the word was first tested on
    "Kepler-452 b": "pluvial",       # a thick, wet atmosphere round a Sun-like star
    "Kepler-186 f": "glacial",       # a third of Earth's light
    "Teegarden's Star b": "eyeball",
}


def plausible(r, s, locked):
    """Every setting the measured radius (Earth radii), starlight (Earth = 1) and locking allow."""
    if s < 0.17:
        return ["titan"]
    if r >= 2.15:
        return ["hycean"] if s < 1.3 else ["shroud", "hycean"]
    if r >= 1.75:
        return ["oceanic", "hycean"] if s < 1.2 else ["shroud", "oceanic", "pluvial"]
    if s < 0.4:
        return ["glacial", "titan"] + (["eyeball"] if locked else [])
    if s > 1.5:
        return ["magmatic", "shroud", "arid"]
    if s > 1.15:
        return ["arid", "saline", "miasma", "magmatic", "pluvial"]
    return ["temperate", "pluvial", "miasma", "saline", "arid", "oceanic"] + (["eyeball"] if locked and s < 1.0 else [])


def assign(worlds):
    """Give each world the plausible setting used least so far (ties by its seed), so the roster stays varied."""
    used = {}
    for w in worlds:
        if w["name"] in FIXED:
            used[FIXED[w["name"]]] = used.get(FIXED[w["name"]], 0) + 1
    for w in worlds:
        m, st = w["measured"], w["setting"]
        if w["name"] in FIXED:
            st["class"] = FIXED[w["name"]]
            continue
        opts = plausible(m["radius_earth"], m["starlight_earth"], st["tidally_locked"])
        st["class"] = min(opts, key=lambda c: (used.get(c, 0), zlib.crc32((w["name"] + c).encode())))
        used[st["class"]] = used.get(st["class"], 0) + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(ROOT / ".cache"))
    cache = pathlib.Path(ap.parse_args().cache)
    cache.mkdir(parents=True, exist_ok=True)
    nasa = json.loads(fetch(TAP + urllib.parse.urlencode({"query": QUERY, "format": "json"}), cache / "nasa.json").read_text())
    hwc = {r["P_NAME"]: r for r in csv.DictReader(fetch(HWC, cache / "hwc.csv").open())}
    rows = {p["pl_name"]: p for p in nasa if p["pl_rade"] and insolation(p) and not p["pl_controv_flag"]}
    raw = {p["pl_name"]: p for p in nasa}

    chosen = {n: ("conservative" if r["P_HABITABLE"] == "1" else "optimistic")
              for n, r in hwc.items() if r["P_HABITABLE"] in ("1", "2") and n in raw}
    def mass(p): return p["pl_bmasse"] or 99
    cold = sorted((p for n, p in raw.items() if n not in chosen and mass(p) < 10 and p["pl_rade"] and p["pl_rade"] < 2.4
                   and (insolation(p) or 9) < 0.17 and not p["pl_controv_flag"]), key=mass)
    for p in cold[:COLD_SLOTS]:
        chosen[p["pl_name"]] = "cold"
    esi = lambda n: num(hwc.get(n, {}).get("P_ESI")) or 0
    rest = sorted((n for n, p in rows.items() if n not in chosen and 0.2 <= insolation(p) <= 2.1 and 0.5 <= p["pl_rade"] <= 2.5),
                  key=lambda n: (-esi(n), n))
    for n in rest[:COUNT - len(chosen)]:
        chosen[n] = "extended"

    out = []
    for n in sorted(chosen, key=lambda n: (raw[n]["sy_dist"] or 9e9, n)):
        p, h = raw[n], hwc.get(n, {})
        r = p["pl_rade"] or num(h.get("P_RADIUS"))
        s = insolation(p) or num(h.get("P_FLUX"))
        seed = zlib.crc32(n.encode())
        lock = tidally_locked(p)
        # An upper limit on the mass is not a mass: gravity then comes from the radius, g = R^1.7 for a rocky body.
        m = None if p["pl_bmasselim"] else p["pl_bmasse"]
        gravity = round(m / r ** 2 if m else r ** 1.7 if r < 1.6 else 1.15, 2)
        teff = p["st_teff"] or num(h.get("S_TEMPERATURE")) or 3300
        rnd = lambda v, d: None if v is None else round(v, d)
        out.append({
            "name": n, "sample": chosen[n],
            "measured": {
                "star": p["hostname"], "spectral": p["st_spectype"] or h.get("S_TYPE") or None, "star_teff_k": rnd(teff, 0),
                "star_radius_sun": rnd(p["st_rad"], 3), "distance_ly": rnd(p["sy_dist"] * 3.26156, 1) if p["sy_dist"] else None,
                "radius_earth": rnd(r, 2), "mass_earth": rnd(m, 2), "mass_kind": p["pl_bmassprov"] if m else "Upper limit only",
                "gravity_g": rnd(m / r ** 2, 2) if m and r else None, "starlight_earth": rnd(s, 3),
                "equilibrium_k": rnd(p["pl_eqt"] or 278.5 * s ** 0.25 * 0.915, 0), "year_days": rnd(p["pl_orbper"], 2),
                "orbit_au": rnd(p["pl_orbsmax"], 4), "eccentricity": rnd(p["pl_orbeccen"], 2),
                "planets_in_system": p["sy_pnum"], "found_by": p["discoverymethod"], "found_year": p["disc_year"],
                "similarity": rnd(esi(n), 2) or None},
            "setting": {"class": None, "tidally_locked": lock, "seed": seed, "gravity_g": gravity},
        })
    assign(out)
    assert len(out) == COUNT, len(out)
    doc = {"_source": "NASA Exoplanet Archive pscomppars and PHL Habitable Worlds Catalog; built by tools/build_worlds.py",
           "worlds": out}
    text = json.dumps(doc, ensure_ascii=False, indent=1)
    (ROOT / "data/worlds.json").write_text(text + "\n")
    from collections import Counter
    print(Counter(w["setting"]["class"] for w in out), Counter(w["sample"] for w in out), sum(w["setting"]["tidally_locked"] for w in out))


if __name__ == "__main__":
    main()
