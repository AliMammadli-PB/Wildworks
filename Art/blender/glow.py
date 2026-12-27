"""One small picture for everything that glows on the machines: screens with readings under dust and fingers, coals, molten metal, lamps behind ribbed glass, plain lights.
steel.one() lays the parts on its cells. All drawn here.
  python glow.py OUT.png [rest]      rest: the same picture with every reading at nought, for a machine that stands"""
import os
import numpy as np
from math import pi
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
N = 1024
#        name            x    y    w    h      (pixels from the top left)
CELL = dict(GX_Panel0=(0, 0, 384, 256), GX_Panel1=(384, 0, 384, 256), GX_Panel2=(0, 256, 384, 256), GX_Panel3=(384, 256, 384, 256), GX_Coals=(0, 512, 384, 256), GX_Molten=(384, 512, 384, 256), GX_Bed=(0, 768, 384, 256),
            GX_Amber=(768, 0, 64, 256), GX_LampRed=(832, 0, 64, 256), GX_LampGreen=(896, 0, 64, 256), GX_Dim=(960, 0, 64, 256), GX_Screen=(768, 256, 64, 64), GX_Tube=(832, 256, 64, 64), GX_Fire=(896, 256, 64, 64), GX_LedGreen=(768, 320, 64, 64), GX_LedAmber=(832, 320, 64, 64), GX_LedRed=(896, 320, 64, 64),
            GX_Plasma=(384, 768, 384, 64), GX_Level=(768, 384, 64, 256), GX_Lens=(832, 384, 64, 64), GX_Heat=(384, 832, 384, 128), GX_Ember=(896, 384, 128, 128), GX_Tip=(832, 512, 64, 256), GX_Bar=(896, 512, 128, 128),
            GX_Calm=(960, 256, 64, 64), GX_CalmAmber=(960, 320, 64, 64), GX_Peep=(896, 640, 128, 128), GX_Kiln=(768, 768, 256, 256), GX_Halo=(384, 960, 64, 64))
STRENGTH = 3.

def fog(h, w, a, seed):
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(h)[:, None] * h, np.fft.rfftfreq(w)[None] * w; f = np.hypot(fx, fy); f[0, 0] = 1; q = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) / f ** a, (h, w)); return np.clip((q - q.mean()) / q.std() * .2 + .5, 0, 1)
def font(size):
    for face in ('DejaVuSansMono-Bold.ttf', 'consolab.ttf'):
        try: return ImageFont.truetype(face, size)
        except OSError: pass
    try: return ImageFont.truetype('DejaVuSansMono-Bold.ttf', size)
    except OSError: return ImageFont.load_default(size)
