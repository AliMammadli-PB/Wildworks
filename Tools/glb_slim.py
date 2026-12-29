"""What Blender's exporter leaves wrong or large. A picture without a node that names its coordinates comes out with coordinates number -1, which no reader knows: these files have one set only, so the number goes. And a model file's large pictures without see-through dots, from PNG to JPEG (quality 90, colour at full width): a stage's file came to 136 MB, more than the store takes for one file (100).
  python3 Tools/glb_slim.py <file.glb> ...    also called by Tools/stage_acts.py"""
import json, struct, sys
from pathlib import Path


def right(x):
    if isinstance(x, dict):
        if x.get('texCoord', 0) < 0: del x['texCoord']
        for v in x.values(): right(v)
    elif isinstance(x, list):
        for v in x: right(v)


def slim(f, least=250_000):
    import cv2, numpy as np
    b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); body = b[28 + n:]; right(j['materials']) if 'materials' in j else None; views = j['bufferViews']; of = {i['bufferView']: i for i in j.get('images', [])}; out, at = [], 0
    for k, v in enumerate(views):
        a = v.get('byteOffset', 0); p = body[a:a + v['byteLength']]; i = of.get(k)
        if i and i['mimeType'] == 'image/png' and len(p) > least:
            m = cv2.imdecode(np.frombuffer(p, np.uint8), cv2.IMREAD_UNCHANGED)
            if m.ndim == 3 and m.shape[2] == 4 and m[..., 3].min() == 255: m = m[..., :3]
            if m.dtype == np.uint8 and (m.ndim == 2 or m.shape[2] == 3):
                ok, q = cv2.imencode('.jpg', m, [cv2.IMWRITE_JPEG_QUALITY, 90, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
                if ok and len(q) < len(p): p = q.tobytes(); i['mimeType'] = 'image/jpeg'
        v['byteOffset'], v['byteLength'] = at, len(p); p += bytes(-len(p) % 4); out.append(p); at += len(p)
    j['buffers'][0]['byteLength'] = at; t = json.dumps(j, ensure_ascii=False, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    f.write_bytes(struct.pack('<4sIIII', b'glTF', 2, 28 + len(t) + at, len(t), 0x4E4F534A) + t + struct.pack('<II', at, 0x004E4942) + b''.join(out))
    return len(b), f.stat().st_size


if __name__ == '__main__':
    for x in sys.argv[1:]: print(x, '%.1f -> %.1f MB' % tuple(k / 1e6 for k in slim(Path(x))))
