"""Verify the level builder against the actual exported triangle vertices, without Unreal."""
import ast
import json
import struct
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "Art/export/terrain"
gltf = json.loads((folder / "terrain.gltf").read_text())
grid = json.loads((folder / "heights.json").read_text())
data = (folder / "terrain.bin").read_bytes()
primitive = gltf["meshes"][0]["primitives"][0]


def values(index, fmt):
    accessor = gltf["accessors"][index]
    view = gltf["bufferViews"][accessor["bufferView"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", struct.calcsize(fmt))
    for i in range(accessor["count"]):
        yield struct.unpack_from(fmt, data, offset + i * stride)


# build_level.py also creates an editor world at module scope. Run only its height function.
tree = ast.parse((root / "Tools/build_level.py").read_text())
function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "ground")
env = dict(SIZE=grid["size"], N=grid["n"], HEIGHTS=grid["heights"])
exec(compile(ast.Module(body=[function], type_ignores=[]), "build_level.py", "exec"), env)
ground = env["ground"]
vertices = [(100*x, 100*z, 100*y) for x, y, z in values(primitive["attributes"]["POSITION"], "<fff")]
index_format = {5123: "<H", 5125: "<I"}[gltf["accessors"][primitive["indices"]]["componentType"]]
indices = (v[0] for v in values(primitive["indices"], index_format))
maximum = 0
count = 0
for a, b, c in zip(indices, indices, indices):
    x, y, z = (sum(axis)/3 for axis in zip(vertices[a], vertices[b], vertices[c]))
    maximum = max(maximum, abs(ground(x, y) - z))
    count += 1
print(f"{count} triangle centres, largest height error {maximum:.4f} cm")
assert count == 2 * grid["n"] ** 2 and maximum < 0.2
