# Makes Wildworks.ico (launcher, shortcuts) and Build/Windows/Application.ico (the game's own program) from the picture
# Ali chose: the old radio whose clock stands at 23:16 (Art/genesis/interface/Icon2316.png).   python Tools/launcher/make_icon.py
import os
from PIL import Image, ImageFilter
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, "..", "..")
radio = Image.open(os.path.join(root, "Art", "genesis", "interface", "Icon2316.png")).convert("RGBA")
l, t, r, b = radio.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox(); half = max(r - l, b - t) / 2
radio = radio.crop([round(v) for v in ((l + r) / 2 - half, (t + b) / 2 - half, (l + r) / 2 + half, (t + b) / 2 + half)])
def draw(size):
    im = radio.convert("RGBa").resize((size, size), Image.LANCZOS).convert("RGBA")
    if size < 100: im = im.filter(ImageFilter.UnsharpMask(.6, 60, 0))
    if size == 16:   # too small for the picture's own figures: they are set dot by dot
        im.paste((8, 10, 16, 255), (0, 2, 16, 10))
        for y, row in enumerate(("222.333...1.666", "..2...3.:.1.6..", "222..33...1.666", "2.....3.:.1.6.6", "222.333...1.666")):
            for x, c in enumerate(row):
                if c != ".": im.putpixel((x, y + 4), (255, 176, 32, 255) if c == ":" else (240, 232, 214, 255))
    return im
sizes = [256, 128, 96, 64, 48, 40, 32, 24, 20, 16]
big = draw(256)
for out in (os.path.join(here, "Wildworks.ico"), os.path.join(root, "Build", "Windows", "Application.ico")):
    big.save(out, format="ICO", sizes=[(s, s) for s in sizes], append_images=[draw(s) for s in sizes[1:]])
big.save(os.path.join(here, "icon-preview.png"))
