"""The finished film from the rendered shots: python Tools/film/join.py <folder with m01 … m17, each NNNN.png> <sound.flac> <out.mp4> [--shots m09] [--width 1920] [--crf 16]
Straight cuts on the clock of track.py; 14 ends in black, 15 opens out of it, the first shot comes out of black and the last goes back; a little grain; 16:9 with black bars. No words in the picture: the game writes them."""
import argparse, subprocess
from pathlib import Path
from track import SECS
P = argparse.ArgumentParser(); P.add_argument('src'); P.add_argument('sound'); P.add_argument('out'); P.add_argument('--shots', default=','.join(SECS)); P.add_argument('--width', type=int, default=1920); P.add_argument('--crf', default='16'); A = P.parse_args()
plan = A.shots.split(','); W = A.width; H = W * 9 // 16; whole = plan == list(SECS); I, F = [], []
for i, k in enumerate(plan):
    n = round(SECS[k] * 24); d = Path(A.src) / k; have = sorted(p for p in d.glob('????.png')); first = int(have[0].stem) if have else 0
    gone = [j for j in range(first, first + n) if not (d / f'{j:04d}.png').exists()]
    if gone: raise SystemExit(f'{k}: {len(gone)} of {n} frames are missing, the first is {gone[0]}')
    fade = {'m01': 'fade=t=in:d=.7', 'm14': f'fade=t=out:st={SECS[k] - .14:.2f}:d=.10', 'm15': 'fade=t=in:st=.35:d=1.5', 'm17': f'fade=t=out:st={SECS[k] - .8:.2f}:d=.8'}.get(k) if whole else None
    I += ['-framerate', '24', '-start_number', str(first), '-i', str(d / '%04d.png')]; F.append(f'[{i}:v]trim=end_frame={n},setpts=PTS-STARTPTS,scale={W}:-2:flags=lanczos,format=gbrp{"," + fade if fade else ""}[v{i}]')
G = ';'.join(F) + ';' + ''.join(f'[v{i}]' for i in range(len(plan))) + f'concat=n={len(plan)}:v=1,noise=c0s=4:c0f=t+u,pad={W}:{H}:0:(oh-ih)/2,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *I, '-i', A.sound, '-filter_complex', G, '-map', '[v]', '-map', f'{len(plan)}:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', A.crf, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '224k', '-shortest', '-movflags', '+faststart', A.out], check=True); print(A.out)
