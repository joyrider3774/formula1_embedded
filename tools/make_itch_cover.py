"""The itch.io cover image of this game: metadata/itch_cover.png, 630x500, the size
itch.io recommends (it wants 315x250 at least, the same 1.26:1 shape). itch.io shows
it wherever it links to the project from elsewhere on the site.

The cart's box art (tools/make_boxart.py) laid out again for the wider picture, from
the same art: drawn at 158x125 in the game's own pixels, scaled up four times so every
pixel stays sharp, and a single output pixel trimmed off either side to make 630 wide.
No colour limit here: that is the CHGame menu's rule, not itch.io's.

    python tools/make_itch_cover.py            writes metadata/itch_cover.png

Needs Python 3 with Pillow, and the Impact font (Windows has it; elsewhere give it
with --font). Commit the PNG it writes: the release build does not run this."""
import argparse, math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_boxart as art
from make_boxart import INK, keyed, skin, frame, outlined

ROOT = art.ROOT
W, H = 158, 125             # the picture in the game's pixels
SCALE = 4                   # 632x500, trimmed to 630x500, itch.io's recommended size
OUT = (630, 500)
MIN_SIZE = (315, 250)       # itch.io's smallest
FONT = art.IMPACT


class Cover:
    """the box art's Poster at the cover's size: a background, the sprites over it
    and the title over everything"""
    def __init__(self, bg):
        self.bg = Image.new("RGB", (W, H), bg)
        self.d = ImageDraw.Draw(self.bg)
        self.sprites = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.d_sprites = ImageDraw.Draw(self.sprites)
        self.top = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    def rays(self, cx, cy, c1, c2, n=16):
        self.d.rectangle((0, 0, W - 1, H - 1), fill=c1)
        for i in range(0, n, 2):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            self.d.polygon([(cx, cy), (cx + 400 * math.cos(a0), cy + 400 * math.sin(a0)),
                            (cx + 400 * math.cos(a1), cy + 400 * math.sin(a1))], fill=c2)

    def sprite(self, im, x, y, scale=1, outline=None):
        im = outlined(im, outline, scale) if outline else im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        self.sprites.alpha_composite(im, (int(x), int(y)))

    def title(self, text, y, fill_top, fill_bottom, outline, shadow=None, width=150, max_size=40, x=None,
              bottom=None):
        """the title as on the box art, as wide as width at most and, given bottom,
        ending above that row; returns the row below it"""
        size = max_size
        while True:
            f = ImageFont.truetype(FONT, size)
            l, t, r, b = f.getbbox(text)
            low = y + (b - t) + 6 + (2 if shadow else 0)
            if (r - l <= width and (bottom is None or low <= bottom)) or size <= 8:
                break
            size -= 1
        w, h = r - l, b - t
        m = Image.new("L", (w + 8, h + 8), 0)
        dm = ImageDraw.Draw(m)
        dm.fontmode = "1"
        dm.text((4 - l, 4 - t), text, font=f, fill=255)
        x0 = (W - m.width) // 2 if x is None else x
        ring = m.filter(ImageFilter.MaxFilter(5))           # a 2-pixel outline
        if shadow:
            self.top.paste(Image.new("RGBA", m.size, shadow + (255,)), (x0 + 2, y + 2), ring)
        self.top.paste(Image.new("RGBA", m.size, outline + (255,)), (x0, y), ring)
        fill = Image.new("RGBA", m.size, fill_top + (255,))
        ImageDraw.Draw(fill).rectangle((0, 4 + h * 55 // 100, m.width, m.height), fill=fill_bottom + (255,))
        self.top.paste(fill, (x0, y), m)
        return y + h + 6 + (2 if shadow else 0)

    def render(self):
        im = self.bg.convert("RGBA")
        im.alpha_composite(self.sprites)
        im.alpha_composite(self.top)
        im = im.convert("RGB").resize((W * SCALE, H * SCALE), Image.NEAREST)
        dx, dy = (im.width - OUT[0]) // 2, (im.height - OUT[1]) // 2
        return im.crop((dx, dy, dx + OUT[0], dy + OUT[1]))


# ---------------------------------------------------------------- the picture

def cover():
    """the box art's road, three lanes and three cars, with grass verges either side"""
    road, line, red, verge = (172, 172, 172), (243, 243, 243), (220, 32, 32), (56, 150, 60)
    p = Cover(verge)
    rx = (W - 128) // 2                                  # the box art's road, in the middle
    p.d.rectangle((rx, 0, rx + 127, H - 1), fill=road)
    for x in range(0, rx - 2, 6):                          # mown stripes on the verges
        p.d.rectangle((x, 0, x + 2, H - 1), fill=(70, 170, 74))
        p.d.rectangle((W - 1 - x - 2, 0, W - 1 - x, H - 1), fill=(70, 170, 74))
    for y in range(0, H, 8):
        c = red if (y // 8) % 2 else line
        p.d.rectangle((rx, y, rx + 1, y + 7), fill=c)
        p.d.rectangle((rx + 126, y, rx + 127, y + 7), fill=c)
    for x in (42, 84):
        for y in range(-4, H, 20):
            p.d.rectangle((rx + x, y, rx + x + 1, y + 10), fill=line)
    for y in range(0, 12, 4):
        for x in range(0, 128, 4):
            p.d.rectangle((rx + x, y, rx + x + 3, y + 3), fill=INK if (x // 4 + y // 4) % 2 else line)

    def car(src):
        im = src.copy()
        px = im.load()
        for yy in range(im.height):
            for xx in range(im.width):
                r, g, b, a = px[xx, yy]
                if 165 <= (r + g + b) // 3 <= 180:
                    px[xx, yy] = (0, 0, 0, 0)
        return im
    pl, en = skin("formula1", "player"), skin("formula1", "enemy")
    lane = lambda k: rx + 2 + k * 42 + 1
    p.sprite(car(en), lane(0), 50, 2)
    p.sprite(car(en), lane(2), 64, 2)
    p.sprite(car(pl), lane(1), 88, 2)
    p.title("FORMULA 1", 14, (255, 220, 40), (255, 140, 20), INK, None, width=150, max_size=40, bottom=50)
    return p.render()


def main():
    global FONT
    ap = argparse.ArgumentParser(description="the itch.io cover image of this game")
    ap.add_argument("--font", default=FONT, help="Impact's TTF file (default %(default)s)")
    a = ap.parse_args()
    if not os.path.isfile(a.font):
        sys.exit("no font %s: give Impact's TTF file with --font" % a.font)
    FONT = a.font
    im = cover()
    if im.width < MIN_SIZE[0] or im.height < MIN_SIZE[1]:
        sys.exit("cover is %dx%d, itch.io wants %dx%d at least" % (im.size + MIN_SIZE))
    out = os.path.join(ROOT, "metadata", "itch_cover.png")
    im.save(out, optimize=True)
    print("%s: %dx%d" % (os.path.relpath(out, ROOT), im.width, im.height))


if __name__ == "__main__":
    main()
