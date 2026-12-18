#!/usr/bin/env python3
"""Refresh the atlas from national registers, then rebuild the pages.

    python scripts/update_registers.py                      # fetch everything enabled in data/config/registers.json
    python scripts/update_registers.py --tec-csv FILE       # use a downloaded TEC register instead of fetching
    python scripts/update_registers.py --spd-csv FILE       # use a downloaded SPEN headroom export (works even if SPEN is disabled)

Files are rewritten only when their content changes, so an unchanged
register produces no commit. A short change summary is printed (and written
to $GITHUB_STEP_SUMMARY when run in GitHub Actions).
"""
import argparse, collections, csv, datetime, io, json, os, pathlib, re, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CFG = json.loads((DATA / "config" / "registers.json").read_text(encoding="utf-8"))
TODAY = datetime.date.today().isoformat()
UA = {"User-Agent": "Data-Centre-Evidence-Atlas (github.com/popskunk-industries/Data-Centre-Evidence-Atlas)"}
summary = []


def load(key):
    return json.loads((DATA / f"{key}.json").read_text(encoding="utf-8"))


def save(key, obj, compact=False):
    """Write only if changed. Returns True when the file changed."""
    path = DATA / f"{key}.json"
    text = (json.dumps(obj, ensure_ascii=False, separators=(",", ":")) if compact else json.dumps(obj, ensure_ascii=False, indent=1)) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.write_text(text, encoding="utf-8")
    return True


