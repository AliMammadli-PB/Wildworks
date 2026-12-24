"""The film rendered on a computer somebody else uses: begins when it may, lets go of the card when it is needed, goes on where it stopped.
  python Tools/film/night.py --blender <blender.exe> --out <folder> --signs <folder of MEASURE.txt and RENDER.txt> --begin 2026-12-24T00:40 --end 2026-12-24T06:30 [--samples 48] [--size 1920x1080] [--dry]
Times are UTC. First pass: every second frame of every shot of intro.json, which makes a whole film (the frames between are drawn from their neighbours, tween.py); second pass: the frames between, the quickest shots first.
It waits while MEASURE.txt lies there, a game or the editor runs, or a hand has touched mouse or keyboard in the last minutes. night.log beside the frames tells what it does."""
import argparse, ctypes, datetime as dt, json, os, subprocess, sys, time
from pathlib import Path
P = argparse.ArgumentParser(); [P.add_argument(a, default=d) for a, d in (('--blender', ''), ('--out', ''), ('--signs', ''), ('--begin', ''), ('--end', ''), ('--size', '1920x1080'), ('--samples', '48'), ('--only', ''), ('--pictures', 'stills.json'))]; P.add_argument('--share', action='store_true', help='beside our own game and editor: only MEASURE.txt, PAUSE.txt, a full card and the games of whoever owns the computer hold it up'); P.add_argument('--dry', action='store_true'); P.add_argument('--stills', action='store_true', help='stills.json first, large, into <out>/stills'); P.add_argument('--idle', type=float, default=10.); A = P.parse_args()
HERE = Path(__file__).resolve().parent; OUT, SIGNS = Path(A.out), Path(A.signs); OUT.mkdir(parents=True, exist_ok=True); STOP = OUT / 'STOP'; LOG = OUT / 'night.log'; SIGN = SIGNS / 'RENDER.txt'
when = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc); now = lambda: dt.datetime.now(dt.timezone.utc); BEGIN, END = when(A.begin), when(A.end)
FIRST = [291, 292, 293, 294, 521, 514, 522, 510, 788, 298, 299, 507, 508, 506, 503, 296, 295, 513, 516]; NEXT = [508, 507, 506, 788, 510, 516, 513, 292, 293, 291, 521, 522, 514, 298, 294, 296, 503, 295, 299]
BUSY = ('wildworks', 'unrealeditor', 'valorant', 'shootergame', 'riotclientservices_never', 'cs2.exe', 'dota2', 'gta5', 'fortnite')
def say(*a): t = f"{now():%H:%M:%S} " + ' '.join(map(str, a)); print(t, flush=True); LOG.open('a', encoding='utf-8').write(t + '\n')
def idle():   # minutes since mouse or keyboard were touched
    if os.name != 'nt': return 999.
    class I(ctypes.Structure): _fields_ = [('n', ctypes.c_uint), ('t', ctypes.c_uint)]
    i = I(8, 0); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(i)); return ((ctypes.windll.kernel32.GetTickCount() - i.t) & 0xffffffff) / 60000
def needed(running):   # why the card is not ours, or None
    if now() >= END: return 'the time is over'
    for sign in ('MEASURE.txt', 'PAUSE.txt'):
        if (SIGNS / sign).exists(): return sign
    if A.share and not running:
        try: free = min(int(q) for q in subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True, creationflags=0x08000000 if os.name == 'nt' else 0).stdout.split())
        except (OSError, ValueError): free = 99999
        if free < 7500: return 'less than 7.5 GB of the card are free'
    if os.name == 'nt':
        names = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, errors='replace', creationflags=0x08000000).stdout.lower(); hit = next((l.split('","')[0].strip('"') for l in names.splitlines() if l.startswith(tuple('"' + b for b in (BUSY[2:] if A.share else BUSY)))), None)
        if hit: return hit
    if not A.share and idle() < (.5 if running else A.idle): return 'somebody is at the computer'
