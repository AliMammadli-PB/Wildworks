"""Publishes a packaged game folder to playmint.tr/game (the Windows twin of publish.sh, which needs rsync):
    python -I Tools/publish.py <folder> <linux|windows> <version> [--dry]
Writes the manifest ("version X", then "sha256 mode path" per file), uploads as objects/<sha256> only the files the
server lacks, checks their sums there, and puts the manifest up last: that is the moment the version goes live.
--dry stops before anything is sent and says what would be.
A big container of the engine (.ucas) also gets parts/<sha256>: the list of its pieces, so that a player who has another
version downloads only the pieces that are new. --dry says how much that is for a player of the live version. A version
that went out without such lists gets them from the folder it was published from; nothing goes live by this:
    python -I Tools/publish.py --parts <folder> <linux|windows>
The version that was live is kept on the server beside the new one; it comes back with
    python -I Tools/publish.py --back <linux|windows> <version>"""
import datetime, hashlib, io, json, os, struct, subprocess, sys, tarfile
from pathlib import Path

back = sys.argv[1] == '--back'
lists = sys.argv[1] == '--parts'
game, platform, version = (Path(sys.argv[2]).resolve(), sys.argv[3], '') if lists else (Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3])
dry = '--dry' in sys.argv
SITE = os.environ.get('WW_SITE', '/var/www/playmint-game')   # another place for Tools/launcher/test_update.py
BASE = f'{SITE}/builds/{platform}'


def ssh(command, **kw):
    return subprocess.run(['ssh', '-o', 'BatchMode=yes', 'pos', command], check=True, **kw)


def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def runs(path):
    """Must the launcher make it executable? Told by what the file is: on Windows there is no such mark on it."""
    with open(path, 'rb') as f:
        return path.suffix in ('.exe', '.sh') or f.read(4) == b'\x7fELF'


PIECED = 32 << 20      # as in launcher.c: smaller files are not worth a list
NEAR_BY = 256 << 10


