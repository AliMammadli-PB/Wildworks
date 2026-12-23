"""Downloads CC0 surfaces from ambientCG into Art/polyhaven/<Id>/ (the folder of everything fetched, not in the repository).
Usage: python3 Tools/fetch_ambientcg.py [names]   (list is below; re-running skips what is there)"""
import io, os, sys, urllib.request, zipfile

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Art", "polyhaven")
UA = {"User-Agent": "gamedev-asset-fetch/1.0"}
SURFACES = {**{f"LeafSet{i:03d}": "1K-JPG" for i in range(1, 31)}, **{f"Bark{i:03d}": "1K-JPG" for i in range(1, 17)}, "Rope001": "1K-JPG", "ThatchedRoof001A": "1K-JPG", "TreeEnd001": "1K-JPG", "Clay005": "1K-JPG",
            "Leather026": "1K-JPG", "Moss002": "1K-JPG"}

for name, res in SURFACES.items():
    if sys.argv[1:] and name not in sys.argv[1:]: continue
    to = os.path.join(ROOT, name)
    if os.path.exists(os.path.join(to, f"{name}_{res}_Color.jpg")): continue
    with urllib.request.urlopen(urllib.request.Request(f"https://ambientcg.com/get?file={name}_{res}.zip", headers=UA), timeout=120) as r: z = zipfile.ZipFile(io.BytesIO(r.read()))
    os.makedirs(to, exist_ok=True)
    for f in z.namelist():
        if f.endswith(".jpg") and "/" not in f: open(os.path.join(to, f), "wb").write(z.read(f))
    print(name, os.listdir(to), flush=True)
