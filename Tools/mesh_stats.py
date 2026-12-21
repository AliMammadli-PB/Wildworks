"""Prints where the lowest part of each mesh sits relative to its origin (glTF, metres, Y up).  mesh_stats.py <file.gltf>"""
import json, struct, sys, os
p = sys.argv[1]; g = json.load(open(p)); d = os.path.dirname(p)
bufs = [open(os.path.join(d, b["uri"]), "rb").read() for b in g["buffers"]]
def positions(acc):
    a = g["accessors"][acc]; v = g["bufferViews"][a["bufferView"]]
    off = v.get("byteOffset", 0) + a.get("byteOffset", 0); stride = v.get("byteStride", 12)
    return [struct.unpack_from("<3f", bufs[v["buffer"]], off + i * stride) for i in range(a["count"])]
for n in g["nodes"]:
    if "mesh" not in n: continue
    pts = [q for pr in g["meshes"][n["mesh"]]["primitives"] for q in positions(pr["attributes"]["POSITION"])]
    lo = [min(q[i] for q in pts) for i in range(3)]; hi = [max(q[i] for q in pts) for i in range(3)]
    h = hi[1] - lo[1]
    def band(a, b):
        s = [q for q in pts if lo[1] + a * h <= q[1] <= lo[1] + b * h]
        return [round(sum(q[i] for q in s) / len(s), 3) for i in (0, 2)], [round(max(q[i] for q in s) - min(q[i] for q in s), 3) for i in (0, 2)]
    print(n.get("name"), "T", n.get("translation"), "R", n.get("rotation"), "min", [round(x, 3) for x in lo], "max", [round(x, 3) for x in hi])
    print("   bottom 3% centre/extent xz", band(0, 0.03), " top 15%", band(0.85, 1))
