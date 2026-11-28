"""Fully automatic Minitree covers.

1. (optional) pulls new Minitree releases from the site's catalogue.json (env CATALOGUE_URL)
2. fills missing letters / colours in covers.csv (no duplicates with the collection)
3. renders every cover that doesn't exist yet into covers/
Run: python auto.py
"""
import csv, hashlib, json, os, sys, urllib.request
import cover

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "covers.csv")
OUT = os.path.join(HERE, "covers")
FIELDS = ["letters", "bg", "fg", "artist", "title", "file"]

# pairs already used by the reference collection
RESERVED = set("RA PL TC KM DS LY JP BR VN MG RN SK AQ HZ LP IV NR JM EL FW".split())
NARROW = set("IJ1")

# two-colour pairs in the spirit of the collection (bg, fg)
PALETTE = [
    ("#1440C8", "#F2EEE6"), ("#5A1622", "#E9C3B9"), ("#1F3A2B", "#E5D9C5"), ("#DE6650", "#EDE4D6"),
    ("#D9A02B", "#141414"), ("#B9AED6", "#1B2440"), ("#F07A1A", "#F4E9D8"), ("#B8C21E", "#141414"),
    ("#1E9A8E", "#141414"), ("#EE8FA6", "#4A1530"), ("#C49A6C", "#3A2414"), ("#8C8C8C", "#EDEDED"),
    ("#86CFC4", "#141414"), ("#C8201E", "#F2E6D6"), ("#7F9A78", "#F2EEE6"), ("#5B3E99", "#CDBFEA"),
    ("#4A90D9", "#152A55"), ("#E3A93A", "#1E2A48"), ("#B9DDBD", "#1E4D30"), ("#E9D7B0", "#1D3170"),
    ("#8E3A1F", "#EDE4D3"), ("#1E4D5C", "#F0DDB0"), ("#2B2B2B", "#E9E2D4"), ("#3B2346", "#E7C9A9"),
    ("#0F5C4A", "#F3C7B5"), ("#6B1E3A", "#F1D7A3"), ("#E4572E", "#1A1A2E"), ("#274060", "#F5B841"),
]


def read_rows():
    if not os.path.exists(CSV):
        return []
    with open(CSV, newline="", encoding="utf-8") as fh:
        return [{k: (r.get(k) or "").strip() for k in FIELDS} for r in csv.DictReader(fh)]


def write_rows(rows):
    with open(CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader(); w.writerows(rows)


def pull_catalogue(rows):
    url = os.environ.get("CATALOGUE_URL")
    if not url:
        return 0
    data = json.load(urllib.request.urlopen(url, timeout=30))
    items = data if isinstance(data, list) else data.get("releases", [])
    have = {(r["artist"].lower(), r["title"].lower()) for r in rows}
    added = 0
    for it in items:
        label = str(it.get("label", "")).lower()
        artist, title = str(it.get("artist", "")).strip(), str(it.get("title", "")).strip()
        if "minitree" not in label or not artist or not title or "unknown" in artist.lower():
            continue
        if (artist.lower(), title.lower()) not in have:
            rows.append({k: "" for k in FIELDS} | {"artist": artist, "title": title})
            have.add((artist.lower(), title.lower())); added += 1
    return added


def pick_letters(artist, used):
    words = [w for w in "".join(c if c.isalnum() else " " for c in artist.upper()).split()]
    if not words:
        return "MT"
    first = words[0][0]
    cands = []
    if len(words) > 1:
        cands.append(words[-1][0])
    letters = "".join(words)
    cands += [c for c in reversed(letters[1:])]      # VENN -> N, SATSKI -> (I skipped) K
    for c in cands:
        if c in NARROW or c == first or first in NARROW:
            continue
        if first + c not in used:
            return first + c
    for c in cands:                                  # fallback: allow anything unused
        if first + c not in used:
            return first + c
    return first + cands[0] if cands else first * 2


def pick_colours(key, used):
    free = [p for p in PALETTE if p not in used] or PALETTE
    i = int(hashlib.md5(key.encode()).hexdigest(), 16) % len(free)
    return free[i]


def main():
    rows = read_rows()
    added = pull_catalogue(rows)
    used_letters = RESERVED | {r["letters"] for r in rows if r["letters"]}
    used_cols = {(r["bg"].upper(), r["fg"].upper()) for r in rows if r["bg"]}
    used_cols = {(b, f) for b, f in PALETTE if (b.upper(), f.upper()) in used_cols}
    os.makedirs(OUT, exist_ok=True)
    made = []
    for r in rows:
        if not r["artist"] or not r["title"]:
            continue
        if not r["letters"]:
            r["letters"] = pick_letters(r["artist"], used_letters); used_letters.add(r["letters"])
        if not r["bg"] or not r["fg"]:
            r["bg"], r["fg"] = pick_colours(r["artist"] + r["title"], used_cols); used_cols.add((r["bg"], r["fg"]))
        if not r["file"]:
            r["file"] = f"{cover.slug(r['artist'])}_{cover.slug(r['title'])}.png"
        path = os.path.join(OUT, r["file"])
        if not os.path.exists(path):
            cover.make(r["letters"], r["bg"], r["fg"], r["artist"], r["title"], path)
            made.append(r["file"])
    write_rows(rows)
    print(f"catalogue: +{added} | rendered: {len(made)}")
    for m in made:
        print(" -", m)


if __name__ == "__main__":
    sys.exit(main())
