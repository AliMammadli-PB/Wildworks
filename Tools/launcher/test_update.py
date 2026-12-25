#!/usr/bin/env python3
"""Tries the real launcher and the real publish.py against a small made-up game and a server on this computer:
    python3 -I Tools/launcher/test_update.py <WildworksLauncher.exe> [<an older WildworksLauncher.exe>]
Linux with wine (and a display, or xvfb-run in front), or Windows with Git's bash and, in WW_SSH, a folder with an ssh.exe
that runs its last argument in bash. ssh is replaced by a local shell, so nothing leaves the computer."""
import hashlib, http.server, os, random, re, shutil, struct, subprocess, sys, tempfile, threading, time
from pathlib import Path

launcher, older = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
tools = Path(__file__).resolve().parent.parent
top = Path(tempfile.mkdtemp(prefix='ww-update-'))
site, home = top / 'site', top / 'home'
windows = os.name == 'nt'
(top / 'bin').mkdir()
(top / 'bin/ssh').write_text('#!/bin/bash\nexec bash -c "${@: -1}"\n')
(top / 'bin/ssh').chmod(0o755)
env = dict({k: os.environ[k] for k in ('HOME', 'DISPLAY', 'XAUTHORITY', 'WINEPREFIX') if k in os.environ}, PATH=f"{top / 'bin'}:{os.environ['PATH']}", WW_SITE=str(site), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml=')
if windows:
    env = dict(os.environ, PATH=os.environ['WW_SSH'] + ';' + os.environ['PATH'], WW_SITE='/' + site.as_posix().replace(':', '', 1))
run = [] if windows else ['wine']
wine_path = lambda p: str(p) if windows else 'Z:' + str(p).replace('/', '\\')


def stop(p):
    if windows:
        p.kill()
    else:
        subprocess.run(['wineserver', '-k'], env=env)
    p.wait()


rnd = random.Random(7)


class Server(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    sent = drop = requests = 0      # drop: break the connection after so many bytes of one answer
    ranges = True

    def do_GET(self):
        S = Server
        file = site / 'builds/windows' / self.path.split('?')[0].lstrip('/')
        if not file.is_file():
            self.send_response(404); self.send_header('Content-Length', '0'); self.end_headers(); return
        size = file.stat().st_size
        a, b = 0, size
        m = re.match(r'bytes=(\d+)-(\d*)', self.headers.get('Range', '')) if S.ranges else None
        if m:
            a, b = int(m[1]), int(m[2]) + 1 if m[2] else size
        self.send_response(206 if m else 200)
        if m:
            self.send_header('Content-Range', f'bytes {a}-{b - 1}/{size}')
        self.send_header('Content-Length', str(b - a)); self.end_headers()
        S.requests += 1
        n = 0
        with open(file, 'rb') as f:
            f.seek(a)
            while a < b:
                if S.drop and n >= S.drop:
                    self.close_connection = True; return
                block = f.read(min(1 << 16, b - a))
                try:
                    self.wfile.write(block)
                except OSError:
                    self.close_connection = True; return
                a += len(block); n += len(block)
                if '/objects/' in self.path:
                    S.sent += len(block)

    def log_message(self, *a):
        pass


web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Server)
web.daemon_threads = True
threading.Thread(target=web.serve_forever, daemon=True).start()


def container(folder, assets):
    """A .ucas with its .utoc, laid out as the engine does: every asset begins a new 64 KB block, blocks lie 16-aligned."""
    places, blocks, data = b'', b'', bytearray()
    unit = 0
    for a in assets:
        places += (unit << 16).to_bytes(5, 'big') + len(a).to_bytes(5, 'big')
        for i in range(0, len(a), 65536):
            b = a[i:i + 65536]
            blocks += len(data).to_bytes(5, 'little') + len(b).to_bytes(3, 'little') * 2 + b'\0'
            data += b + b'\0' * (-len(b) % 16)
            unit += 1
    head = bytearray(144)
    head[:16] = b'-==--==--==--==-'
    struct.pack_into('<4I', head, 20, 144, len(assets), unit, 12)
    struct.pack_into('<I', head, 44, 65536)
    struct.pack_into('<I', head, 52, 1)
    (folder / 'Game.ucas').write_bytes(data)
    (folder / 'Game.utoc').write_bytes(bytes(head) + b'\0' * 12 * len(assets) + places + blocks)


def version(name, assets, exe, with_launcher=None):
    g = top / name
    paks = g / 'Wildworks/Content/Paks'
    paks.mkdir(parents=True)
    container(paks, assets)
    (g / 'Wildworks.exe').write_bytes(exe)
    if with_launcher:
        (g / 'Launcher').mkdir(); shutil.copy(with_launcher, g / 'Launcher/WildworksLauncher.exe')
    return g


def publish(*args):
    return subprocess.run([sys.executable, '-I', tools / 'publish.py', *args], env=env, check=True, stdout=subprocess.PIPE, text=True).stdout


def update(folder, exe=launcher, stop_after=None):
    """A silent install or update; the log's text comes back, and how many bytes of game files were sent."""
    Server.sent = Server.requests = 0
    e = dict(env, WW_INSTALL_DIR=wine_path(folder), WW_UPDATE_URL=f'http://127.0.0.1:{web.server_port}', WW_NO_RUN='1')
    p = subprocess.Popen([*run, exe, '--install'], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if stop_after:
        end = time.time() + 60
        while Server.sent < stop_after and time.time() < end:
            time.sleep(.01)
        stop(p)
    else:
        try:
            p.wait(120)
        except subprocess.TimeoutExpired:   # an error page waits for a click
            stop(p)
    log = folder / 'launcher.log'
    return log.read_text('utf-8', 'replace') if log.exists() else '', Server.sent


def same(game, folder):
    for f in game.rglob('*'):
        if f.is_file() and f.read_bytes() != (folder / f.relative_to(game)).read_bytes():
            return False
    return not [p for p in folder.rglob('*part')]


failed = 0


def check(what, ok, more=''):
    global failed
    failed += not ok
    print('ok  ' if ok else 'FAIL', what, more, flush=True)


try:
    assets = [rnd.randbytes(rnd.choice((3000, 40000, 300000, 900000))) for _ in range(220)]
    size = sum(map(len, assets))
    one = version('one', assets, b'game 1')
    changed = assets[150:] + [rnd.randbytes(500000)] + assets[:60] + [rnd.randbytes(len(assets[60]))] + assets[61:150]   # moved, added, changed
    two = version('two', changed, b'game 2')
    three = version('three', changed[:-1] + [rnd.randbytes(70000)], b'game 3', launcher)
    new = 500000 + len(assets[60])
    print(f'game of {size >> 20} MB, {new >> 10} KB of it new in the second version')

    publish(one, 'windows', '1'); a = home / 'a/Wildworks'
    log, sent = update(a); check('first install', same(one, a), f'{sent >> 10} KB')
    shutil.copytree(a, home / 'damaged/Wildworks', copy_function=shutil.copy2)
    for n in ('whole', 'noranges', 'drops', 'killed', 'older'):
        shutil.copytree(a, home / n / 'Wildworks', copy_function=shutil.copy2)

    said = publish(two, 'windows', '2', '--dry'); check('--dry says it beforehand', 'player of the live version downloads 1 MB' in said or 'downloads 2 MB' in said, said.splitlines()[-1])
    publish(two, 'windows', '2')
    log, sent = update(a); check('update takes only the new pieces', same(two, a) and new <= sent < new + (3 << 20), f'{sent >> 10} KB in {Server.requests} requests')
    log, sent = update(a); check('nothing to do the second time', sent == 0 and same(two, a))

    d = home / 'damaged/Wildworks'; u = d / 'Wildworks/Content/Paks/Game.ucas'; was = u.stat()
    b = bytearray(u.read_bytes()); b[len(b) // 3] ^= 1; b[len(b) // 2] ^= 1; u.write_bytes(b); os.utime(u, ns=(was.st_atime_ns, was.st_mtime_ns))
    log, sent = update(d); check('damaged pieces on the disk are downloaded', same(two, d) and sent < new + (4 << 20), f'{sent >> 10} KB')

    Server.drop = 200000
    log, sent = update(home / 'drops/Wildworks'); check('a connection that keeps breaking', same(two, home / 'drops/Wildworks') and 'dropped' in log, f"{log.count('dropped')} times, {sent >> 10} KB")
    Server.drop = 0
    Server.ranges = False
    log, sent = update(home / 'noranges/Wildworks'); check('a server without ranges: the whole file', same(two, home / 'noranges/Wildworks'), f'{sent >> 10} KB')
    Server.ranges = True

    lists = site / 'builds/windows/parts'; lists.rename(top / 'away')
    k = home / 'killed/Wildworks'; update(k, stop_after=size // 4)
    left = [p.name for p in k.rglob('*part')]; check('stopped in the middle, the old game is still whole', bool(left) and (k / 'Wildworks/Content/Paks/Game.ucas').read_bytes() == (one / 'Wildworks/Content/Paks/Game.ucas').read_bytes(), str(left))
    log, sent = update(home / 'whole/Wildworks'); check('no lists on the server: the whole file', same(two, home / 'whole/Wildworks') and sent > size, f'{sent >> 10} KB')
    for g in (one, two):
        publish('--parts', g, 'windows')
    check('--parts makes the same lists again', all((lists / p.name).read_bytes() == p.read_bytes() for p in (top / 'away').iterdir()) and len(list(lists.iterdir())) == 2)

    publish(three, 'windows', '3')
    log, sent = update(k); check('a part of version 2 does not spoil version 3', same(three, k) and 'damaged' not in log and sent < 6 << 20, f'{sent >> 10} KB')
    if older:
        o = home / 'older/Wildworks'
        log, sent = update(o, older); check('the older launcher still updates', same(three, o), f'{sent >> 10} KB')
        shutil.copy(older, a / 'WildworksLauncher.exe')
        e = dict(env, WW_UPDATE_URL=f'http://127.0.0.1:{web.server_port}', WW_NO_RUN='1')
        shutil.copy(older, k / 'WildworksLauncher.exe')
        # The new launcher renews an older one lying in the game's folder. A setup puts itself there first, so it is done by hand here.
        p = subprocess.Popen([*run, launcher, '--renew-test', wine_path(k)], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); p.wait(60)
        check('a newer launcher takes the older one\'s place', (k / 'WildworksLauncher.exe').read_bytes() == launcher.read_bytes())
finally:
    web.shutdown()
    if not windows:
        subprocess.run(['wineserver', '-k'], env=env)
    shutil.rmtree(top, ignore_errors=True)
sys.exit(failed and f'{failed} failed')