def fetch(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read().decode("utf-8-sig")


def norm(row):
    """Map column names to lower_snake so labelled and API exports both work."""
    return {re.sub(r"[^a-z0-9]+", "_", k.strip().lower()).strip("_"): (v or "").strip() for k, v in row.items() if k}


def num(s):
    try:
        return float(str(s).replace(",", ""))
    except ValueError:
        return None


# ---------------------------------------------------------------- TEC register
def tec_text(local):
    """Return (csv text, how it was obtained, file name)."""
    if local:
        return pathlib.Path(local).read_text(encoding="utf-8-sig"), "local file", pathlib.Path(local).name
    try:  # the dataset listing gives the current dated file, e.g. tec-register-14-december-2026.csv
        pkg = json.loads(fetch(CFG["tec"]["datapackage"]))
        res = pkg["result"]["resources"][0]
        return fetch(res["path"]), "NESO data portal", res["path"].rsplit("/", 1)[-1]
    except Exception as e:
        return fetch(CFG["tec"]["datastore_dump"]), f"NESO datastore dump ({e.__class__.__name__} on dataset listing)", ""


def update_tec(local=None):
    text, how, fname = tec_text(local)
    rows = [norm(r) for r in csv.DictReader(io.StringIO(text))]
    if len(rows) < 500 or "project_name" not in rows[0]:
        raise SystemExit(f"TEC register looks wrong ({len(rows)} rows); refusing to update.")
    meta = load("meta")
    changed = False
    for site, words in CFG["tec"]["sites"].items():
        hits = []
        for r in rows:
            hay = (r.get("project_name", "") + " " + r.get("connection_site", "")).lower()
            if r.get("host_to", "") != CFG["tec"]["host"] or not any(w in hay for w in words):
                continue
            hits.append({
                "name": r["project_name"], "customer": r.get("customer_name", ""),
                "site": r.get("connection_site", ""), "status": r.get("project_status", ""),
                # Per-phase MW. Phased projects have one row per phase and the cumulative column
                # repeats earlier phases, so summing it would double-count.
                "mw": (num(r.get("mw_connected")) or 0) + (num(r.get("mw_increase_decrease")) or 0),
                "connected_mw": num(r.get("mw_connected")) or 0,
                "effective": r.get("mw_effective_from", ""), "plant": r.get("plant_type", "").replace(";", ", "),
                "gate": r.get("gate", ""), "agreement": r.get("agreement_type", ""), "id": r.get("project_number", ""),
            })
        hits.sort(key=lambda h: (-h["mw"], h["name"]))
        old = {h["id"]: h for h in (load(f"{site}/tec") if (DATA / f"{site}/tec.json").exists() else [])}
        new = {h["id"]: h for h in hits}
        added = [new[i]["name"] for i in new if i not in old]
        gone = [old[i]["name"] for i in old if i not in new]
        moved = [new[i]["name"] for i in new if i in old and new[i] != old[i]]
        if save(f"{site}/tec", hits):
            changed = True
            summary.append(f"TEC {site}: {len(hits)} projects, {sum(h['mw'] for h in hits):,.0f} MW"
                           + (f"; new: {', '.join(added)}" if added else "")
                           + (f"; removed: {', '.join(gone)}" if gone else "")
                           + (f"; changed: {', '.join(moved)}" if moved else ""))
    meta["tec"] = {**meta.get("tec", {}), "checked": TODAY, "rows": len(rows), "via": how}
    m = re.search(r"(\d{1,2})[-_ ]([a-z]+)[-_ ](\d{4})", fname.lower())
    meta["tec"]["register_date"] = (datetime.datetime.strptime(" ".join(m.groups()), "%d %B %Y").date().isoformat()
                                    if m else TODAY)
    if changed:
        meta["updated"] = TODAY
    save("meta", meta)
    if not changed:
        summary.append("TEC: no changes for the atlas areas.")


# ---------------------------------------------------------------- SPEN headroom
def spd_text(local):
    if local:
        return pathlib.Path(local).read_text(encoding="utf-8-sig")
    key = os.environ.get("SPEN_API_KEY")
    if not key:
        raise SystemExit("SPEN is enabled but SPEN_API_KEY is not set.")
    return fetch(CFG["spd"]["export"], {"Authorization": f"Apikey {key}"})


def update_spd(local=None):
    c = CFG["spd"]
    text = spd_text(local)
    sample = text[:2000]
    delim = ";" if sample.count(";") > sample.count(",") else ","
    rows = [norm(r) for r in csv.DictReader(io.StringIO(text), delimiter=delim)]
    rows = [r for r in rows if r.get("headroom_type", "").lower() == "demand"]
    if len(rows) < 5000:
        raise SystemExit(f"SPEN export looks wrong ({len(rows)} demand rows); refusing to update.")
    S, gsp = collections.defaultdict(dict), {}
    for r in rows:
        p = r["primary_substation"]
        y, v = int(r["year"]), num(r["headroom_mw"]) or 0.0
        # SPEN sometimes publishes duplicate rows for one substation, scenario and year; use the lower (cautious) value
        S[(p, r["scenario"])][y] = min(v, S[(p, r["scenario"])].get(y, v))
        gsp[p] = r["gsp"]

    def series(p, sc):
        s = dict(S.get((p, sc), {}))
        if sc != "HT":  # EE and HE start in 2035; use HT before then
            s.update({y: v for y, v in S.get((p, "HT"), {}).items() if y < c["ht_only_before"]})
        return s

    def zero_years(p):
        out = []
        for sc in c["scenarios"]:
            s = series(p, sc)
            out.append(next((y for y in sorted(s) if s[y] < c["threshold_mw"]), 0))
        return out

    def resolve(p):
        p = c["aliases"].get(p, p)
        return p if p in gsp else None

    def decline(g):
        ps = [p for p, x in gsp.items() if x == g]
        out = []
        for sc in c["scenarios"]:
            a = sum(series(p, sc).get(c["base_year"], 0) for p in ps)
            b = sum(series(p, sc).get(c["end_year"], 0) for p in ps)
            out.append(round(100 * (1 - b / a)) if a else None)
        return out

    meta, changed = load("meta"), False
    for key in c["spd_files"]:
        fc, diffs = load(key), []
        for f in fc["features"]:
            pr, p = f["properties"], resolve(f["properties"]["p"])
            new = {"g": gsp[p], "z": zero_years(p)} if p else {"g": None, "z": ["nodata"] * 3}
            if pr.get("g") != new["g"] or pr.get("z") != new["z"]:
                diffs.append(f"{pr['p']} {pr.get('z')}→{new['z']}")
                pr.update(new)
        if save(key, fc, compact=True):
            changed = True
            summary.append(f"SPEN {key}: {len(diffs)} areas changed" + (f" ({'; '.join(diffs[:8])}{'…' if len(diffs) > 8 else ''})" if diffs else ""))
    local_ = load(c["local_file"])
    for pid, v in local_.items():
        p = resolve(v["primary"])
        if p:
            v.update({"gsp": gsp[p], "zero": zero_years(p), "decline": decline(gsp[p])})
    if save(c["local_file"], local_):
        changed = True
        summary.append("SPEN: proposal grid outlook changed: " + "; ".join(f"{k} {v['zero']}" for k, v in local_.items()))
    nat = load(c["national_file"])
    n = 0
    for cell in nat["cells"]:
        if cell[6]:
            p = resolve(cell[6][0])
            if p and [cell[6][1], cell[6][2]] != [gsp[p], zero_years(p)]:
                cell[6] = [cell[6][0], gsp[p], zero_years(p)]
                n += 1
    if save(c["national_file"], nat, compact=True):
        changed = True
        summary.append(f"SPEN national screen: {n} cells changed")
    meta["spd"] = {**meta.get("spd", {}), "checked": TODAY}
    if changed:
        meta["updated"] = TODAY
    save("meta", meta)
    if not changed:
        summary.append("SPEN: no changes.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tec-csv")
    ap.add_argument("--spd-csv")
    ap.add_argument("--skip-tec", action="store_true")
    a = ap.parse_args()
    if not a.skip_tec:
        update_tec(a.tec_csv)
    if a.spd_csv or CFG["spd"].get("enabled"):
        update_spd(a.spd_csv)
    else:
        summary.append("SPEN: skipped (disabled in data/config/registers.json until the licence is confirmed).")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py")], check=True)
    text = "\n".join("- " + s for s in summary)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Register update\n\n" + text + "\n")


if __name__ == "__main__":
    main()
