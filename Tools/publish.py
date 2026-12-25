"""Publishes a packaged game folder to playmint.tr/game (the Windows twin of publish.sh, which needs rsync):
    python -I Tools/publish.py <folder> <linux|windows> <version> [--dry]
Writes the manifest ("version X", then "sha256 mode path" per file), uploads as objects/<sha256> only the files the
server lacks, checks their sums there, and puts the manifest up last: that is the moment the version goes live.
--dry stops before anything is sent and says what would be.
The version that was live is kept on the server beside the new one; it comes back with
    python -I Tools/publish.py --back <linux|windows> <version>"""
import datetime, hashlib, io, json, subprocess, sys, tarfile
from pathlib import Path

back = sys.argv[1] == '--back'
game, platform, version = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3]
dry = '--dry' in sys.argv
BASE = f'/var/www/playmint-game/builds/{platform}'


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


if back:   # its files are still in objects/: only the list and the page's numbers change
    ssh(f'cd {BASE} && test -s manifest-{version}.txt && for s in $(tail -n +2 manifest-{version}.txt | cut -d" " -f1 | sort -u); do test -f objects/$s || {{ echo missing $s; exit 1; }}; done'
        f' && cp manifest-{version}.txt manifest.new && mv manifest.new manifest.txt && if test -f info-{version}.json; then cp info-{version}.json info.new && mv info.new info.json; fi && chmod -R a+rX .')
    sys.exit(f'{platform} is {version} again')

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
ssh(f"cd {BASE} && if test -s manifest.txt; then was=$(head -1 manifest.txt | cut -d' ' -f2); if test $was != {version}; then cp -p manifest.txt manifest-$was.txt; if test -f info.json; then cp -p info.json info-$was.json; fi; fi; fi")   # to go back to
subprocess.run(['ssh', '-o', 'BatchMode=yes', 'pos', f'cat > {BASE}/manifest.new && mv {BASE}/manifest.new {BASE}/manifest.txt && chmod -R a+rX /var/www/playmint-game'],
               input=manifest.encode(), check=True)
# For the web page: what is live, since when and how much there is to download.
info = json.dumps({'version': version, 'date': datetime.date.today().isoformat(), 'bytes': sum(p.stat().st_size for p in by_sum.values()), 'files': len(files)})
subprocess.run(['ssh', '-o', 'BatchMode=yes', 'pos', f'cat > {BASE}/info.new && chmod a+r {BASE}/info.new && mv {BASE}/info.new {BASE}/info.json'], input=info.encode(), check=True)
print(f'published {platform} {version}')
