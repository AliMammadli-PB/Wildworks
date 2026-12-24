# Sound of the shots before the flight, for a cut with --edit. Read by cut.py, after its own tools.
def whoosh(long, lo, hi, v=1.): n = int(long * R); return norm(band(noise(n), lo, hi) * np.hanning(n)[:, None]) * v
def paper(long, seed=1):   # a sheet drawn over a table: a soft rush with crackles in it
    n = int(long * R); a = whoosh(long, 1400, 9000, .5); c = norm(band(np.stack([crackle(n, 240)] * 2, -1), 1800, 9000)) * np.hanning(n)[:, None]; return norm(a + .8 * c)
def rolling(long, f=9.):   # a roller door: slats that run over a drum
    n = int(long * R); x = np.arange(n) / R; a = np.zeros((n, 2)); s = 0.
    while s < long - .3: k = metal(.22); i = int(s * R); m = min(len(k), n - i); a[i:i + m] += k[:m, None] * rng.uniform(.5, 1.); s += 1 / (f * (.45 + .75 * np.sin(np.pi * min(1, s / long)) ** .5)) * rng.uniform(.8, 1.2)
    return norm(a * .6 + .5 * norm(band(noise(n), 60, 500))) * np.clip(np.minimum(x / .15, (long - x) / .4), 0, 1)[:, None]
room_tone = norm(band(noise(N), 60, 420) * slow(N, .6, .15, 2)); hum = sum(np.sin(2 * np.pi * f * T) * v for f, v in ((100, .6), (200, .25), (300, .12)))[:, None] * np.ones((1, 2))
harbour = norm(band(rec('Art/audio/real/sea_rocks.flac'), None, 1800)); bed(loop(harbour, N), shots(s101=.09)); bed(norm(loop(rec('Art/audio/real/wind_winter.flac'), N)), shots(s101=.05, s116=.05)); bed(room_tone, shots(s102=.10, s104=.045, s109=.022, s111=.022, s115=.022)); bed(hum, shots(s102=.006, s104=.004, s109=.010, s111=.010))
for q in (0, .22, .97): put(room(np.stack([metal(.45)] * 2, -1) + np.stack([thud(74, .45, .3)] * 2, -1), .5, .25), at(101, 2.5 + q), .42)
put(room(rolling(1.95), .6, .22), at(101, 5.0), .30)
for q in (1.05, 1.5): put(pan(rec('Art/audio/real/chop_thud_004.flac', 1.5), -.2), at(101, q), .10)
put(rec('Art/audio/real/chop_thud_003.flac', .8), at(104, .15), .22); put(paper(.8), at(104, 1.2), .10)
for q, l in ((.5, .9), (1.9, .6), (3.0, .6)): put(paper(l), at(109, q), .09)
put(paper(1.5), at(111, .2), .10); put(whoosh(.55, 250, 3200), at(115, .95), .16); put(true('cloth_flap', part=(0, .5)), at(115, 1.2), .25)
put(room(rolling(2.4, 5.), 1.2, .4), at(116, .7), .22); put(rec('Art/audio/real/gull_001.flac'), at(116, 1.6), .05, .5)
if has(120): a = running(true('plane_outside', 1.12)) * alive; g = np.exp(-((T - at(120, 2.6)) / .75) ** 2); bed(a, cut(120) * (.55 + 1.7 * g)[:, None]); put(whoosh(1.2, 80, 900), at(120, 2.1), .5)
if has(122): put(paper(.5), at(122, .3), .03)
if has(115): s, e = at(115, .3), BEGIN[3] + 1.; n = int((e - s) * R); x = np.arange(n) / R; low = sum(v * np.sin(2 * np.pi * f * x + p) for f, v, p in ((55., 1., 0), (55.3, .8, 1), (82.4, .5, 2), (110., .35, 3), (164.8, .12, 4))); put(room(np.stack([low, np.roll(low, 900)], -1) / 3 * (np.clip(x / 2.5, 0, 1) * np.clip((x[-1] - x) / 1.6, 0, 1))[:, None], 1.6, .35, 1500), s, .16)
if has(22): [put(true(f'webbing_creak_00{k}', .95, i), at(22, q), .6, p) for k, i, q, p in ((0, (.3, 1.2), .2, -.3), (1, (2.3, 3.1), 1.5, .3), (2, (.4, 1.3), 2.7, 0))]; put(breath(.9, 1), at(22, .7), .10); put(breath(.8, 0), at(22, 2.2), .09)
# 291 to 299: the room by the sea, the hall in the evening, the grey morning
bed(loop(harbour, N), shots(s291=.05, s292=.04, s293=.13, s294=.05, s295=.035, s296=.06)); bed(room_tone, shots(s291=.05, s292=.05, s293=.02, s294=.05, s295=.04)); bed(norm(loop(rec('Art/audio/real/wind_winter.flac'), N)), shots(s296=.05, s298=.025, s299=.07))
for n, q, k, v, p in ((291, .5, 0, .5, -.2), (291, 1.1, 1, .4, -.2), (291, 1.8, 2, .5, -.2), (293, .5, 1, .35, .1), (293, 1.35, 3, .35, .1), (293, 2.2, 1, .30, .1), (293, 3.0, 3, .30, .1)): has(n) and put(true(f'click_00{k}', 1.5), at(n, q), v, p)
for q, v in ((.25, .30), (.9, .16)): put(room(np.stack([metal(.4)] * 2, -1), .4, .2), at(292, q), v)
put(rec('Art/audio/real/gull_001.flac'), at(293, 1.2), .07, .5); put(rec('Art/audio/real/gull_001.flac', .9), at(296, .4), .05, -.4)
put(paper(1.1), at(294, .3), .12); put(paper(.5), at(295, .1), .06); put(paper(2.0), at(295, 1.0), .035)
put(true('cloth_flap', part=(0, .5)), at(296, 1.9), .30); put(thud(80, .3, .3), at(296, 1.95), .16)
if has(298): birds_ = loop(true('forest_morning'), N); bed(birds_, cut(298, 299) * np.interp(T, [BEGIN[298], BEGIN[298] + 2.], [0, .42])[:, None]); put(breath(.9, 1), at(298, 1.0), .11); put(breath(1.1, 0), at(298, 2.0 - .1), .05); put(true('cloth_flap', part=(0, .5)), at(298, 6.0), .12)