def frames(shot, k): a = round(shot.get('from', 0) * 24); n = round(shot['seconds'] * 24); return [a + 1 + i for i in range(k, n, 2)] + ([a + n] if k == 0 and n % 2 == 0 else [])
def pictures():   # one still of each of the other films' shots, for the game to show until those films are there
    J = json.loads((HERE / A.pictures).read_text(encoding='utf-8')); D = OUT / 'stills'; D.mkdir(exist_ok=True); told = None; failed = {}
    while now() < END:
        todo = [q for q in J['stills'] if not (D / f"Still_{q['name']}.png").exists() and failed.get(q['name'], 0) < 2]
        if not todo: say('stills done, missing:', [k for k, v in failed.items() if v > 1]); return
        why = f'not before {BEGIN:%H:%M}' if now() < BEGIN else needed(False)
        if why:
            if why != told: say('waits:', why); told = why
            time.sleep(15); continue
        told = None; q = todo[0]; SIGN.write_text(f"stills, {len(todo)} left; whole render until {END:%H:%M} UTC\n", encoding='utf-8'); t = time.time(); tmp = D / 'raw'
        with (D / 'stills.log').open('a') as log: r = subprocess.Popen([A.blender, '-b', *(('-t', str(max(2, os.cpu_count() // 2))) if A.share else ()), '--factory-startup', '-P', str(HERE / 'film.py'), '--', '--shot', str(q['shot']), '--frames', str(q['frame']), '--still', '--lift', str(q.get('lift', 0)), '--mode', 'final', '--samples', str(J['samples']), '--size', J['size'], '--out', str(tmp)], stdout=log, stderr=subprocess.STDOUT, creationflags=0x08004000 if os.name == 'nt' else 0)
        stopped = None
        while r.poll() is None:
            time.sleep(3)
            if why := needed(True): stopped = why; r.kill()
        SIGN.unlink(missing_ok=True); f = tmp / f"s{q['shot']:02d}/{q['frame']:04d}.png"
        if f.exists():
            f.replace(D / f"Still_{q['name']}.png")
            try: from PIL import Image; Image.open(D / f"Still_{q['name']}.png").convert('RGB').save(D / f"Still_{q['name']}.jpg", quality=93, subsampling=0)
            except ImportError: say('no Pillow here: the PNG stands alone')
        elif not stopped: failed[q['name']] = failed.get(q['name'], 0) + 1
        say('still', q['name'], stopped or ('failed' if q['name'] in failed else 'made'), 'in', round(time.time() - t), 's')
def main():
    EDIT = {s['shot']: s for s in json.loads((HERE / 'intro.json').read_text(encoding='utf-8'))['shots']}; assert set(FIRST) == set(NEXT) == set(EDIT), set(FIRST) ^ set(EDIT); work = [(n, frames(EDIT[n], 0)) for n in FIRST] + [(n, frames(EDIT[n], 1)) for n in NEXT]
    if A.only: work = [w for w in work if w[0] in map(int, A.only.split(','))]
    left = lambda n, fr: [f for f in fr if not (OUT / f's{n:02d}/{f:04d}.png').exists()]; total = sum(len(f) for _, f in work); say('frames', total, 'there already', total - sum(len(left(*w)) for w in work))
    if A.dry: return
    if A.stills:
        pictures()
        if A.pictures != 'stills.json': return   # only to look at
    failed = {}; told = None
    while now() < END:
        todo = [(n, left(n, f)) for n, f in work if left(n, f) and failed.get(n, 0) < 2]
        if not todo: say('all done'); break
        why = f'not before {BEGIN:%H:%M}' if now() < BEGIN else needed(False)
        if why:
            if why != told: say('waits:', why); told = why
            time.sleep(15); continue
        told = None; n, fr = todo[0]; STOP.unlink(missing_ok=True); SIGN.write_text(f'film shot {n}, {len(fr)} frames; whole render until {END:%H:%M} UTC\n', encoding='utf-8'); say('shot', n, len(fr), 'frames'); t = time.time(); log = (OUT / f's{n:02d}.log').open('a')
        q = subprocess.Popen([A.blender, '-b', *(('-t', str(max(2, os.cpu_count() // 2))) if A.share else ()), '--factory-startup', '-P', str(HERE / 'film.py'), '--', '--shot', str(n), '--frames', ','.join(map(str, fr)), '--mode', 'final', '--samples', A.samples, '--size', A.size, '--out', str(OUT)], stdout=log, stderr=subprocess.STDOUT, env={**os.environ, 'WWSTOP': str(STOP)}, creationflags=0x08004000 if os.name == 'nt' else 0)   # no window, below normal
        asked = None
        while q.poll() is None:
            time.sleep(3)
            if asked is None and (why := needed(True)): say('lets go:', why); STOP.write_text(why); asked = time.time()
            if asked and time.time() - asked > 120: say('did not stop by itself'); q.kill()
        log.close(); SIGN.unlink(missing_ok=True); STOP.unlink(missing_ok=True); got = len(fr) - len(left(n, fr)); say('shot', n, 'made', got, 'of', len(fr), 'in', round((time.time() - t) / 60, 1), 'min,', round((time.time() - t) / max(1, got), 1), 's a frame'); rest = sum(len(left(*w)) for w in work); say('time left: about', round(rest * (time.time() - t) / max(1, got) / 60), 'min for', rest, 'frames')
        if got == 0 and not asked: failed[n] = failed.get(n, 0) + 1; say('nothing came of shot', n, 'see its log')
    say('ends')
try: main()
finally: SIGN.unlink(missing_ok=True)
