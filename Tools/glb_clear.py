# Which models we bring in say of themselves that light goes through them: python Tools/glb_clear.py [folder]
#   python Tools/glb_clear.py --solid <file.glb> <material>      takes that mark away, nothing else in the file changes
# A file from outside may mark brass or wood with KHR_materials_transmission; Unreal then makes a see-through material of it.
import glob, json, os, struct, sys

if '--solid' in sys.argv:
    path, name = sys.argv[-2:]
    with open(path, 'rb') as f:
        whole = f.read()
    long = struct.unpack('<I', whole[12:16])[0]
    its = json.loads(whole[20:20 + long])
    for m in its['materials']:
        if m['name'] == name:
            m.pop('alphaMode', None)
            m.get('extensions', {}).pop('KHR_materials_transmission', None)
            if not m.get('extensions', True):
                del m['extensions']
    used = [x for x in its.get('extensionsUsed', []) if x != 'KHR_materials_transmission' or any(x in m.get('extensions', {}) for m in its['materials'])]
    its.pop('extensionsUsed', None)
    if used:
        its['extensionsUsed'] = used
    text = json.dumps(its, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    rest = whole[20 + long:]
    with open(path, 'wb') as f:
        f.write(b'glTF' + struct.pack('<II', 2, 20 + len(text) + len(rest)) + struct.pack('<I', len(text)) + b'JSON' + text + rest)
    sys.exit()

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'Art', 'genesis')
for path in sorted(glob.glob(os.path.join(root, '**', '*.gl[bt]*'), recursive=True)):
    with open(path, 'rb') as f:
        head = f.read(20)
        if head[:4] == b'glTF':
            text = f.read(struct.unpack('<I', head[12:16])[0])
        elif path.endswith('.gltf'):
            text = head + f.read()
        else:
            print('not here   ', os.path.relpath(path, root))
            continue
    its = json.loads(text)
    for i, m in enumerate(its.get('materials', [])):
        through = m.get('extensions', {}).get('KHR_materials_transmission', {}).get('transmissionFactor', 0)
        if through or m.get('alphaMode') == 'BLEND':
            count = sum(its['accessors'][p['indices']]['count'] // 3 for x in its.get('meshes', []) for p in x['primitives'] if p.get('material') == i and 'indices' in p)
            print('transmission' if through else 'blend       ', os.path.relpath(path, root), m.get('name'), count, 'triangles')