def cuts(ucas):
    """Where a container's pieces begin, read from the .utoc beside it: every asset, and every fourth 64 KB block within a
    long one. An asset that did not change is the same bytes in the next version, only at another place."""
    d = ucas.with_suffix('.utoc').read_bytes()
    size, n, blocks, block_size = struct.unpack_from('<4I', d, 20)
    unit, = struct.unpack_from('<I', d, 44)
    partitions, = struct.unpack_from('<I', d, 52)
    seeds, = struct.unpack_from('<I', d, 84)
    loose, = struct.unpack_from('<I', d, 96)
    if d[:16] != b'-==--==--==--==-' or block_size != 12 or partitions != 1:
        raise ValueError(f'{ucas.name}: the engine writes its .utoc differently now')
    places, at = size + 12 * n, size + 22 * n + 4 * (seeds + loose)
    start = [int.from_bytes(d[at + 12 * i:at + 12 * i + 5], 'little') for i in range(blocks)]
    found = {0}
    for i in range(n):
        e = d[places + 10 * i:places + 10 * i + 10]
        first, length = int.from_bytes(e[:5], 'big') // unit, int.from_bytes(e[5:], 'big')
        found.update(start[first:first + -(-length // unit):4])
    return sorted(found)


def pieces(path):
    """The list for one file, or None: b"WWPARTS1", the count, then length and half a sha256 of each piece."""
    size = path.stat().st_size
    if path.suffix != '.ucas' or size < PIECED:
        return None
    try:
        at = cuts(path) + [size]
    except (OSError, ValueError, struct.error, IndexError) as e:
        print(f'  no list of pieces, players download the whole file: {e}', flush=True)
        return None
    if at[-2] >= size or max(b - a for a, b in zip(at, at[1:])) > 4 << 20:
        print(f'  no list of pieces, players download the whole file: {path.name} and its .utoc do not fit together', flush=True)
        return None
    out = [b'WWPARTS1' + struct.pack('<I', len(at) - 1)]
    with open(path, 'rb') as f:
        for a, b in zip(at, at[1:]):
            out.append(struct.pack('<I', b - a) + hashlib.sha256(f.read(b - a)).digest()[:16])
    return b''.join(out)


def to_download(new, old):
    """What a player with `old` downloads of `new`, counted as the launcher does it."""
    have = {old[i:i + 20] for i in range(12, len(old), 20)}
    total = between = 0
    begun = False
    for i in range(12, len(new), 20):
        length, = struct.unpack_from('<I', new, i)
        if new[i:i + 20] not in have:
            total += length + (between if begun else 0)
            begun, between = True, 0
        elif begun:
            between += length
            begun = between <= NEAR_BY
    return total


def send_lists(by_sum):
    """Uploads the lists the server lacks."""
    there = set(ssh(f'mkdir -p {BASE}/parts && ls {BASE}/parts', capture_output=True, text=True).stdout.split())
    for s, p in by_sum.items():
        data = None if s in there else pieces(p)
        if data:
            ssh(f'cat > {BASE}/parts/{s}.new && test $(stat -c %s {BASE}/parts/{s}.new) = {len(data)} && chmod a+r {BASE}/parts/{s}.new && mv {BASE}/parts/{s}.new {BASE}/parts/{s} && chmod a+rx {BASE}/parts', input=data)
            print(f'  list of {(len(data) - 12) // 20} pieces for {p.name}', flush=True)


if back:   # its files are still in objects/: only the list and the page's numbers change
    ssh(f'cd {BASE} && test -s manifest-{version}.txt && for s in $(tail -n +2 manifest-{version}.txt | cut -d" " -f1 | sort -u); do test -f objects/$s || {{ echo missing $s; exit 1; }}; done'
        f' && cp manifest-{version}.txt manifest.new && mv manifest.new manifest.txt && if test -f info-{version}.json; then cp info-{version}.json info.new && mv info.new info.json; fi && chmod -R a+rX .')
    sys.exit(f'{platform} is {version} again')

if lists:
    send_lists({digest(p): p for p in game.rglob('*.ucas') if p.stat().st_size >= PIECED})
    sys.exit(0)

files = sorted(p for p in game.rglob('*') if p.is_file() and p.name != 'manifest.txt')
lines, by_sum = [f'version {version}'], {}
for p in files:
    rel = p.relative_to(game).as_posix()
    s = digest(p)
    by_sum.setdefault(s, p)
    lines.append(f"{s} {'x' if runs(p) else '-'} {rel}")
manifest = '\n'.join(lines) + '\n'
(game.parent / f'manifest-{platform}.txt').write_text(manifest, encoding='utf-8', newline='\n')
(game / 'manifest.txt').write_text(manifest, encoding='utf-8', newline='\n')

have = set(ssh(f'mkdir -p {BASE}/objects && ls {BASE}/objects', capture_output=True, text=True).stdout.split())
need = {s: p for s, p in by_sum.items() if s not in have}
size = sum(p.stat().st_size for p in need.values())
print(f'{len(files)} files, {len(need)} to upload ({size / 2**20:.0f} MB)', flush=True)
if dry:
    live = dict(reversed(l.split(' ', 2)[::2]) for l in ssh(f'cat {BASE}/manifest.txt 2>/dev/null || true', capture_output=True, text=True).stdout.splitlines()[1:])
    total = 0
    for l in lines[1:]:
        s, _, rel = l.split(' ', 2)
        if live.get(rel) == s:
            continue
        old = ssh(f'cat {BASE}/parts/{live.get(rel, "none")} 2>/dev/null || true', capture_output=True).stdout
        new = pieces(by_sum[s]) if old else None
        total += to_download(new, old) if new else by_sum[s].stat().st_size
    print(f'a player of the live version downloads {total / 2**20:.0f} MB')
    sys.exit(0)

if need:
    # Into a side folder first: a broken connection must not leave half a file under a whole file's name.
    ssh(f'rm -rf {BASE}/incoming && mkdir -p {BASE}/incoming')
    pipe = subprocess.Popen(['ssh', '-o', 'BatchMode=yes', 'pos', f'tar -xf - -C {BASE}/incoming'], stdin=subprocess.PIPE)
    with tarfile.open(fileobj=pipe.stdin, mode='w|') as tar:
        for s, p in need.items():
            print(f'  {p.relative_to(game).as_posix()} ({p.stat().st_size / 2**20:.0f} MB)', flush=True)
            tar.add(p, arcname=s)
    pipe.stdin.close()
    if pipe.wait():
        sys.exit('upload failed')
    bad = ssh(f"cd {BASE}/incoming && for f in *; do [ \"$(sha256sum \"$f\" | cut -d' ' -f1)\" = \"$f\" ] || echo $f; done", capture_output=True, text=True).stdout.split()
    if bad:
        sys.exit(f'damaged on the way: {bad}')
    ssh(f'mv {BASE}/incoming/* {BASE}/objects/ && rmdir {BASE}/incoming')
send_lists(by_sum)
ssh(f"cd {BASE} && if test -s manifest.txt; then was=$(head -1 manifest.txt | cut -d' ' -f2); if test $was != {version}; then cp -p manifest.txt manifest-$was.txt; if test -f info.json; then cp -p info.json info-$was.json; fi; fi; fi")   # to go back to
subprocess.run(['ssh', '-o', 'BatchMode=yes', 'pos', f'cat > {BASE}/manifest.new && mv {BASE}/manifest.new {BASE}/manifest.txt && chmod -R a+rX {SITE}'],
               input=manifest.encode(), check=True)
# For the web page: what is live, since when and how much there is to download.
info = json.dumps({'version': version, 'date': datetime.date.today().isoformat(), 'bytes': sum(p.stat().st_size for p in by_sum.values()), 'files': len(files)})
subprocess.run(['ssh', '-o', 'BatchMode=yes', 'pos', f'cat > {BASE}/info.new && chmod a+r {BASE}/info.new && mv {BASE}/info.new {BASE}/info.json'], input=info.encode(), check=True)
print(f'published {platform} {version}')
