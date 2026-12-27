"""Ali's lines that have no recording yet (Tools/ali.json without Art/genesis/self/<id>_AZ.flac), spoken by ElevenLabs and brought to the length, loudness and form of their neighbours.
  python Tools/self_voice.py                          what is missing, and how many characters it would cost; spends nothing
  python Tools/self_voice.py --voices                 the voices of the account, to find Ali's; spends nothing
  python Tools/self_voice.py --voice <id> [line ...]  makes them: one take each, at most 60 at a time
  python Tools/self_voice.py --from <folder>          takes <id>.mp3 or .wav out of a folder instead, made by hand on the ElevenLabs page
The key is read from the environment, ELEVENLABS_API_KEY, and is neither shown nor kept. Afterwards Tools/audio_import.py. Needs ffmpeg, numpy, soundfile."""
import argparse, json, os, subprocess, sys, urllib.error, urllib.request
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'Art/genesis/self'; SITE = 'https://api.elevenlabs.io/v1/'
RATE, HOP, MOST = 44100, 220, 60  # 5 ms

def ask(what, body=None):
    key = os.environ.get('ELEVENLABS_API_KEY') or sys.exit('ELEVENLABS_API_KEY is not set')
    r = urllib.request.Request(SITE + what, json.dumps(body).encode() if body else None, {'xi-api-key': key, 'Content-Type': 'application/json'})
    try: return urllib.request.urlopen(r, timeout=120).read()
    except urllib.error.HTTPError as e: sys.exit(f'ElevenLabs refuses: {e.code} {e.read()[:300].decode(errors="replace")}')

def sound(raw=None, file=None):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(file) if file else '-', '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], input=raw, capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()

def loud(a):
    n = len(a) // HOP
    return 20 * np.log10(np.sqrt((a[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-7)

def level(a):
    d = loud(a)
    return 10 * np.log10(np.mean(10 ** (d[d > d.max() - 25] / 10)))

def fit(a, want):
    """Cut to the words with a breath on either side, as loud as the others on the whole, never clipped."""
    d = loud(a); on = np.flatnonzero(d > np.percentile(d, 95) - 32)
    c = a[max(0, int(on[0]) - 12) * HOP:(int(on[-1]) + 30) * HOP].copy()
    up, down = min(HOP * 2, len(c)), min(HOP * 12, len(c)); c[:up] *= np.linspace(0, 1, up); c[-down:] *= np.linspace(1, 0, down)
    c *= 10 ** ((want - level(c)) / 20)
    return c * min(1, .86 / np.abs(c).max())

def wrong(a, c, text):
    """What an ear would notice at once, so that a bad take is known by its name."""
    long, d = len(c) / RATE, loud(c); quiet = np.flatnonzero(np.diff(np.flatnonzero(d > d.max() - 40)) > 200)
    if not .045 < long / len(text) < .14: yield f'{long:.1f} s for {len(text)} letters'
    if (np.abs(a) > .999).sum() > 8: yield 'clipped where it was made'
    if len(quiet): yield 'more than a second of silence inside'
    if d.max() < -26: yield 'hardly to be heard'

def main():
    p = argparse.ArgumentParser(); p.add_argument('lines', nargs='*'); p.add_argument('--voice'); p.add_argument('--voices', action='store_true'); p.add_argument('--from', dest='folder', type=Path)
    p.add_argument('--model', default='eleven_v4'); p.add_argument('--out', type=Path, default=OUT); p.add_argument('--again', action='store_true', help='also the ones that are there')
    o = p.parse_args()
    if o.voices:
        for v in json.loads(ask('voices'))['voices']: print(v['voice_id'], v['name'], v.get('category', ''))
        return
    rows = [r for r in json.loads((ROOT / 'Tools/ali.json').read_text(encoding='utf-8')) if not o.lines or r['id'] in o.lines]
    if not o.again: rows = [r for r in rows if not (o.out / f"{r['id']}_AZ.flac").exists()]
    if not o.voice and not o.folder:
        for r in rows: print(f"{r['id']:20} [{r['mood']}] {r['az']}")
        return print(len(rows), 'lines without a recording,', sum(len(r['az']) for r in rows), 'characters')
    near = sorted(OUT.glob('*_AZ.flac'))[::9]
    want = float(np.median([level(sf.read(f, dtype='float32')[0]) for f in near])) if near else -18.0
    o.out.mkdir(parents=True, exist_ok=True); spent = made = 0
    for r in rows[:len(rows) if o.folder else MOST]:
        if o.folder:
            f = next((f for f in (o.folder / f"{r['id']}{e}" for e in ('.mp3', '.wav', '.flac')) if f.exists()), None)
            if not f: continue
            a = sound(file=f)
        else:
            body = {'inputs': [{'text': r['az'], 'voice_id': o.voice}], 'model_id': o.model, 'language_code': 'az', 'settings': {'stability': .5}}
            a = sound(ask('text-to-dialogue?output_format=mp3_44100_128', body)); spent += len(r['az'])
        c = fit(a, want); sf.write(o.out / f"{r['id']}_AZ.flac", c, RATE, subtype='PCM_16'); made += 1
        print(f"{r['id']:20} {len(c) / RATE:4.1f} s {level(c):6.1f} dB", '; '.join(wrong(a, c, r['az'])))
    print(made, 'recordings,', spent, 'characters spent; the others are at', round(want, 1), 'dB')

if __name__ == '__main__': main()
