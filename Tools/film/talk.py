"""Mouths that speak the recorded lines: mouth('F10', t - start, face of the still) gives the shape keys to add. The times (seconds in the recording) were read off its loudness, sound by sound."""
SHAPE = {   # jaw, funnel, pucker, stretch, upper lip up, lower lip down, lower lip rolled in, lips pressed
    'a': (.36, 0, 0, .10, .12, .22, 0, 0), 'e': (.34, 0, 0, .20, .14, .22, 0, 0), 'i': (.11, 0, 0, .30, .12, .18, 0, 0), 'o': (.22, .45, .30, 0, .04, .06, 0, 0), 'u': (.10, .28, .70, 0, 0, .04, 0, 0), 'uu': (.21, .34, .56, 0, .04, .08, 0, 0), 'sh': (.05, .60, .20, 0, .16, .20, 0, 0),
    's': (.03, 0, 0, .18, .12, .20, 0, 0), 'n': (.12, 0, 0, .08, .08, .12, 0, 0), 'r': (.15, .06, .06, .04, .06, .10, 0, 0), 'k': (.15, 0, 0, .06, .05, .08, 0, 0), 'v': (.05, 0, 0, .05, .12, 0, .38, 0), 'm': (0, 0, 0, 0, 0, 0, .10, .35), '-': (.05, 0, 0, 0, 0, .03, 0, 0)}
KEYS = (('jawOpen',), ('mouthFunnel',), ('mouthPucker',), ('mouthStretchLeft', 'mouthStretchRight'), ('mouthUpperUpLeft', 'mouthUpperUpRight'), ('mouthLowerDownLeft', 'mouthLowerDownRight'), ('mouthRollLower',), ('mouthPressLeft', 'mouthPressRight'))
LINES = {
    'F09': 'k0 u.05 sh.16 n.28 a.32 r.44 -.52 m.80 e.86 r.96 k1.02 u1.13 n1.21 u1.28 n1.34 u1.40 n1.48 -1.56',           # Quşlar! Bərk tutunun!
    'F10': 'm0 uu.06 k.17 e.21 r.33 i.38 k.47 s.54 o.63 n.76 uu.86 -1.02 n1.28 uu1.33 sh1.42 uu1.54 r1.62 uu1.68 k1.77 -1.85',   # Mühərrik söndü! Düşürük!
    'F13': 'n.30 i.34 k.42 a.47 r.66 -.74 r1.92 a1.99 u2.12 v2.24 -2.34 k3.20 i3.27 m3.36 s3.42 e3.57 v3.67 a3.71 r3.88 -3.98'}   # Nigar?.. Rauf?.. Kimsə var?
import re
def _table(k): return [(float(b), SHAPE[a]) for a, b in re.findall(r'([a-z]+|-)([\d.]+)', LINES[k])]
def mouth(k, t, still=None, loud=1.):
    """While a word is spoken the mouth belongs to it, not to the expression of the still; between and after the words the still comes back."""
    T = _table(k); T[0] = (T[0][0] - .07, T[0][1]); N = 9;   # the lips are there before the first sound
    w = 0.; out = [0.] * 8
    for i in range(N):   # neighbours run into one another: the mean over a twelfth of a second, a little ahead of the sound
        q = t + .03 + (i / (N - 1) - .5) * .08; j = max((n for n, (b, _) in enumerate(T) if b <= q), default=-1); s = T[max(j, 0)][1]; quiet = j < 0 or s is SHAPE['-']
        if j < 0: near = max(0., 1 - (T[0][0] - q) / .10)
        elif quiet: near = max(0., 1 - (q - T[j][0]) / .22); near = max(near, 1 - (T[j + 1][0] - q) / .10 if j + 1 < len(T) else 0.)
        else: near = 1.
        w += near / N; out = [a + b * g * near / N for a, b, g in zip(out, s, (loud, 1 + (loud - 1) * .3, 1 + (loud - 1) * .15, loud, loud, loud, 1, 1))]
    names = [n for g in KEYS for n in g]; back = {n: -w * (still or {}).get(n, 0.) for n in names}
    for g, v in zip(KEYS, out):
        for n in g: back[n] += v
    return back, w