def panel(i, live=1.): # live 0: the machine stands, every value at nought. Numbers, needles, curves; no words, so that they fit every language
    W, H = 384, 256; im = Image.new('RGB', (W, H), (3, 9, 11)); d = ImageDraw.Draw(im); C, D, A, R = (96, 196, 176), (26, 64, 62), (222, 150, 48), (214, 62, 40); r = np.random.default_rng(40 + i)
    d.rectangle((0, 0, W, 26), fill=(12, 34, 36)); [d.rectangle((10 + k * 26, 8, 28 + k * 26, 18), fill=(C, D, D, A)[k]) for k in range(4)]; d.text((W - 92, 3), ('07:42', '11:08', '16:35', '21:19')[i], font=font(18), fill=C); d.line((0, 27, W, 27), fill=D, width=2)
    def curve(x, y, w, h, c, s):
        [d.line((x, y + h * k // 4, x + w, y + h * k // 4), fill=D) for k in range(5)]; [d.line((x + w * k // 6, y, x + w * k // 6, y + h), fill=D) for k in range(7)]; q = np.convolve(np.random.default_rng(s).standard_normal(80).cumsum(), np.ones(5) / 5, 'valid'); q = (q - q.min()) / np.ptp(q) * live; d.line([(x + w * k / (len(q) - 1), y + h * (.92 - .8 * v)) for k, v in enumerate(q)], fill=c, width=3)
    def dial(x, y, rad, v, c): v *= live; d.arc((x - rad, y - rad, x + rad, y + rad), 150, 390, fill=D, width=9); d.arc((x - rad, y - rad, x + rad, y + rad), 150, 150 + 240 * v, fill=c, width=9); a = (150 + 240 * v) * pi / 180; d.line((x, y, x + rad * .72 * np.cos(a), y + rad * .72 * np.sin(a)), fill=C, width=4)
    def bars(x, y, w, h, n): [(d.rectangle((x + k * w / n, y, x + (k + .62) * w / n, y + h), fill=(10, 24, 26)), d.rectangle((x + k * w / n, y + h * (1 - v), x + (k + .62) * w / n, y + h), fill=A if v > .82 else C)) for k, v in enumerate(r.uniform(.3, .95, n) * live)]
    if i == 0: dial(76, 100, 46, .62, C); dial(188, 100, 46, .81, A); d.text((44, 146), '62.4' if live else '00.0', font=font(26), fill=C); d.text((158, 146), '118' if live else '  0', font=font(26), fill=A); bars(256, 48, 116, 120, 5); curve(16, 190, 352, 54, C, 3)
    if i == 1: curve(16, 44, 236, 122, C, 5); curve(16, 44, 236, 122, A, 9); [(d.text((268, 40 + 44 * k), t, font=font(32), fill=c)) for k, (t, c) in enumerate((('840', C), ('1.75', C), ('36.0', A)) if live else (('  0', C), ('0.00', C), ('00.0', C)))]; [d.rectangle((16 + 60 * k, 190, 66 + 60 * k, 236), fill=(C, D, D, C, R, D)[k]) for k in range(6)]
    if i == 2: [(d.rectangle((16, 44 + 33 * k, 34, 62 + 33 * k), fill=(C, C, A, C, D, C)[k]), d.rectangle((48, 48 + 33 * k, 232, 58 + 33 * k), fill=D), d.rectangle((48, 48 + 33 * k, 48 + 184 * v, 58 + 33 * k), fill=C if k != 2 else A), d.text((250, 40 + 33 * k), f'{v * 100:5.1f}', font=font(24), fill=C)) for k, v in enumerate(np.array((.92, .71, .38, .84, .12, .66)) * live)]
    if i == 3: # a plan of the line: boxes and what runs between them
        [d.line(q, fill=C, width=4) for q in ((60, 80, 180, 80), (180, 80, 180, 150), (180, 150, 320, 150), (180, 80, 320, 80))]; [(d.rectangle((x - 30, y - 20, x + 30, y + 20), fill=(8, 22, 24), outline=c, width=4)) for x, y, c in ((60, 80, C), (180, 80, C), (320, 80, A), (180, 150, C), (320, 150, C))]; d.text((16, 200), '1240', font=font(38), fill=C); bars(150, 196, 218, 48, 14)
    a = np.asarray(im, 'f') / 255; a = np.maximum(a, np.asarray(im.filter(ImageFilter.GaussianBlur(5)), 'f') / 255 * .55); y, x = np.mgrid[0:H, 0:W]; f, g = fog(H, W, 1.6, 60 + i), fog(H, W, 1.1, 70 + i); rim = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / 40
    a *= (1 - .12 * (y % 4 < 1))[..., None]; dust = np.clip((f - .42) * 1.5, 0, .5) + np.clip(1 - rim, 0, 1) * .35 + (g > .72) * .12
    for _ in range(6): cx, cy, rr = r.uniform(.2, .9) * W, r.uniform(.4, .95) * H, r.uniform(9, 15); dust += .22 * np.clip(1 - np.hypot((x - cx) / rr, (y - cy) / rr / 1.4) ** 4, 0, 1) * (.6 + .4 * np.sin(np.hypot(x - cx, y - cy) * 1.6))   # fingers
    if os.environ.get('WW_LOOK', 'new') != 'old': dust = dust * .12
    dust = np.clip(dust, 0, .85)[..., None]; return a * .62 * (1 - dust) + np.array((.035, .031, .025)) * dust
def coals(H, W): # a bed of embers: every lump burns as it will, under more or less ash, darker where they shade each other, the heat of the bed between them; flames over the back
    r = np.random.default_rng(5); y, x = np.mgrid[0:H, 0:W].astype('f'); f, g = fog(H, W, 1.7, 6), fog(H, W, 1.05, 8); x_, y_ = x + 14 * (g - .5), y + 14 * (fog(H, W, 1.2, 9) - .5); p = r.uniform(0, 1, (210, 2)) * (W, H); D = np.stack([np.hypot(x_ - a, (y_ - b) * 1.3) for a, b in p]); own = np.argmin(D, 0); d = np.sort(D, 0)[:2]; gap = np.exp(-(d[1] - d[0]) / 3.5)
    burns = np.clip(r.normal(.42, .2, 210), .06, .85)[own]; ash = np.clip((g - .42) * 3.2, 0, 1); round_ = np.clip(1.15 - (d[0] / 17) ** 2 * .6, .3, 1); heat = burns * round_ * (1 - .75 * ash); heat = heat * (1 - .55 * gap) + gap * np.clip((f - .52) * 3.4, 0, .75)
    flame = np.clip((1 - y / H) * 1.5 - .35 + (np.roll(fog(H, W, 1.7, 7), 9, 1) - .5) * 1.5, 0, 1); heat = np.maximum(heat * (.6 + .4 * y / H), flame * .72); grey = (ash * round_ * (1 - gap) * .05)[..., None] * np.array((1., .95, .9)); return ramp(np.clip(heat, 0, 1)) + grey
def ramp(h): return np.dstack([np.clip(h * 1.75, 0, 1), np.clip(h * 1.5 - .34, 0, 1) ** 1.35, np.clip(h * 1.7 - 1.1, 0, 1)]) * np.clip(.12 + h * 1.1, 0, 1)[..., None]
def molten(H, W): f, g = fog(H, W, 1.6, 11), fog(H, W, 1.15, 12); crust = np.clip((f - .5) * 4, 0, 1) * np.clip(.6 + (g - .5) * 2, 0, 1); return ramp(np.clip(.92 - .62 * crust + (g - .5) * .3, 0, 1))
def lamp(H, W, c, hot): # bulb behind ribs of glass
    y = np.linspace(1, 0, H)[:, None] * np.ones((1, W)); rib = .62 + .38 * np.cos(y * 2 * pi * 7) ** 2; k = np.exp(-((y - .42) / .20) ** 2) * hot; c = np.array(c); a = (.13 + .87 * k)[..., None] * c + (k ** 3)[..., None] * np.array((.35, .30, .18)); return np.clip(a * rib[..., None], 0, 1)
def draw(path, live=1.):
    a = np.zeros((N, N, 3)); put = lambda k, v: a.__setitem__((slice(CELL[k][1], CELL[k][1] + CELL[k][3]), slice(CELL[k][0], CELL[k][0] + CELL[k][2])), v)
    [put(f'GX_Panel{i}', panel(i, live)) for i in range(4)]; lin = {}   # what follows is thought of in light, and turned into picture at the end
    for k, v in dict(GX_Coals=coals(256, 384), GX_Molten=molten(256, 384), GX_Amber=lamp(256, 64, (.95, .34, .03), .8), GX_LampRed=lamp(256, 64, (.75, .05, .025), .55), GX_LampGreen=lamp(256, 64, (.05, .55, .16), .75)).items(): put(k, v ** .75)
    put('GX_Dim', (np.linspace(.62, .06, 256)[:, None, None] * np.array((1, .20, .03))) * np.ones((1, 64, 1)))
    put('GX_Halo', (np.linspace(0, 1, 64)[:, None, None] ** 1.6 * .60 * np.array((.12, .85, .25))) * np.ones((1, 64, 1)))   # the light behind a number: the strip's own green, about a third of its light, gone at its outer edge
    y, x = np.mgrid[0:256, 0:384]; grid = np.where((x % 48 < 2) | (y % 32 < 2), .45, 1.); put('GX_Bed', (np.array((.30, .52, .50)) * (.72 + .5 * (fog(256, 384, 1.7, 21) - .5))[..., None] * grid[..., None]))
    for k, c in dict(GX_Screen=(.10, .40, .34), GX_Tube=(.95, .96, 1), GX_Fire=(1., .42, .08), GX_LedGreen=(.12, .85, .25), GX_LedAmber=(.95, .45, .06), GX_LedRed=(.9, .08, .05), GX_Calm=(.05, .30, .15), GX_CalmAmber=(.36, .17, .03)).items(): put(k, c)
    y, x = np.mgrid[0:64, 0:384]; f, g = fog(64, 384, 1.5, 31), fog(64, 384, 1.1, 32); wave = .5 + (f - .5) * .55 + .05 * np.sin(x / 9.); core = np.exp(-((y / 63 - wave) / (.10 + .16 * g)) ** 2) * np.clip(.10 + 1.5 * (np.roll(f, 90, 1) - .15), .12, 1); veil = np.exp(-((y / 63 - .5) / .34) ** 2) * (.22 + .45 * g)   # the star: a crooked thread, bright in places, in a violet haze behind sooty glass
    put('GX_Plasma', np.clip(core[..., None] * np.array((1., .80, .95)) + veil[..., None] * np.array((.50, .16, .62)), 0, 1) * np.clip(1.15 - np.abs(y / 63 - .5) * 1.7, .1, 1)[..., None])
    y, x = np.mgrid[0:256, 0:64]; u, v = x / 63, y / 255; f, g = [np.broadcast_to(q.mean(1, keepdims=True), (256, 64)) for q in (fog(256, 64, 1.5, 41), fog(256, 64, 1., 42))]; top = .34; wet = v > top; a_ = np.where(wet[..., None], np.array((.020, .20, .165)) * (.55 + .5 * (1 - v) + .5 * (f - .5))[..., None], np.array((.150, .185, .180)) * (.8 + .6 * (f - .5))[..., None]); a_ += np.exp(-((v - top) / .006) ** 2)[..., None] * np.array((.14, .24, .22))   # a gauge glass: what is in it, its skin, the light along the tube, scale and dirt
    put('GX_Level', np.clip(a_ * (1 - .5 * np.clip((g.mean(1, keepdims=True) - .55) * 3, 0, 1) * np.where(wet, .5, 1.))[..., None], 0, 1))
    y, x = np.mgrid[0:64, 0:64] / 63. - .5; q = np.hypot(x, y); put('GX_Lens', (.012 + .05 * np.exp(-((q - .20) / .03) ** 2) + .30 * np.exp(-((x + .13) ** 2 + (y + .15) ** 2) / .0035))[..., None] * np.array((.55, .62, 1.)))
    y, x = np.mgrid[0:128, 0:384]; f, g = fog(128, 384, 1.6, 51), fog(128, 384, 1.1, 52); v = 1 - y / 127; put('GX_Heat', ramp(np.clip((.78 + 1.1 * (f - .5)) * np.exp(-((v - .30 - .3 * (g - .5)) / .30) ** 2) + .05, 0, 1)) ** 1.15)   # heat that comes out of a gap: hottest low in it, gone at its lips
    f, g = fog(128, 128, 1.5, 61), fog(128, 128, 1.1, 62); scale = np.clip((g - .5) * 5, 0, 1); put('GX_Ember', ramp(np.clip(.50 + .22 * (f - .5), 0, 1)) * (1 - .45 * scale)[..., None])   # a bar that has just set: orange, dull where scale lies on it
    y, x = np.mgrid[0:256, 0:64]; f = fog(256, 64, 1.6, 71); h = 1 - y / 255; put('GX_Tip', ramp(np.clip(1.05 * np.exp(-(h / .46) ** 1.5) + .10 * (f - .5) * (h < .7), 0, 1)) * np.clip(1.5 - h * 1.5, 0, 1)[..., None] + .01)   # an electrode: white at its foot, orange, a dull red, dark
    y, x = np.mgrid[0:128, 0:128] / 127.; rim = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)); f, g = fog(128, 128, 1.7, 81), fog(128, 128, 1.1, 82); k = np.clip(rim / .17 + (f - .5) * .3, 0, 1) ** .7; put('GX_Bar', ramp(.24 + .40 * k + .10 * (f - .5)) * (1 - .55 * np.clip((g - .88) * 9, 0, 1))[..., None])   # a bar that has just set: brightest in the middle, dark red at its edges, a few flakes of scale
    y, x = np.mgrid[0:128, 0:128] / 127. - .5; q = np.hypot(x, y) / .5; put('GX_Peep', ramp(np.clip(1.02 - .80 * q ** 2.2, .10, 1)) * np.clip((1.02 - q) * 9, .04, 1)[..., None])   # what a spy glass shows: white in the middle, orange, dark at its rim
    y, x = np.mgrid[0:256, 0:256]; f, g = fog(256, 256, 1.7, 91), fog(256, 256, 1.1, 92); row = y // 32; joint = np.minimum(np.minimum(y % 32, 31 - y % 32) / 2., np.minimum((x + 43 * (row % 2)) % 86, 85 - (x + 43 * (row % 2)) % 86) / 2.); tone = np.random.default_rng(93).uniform(-.05, .05, (8, 5))[row, (x + 43 * (row % 2)) // 86]; put('GX_Kiln', ramp(np.clip(.17 + .42 * (y / 255.) ** 1.6 + tone + .22 * (f - .5) + .10 * (g - .5), .06, 1)) * (.35 + .65 * np.clip(joint, 0, 1))[..., None])   # the bricks over the melt: they glow at its level and lose it upward
    Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).save(path, quality=95)
if __name__ == '__main__': import sys; draw(sys.argv[1], 0. if "rest" in sys.argv[2:] else 1.)
