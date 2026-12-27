"""Finds pictures and surfaces that an older model left behind. Importing a changed .glb again puts the new shape in the place of the old one, but Interchange
leaves the textures and materials that are already there as they are: a model whose sheet was baked anew then wears the old sheet on its new UVs (the stone axe
of 0.9.3 build 2, black and pale patches along the shaft). Every asset says in its header which file it came from and that file's MD5, so it can be told
without the editor:
  python Tools/stale.py                     lists the models with something stale, changes nothing
  python Tools/stale.py --drop [names]      takes away all that came from those files, so that the next import makes it afresh, as the first time
  python Tools/stale.py --lost              after the import: what did not come back under its old name, and which assets still ask for it
make_world.ps1 does the second before each import step (--drop --step found_import). The names are written to Saved/stale.txt: since.due lets those files
through whatever -wwsince says. Afterwards run found_skins, tool_sockets, tree_sockets and genesis_catalog, as after a first import. Close the editor before."""
import hashlib, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
STEP = {'found_import': ('Found',), 'works_import': ('Works', 'Belts'), 'factory_import': ('Field',)}   # where each import script puts its models
TOLD = re.compile(rb'"RelativeFilename" : "([^"]*)", "Timestamp" : "\d+", "FileMD5" : "(\w{32})"')
_md5 = {}

def md5(f):   # None: the file is not here, or only a pointer
    if f not in _md5: _md5[f] = hashlib.md5(f.read_bytes()).hexdigest() if f.is_file() and f.stat().st_size > 1000 else None
    return _md5[f]

def origin(asset):   # the model an asset was made from, and that file's MD5 at the time
    with open(asset, 'rb') as h: head = h.read(65536)
    for name, was in TOLD.findall(head):
        at = name.decode('utf-8', 'replace').replace('\\', '/').find('Art/')
        if at >= 0 and name.lower().endswith(b'.glb'): return ROOT / name.decode('utf-8', 'replace').replace('\\', '/')[at:], was.decode()
    return None

def look(folders):
    came, stale, absent = {}, {}, set()
    for folder in folders:
        for a in sorted((ROOT / 'Content/Genesis' / folder).rglob('*.uasset')):
            if a.stat().st_size < 1000: absent.add(a); continue   # a pointer of LFS
            if not (o := origin(a)): continue
            f, was = o; came.setdefault(f, []).append(a)
            now = md5(f)
            if now is None: absent.add(f)
            elif now != was: stale.setdefault(f, []).append(a)
    return came, stale, absent

def lost():
    out = subprocess.run(['git', 'diff', 'HEAD', '--name-only', '--diff-filter=D', '--', 'Content'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\n')
    gone = {('/Game/' + n.removeprefix('Content/').rsplit('.', 1)[0]).encode(): n for n in out if n}; ask = {}
    if gone:
        for a in (x for x in (ROOT / 'Content').rglob('*.u*') if x.suffix in ('.uasset', '.umap')):
            for k in set(re.findall(rb'/Game/[\w./-]+', a.read_bytes())) & gone.keys(): ask.setdefault(k, []).append(a.relative_to(ROOT).as_posix())
    for k in gone: print(f'WW lost: {k.decode()}: {"asked for by " + ", ".join(ask[k][:6]) if k in ask else "nobody asks for it"}')
    print(f'WW lost: {len(gone)} assets did not come back, {len(ask)} of them are still asked for'); return bool(ask)

if __name__ == '__main__':
    if '--lost' in sys.argv: sys.exit(lost())
    args = sys.argv[1:]; drop = '--drop' in args; step = args[args.index('--step') + 1] if '--step' in args else ''
    if step and step not in STEP: sys.exit()
    names = {a.removeprefix('GX_') for a in args if not a.startswith('--') and a != step}
    came, stale, absent = look(STEP[step] if step else [f for v in STEP.values() for f in v])
    if names: stale = {f: v for f, v in stale.items() if f.stem.removeprefix('GX_') in names}
    if absent: print(f'WW stale: {len(absent)} files are not here (git lfs pull) and were not looked at')
    for f, v in stale.items(): print(f'WW stale: {f.stem}: {len(v)} of {len(came[f])} assets are from another state of the file: {", ".join(sorted(a.stem for a in v)[:4])}{" ..." if len(v) > 4 else ""}')
    if drop:
        # What was changed in the editor and is not committed has no other copy.
        mine = subprocess.run(['git', 'status', '--porcelain', '-z', '--', 'Content/Genesis'], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', check=True).stdout.split('\0')
        mine = {(ROOT / n[3:]).resolve() for n in mine if n and 'D' not in n[:2]}
        own = [a for f in stale for a in came[f] if a.resolve() in mine]
        if own: sys.exit('WW stale: nothing taken away, these are not committed: ' + ', '.join(a.stem for a in own[:12]))
        for f in stale:
            for a in came[f]: a.unlink()
        if stale:
            note = ROOT / 'Saved/stale.txt'; note.parent.mkdir(exist_ok=True)
            with open(note, 'a', encoding='utf-8') as h: h.writelines(f'{f.relative_to(ROOT).as_posix()}\n' for f in stale)
    print(f'WW stale: {len(stale)} models{" taken away, to be brought in afresh" if drop else ""}')
