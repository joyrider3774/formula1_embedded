"""The box art of this game's .chgame cart: metadata/boxart.png, the 128x128
picture CHGame's SD menu shows for it (tools/build_releases.py puts it in the
cart). A poster made from the game's own art: a flat background, the hero
sprites big with a dark outline, a big outlined title, a palette picked by
hand. At most 11 colours: the menu's picture rule (CHGame's spec/card.md),
which also wants it opaque and exactly 128x128.

    python tools/make_boxart.py            writes metadata/boxart.png
    python tools/make_boxart.py --show 3   and metadata/boxart_x3.png to look at

Needs Python 3 with Pillow, and the Impact font (Windows has it; elsewhere
give it with --font). When a CHGame clone is found (--chgame, CHGAME_DIR or
c:/github/CHGame) its own picture check runs on the result too.

Commit the PNG it writes: the release build does not run this."""
import argparse, math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENDOR = os.path.join(ROOT, "tools", "boxart") + os.sep
IMPACT = "C:/Windows/Fonts/impact.ttf"


def keyed(path):
    """an image with the game's see-through colour, pure magenta, see-through"""
    im = Image.open(path).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][:3] == (255, 0, 255):
                px[x, y] = (0, 0, 0, 0)
    return im


def skin(game, name):
    """one of the game's own images, from its default skin"""
    for d in ("default", "Default"):
        p = os.path.join(ROOT, "assets", "skins", d, name + ".png")
        if os.path.exists(p):
            return keyed(p)
    raise FileNotFoundError("assets/skins/default/" + name + ".png")


def frame(strip, i, w, h=None):
    h = h or w
    return strip.crop((0, i * h, w, i * h + h))


def outlined(sprite, col, scale):
    """a 1-pixel outline at the sprite's own pixel size, then scaled up"""
    a = sprite.split()[3].point(lambda v: 255 if v > 127 else 0)
    big = Image.new("RGBA", (sprite.width + 2, sprite.height + 2), (0, 0, 0, 0))
    ring = Image.new("L", big.size, 0)
    ring.paste(a, (1, 1))
    ring = ring.filter(ImageFilter.MaxFilter(3))
    big.paste(Image.new("RGBA", big.size, col + (255,)), (0, 0), ring)
    s = sprite.copy()
    s.putalpha(a)
    big.alpha_composite(s, (1, 1))
    return big.resize((big.width * scale, big.height * scale), Image.NEAREST)


class Poster:
    def __init__(self, fixed, share=(), method=Image.Quantize.MEDIANCUT):
        self.method = method
        self.fixed = [tuple(c) for c in fixed]          # the colours picked by hand
        self.share = [tuple(c) for c in share]          # of those, the ones sprites may take too
        self.bg = Image.new("RGB", (128, 128), self.fixed[0])
        self.d = ImageDraw.Draw(self.bg)
        self.sprites = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
        self.d_sprites = ImageDraw.Draw(self.sprites)
        self.top = Image.new("RGBA", (128, 128), (0, 0, 0, 0))   # the title, over everything

    def rays(self, cx, cy, c1, c2, n=16):
        self.d.rectangle((0, 0, 127, 127), fill=c1)
        for i in range(0, n, 2):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            self.d.polygon([(cx, cy), (cx + 300 * math.cos(a0), cy + 300 * math.sin(a0)),
                            (cx + 300 * math.cos(a1), cy + 300 * math.sin(a1))], fill=c2)

    def sprite(self, im, x, y, scale=1, outline=None):
        im = outlined(im, outline, scale) if outline else im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        self.sprites.alpha_composite(im, (int(x), int(y)))

    def title(self, text, y, fill_top, fill_bottom, outline, shadow=None, width=120, max_size=40, x=None,
              bottom=None):
        """the title, as wide as width at most and, given bottom, ending above
        that row; returns the row below it, for what goes under it"""
        for c in (fill_top, fill_bottom, outline) + ((shadow,) if shadow else ()):
            if c not in self.fixed:
                self.fixed.append(c)
        size = max_size
        while True:
            f = ImageFont.truetype(IMPACT, size)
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
        x0 = (128 - m.width) // 2 if x is None else x
        ring = m.filter(ImageFilter.MaxFilter(5))           # a 2-pixel outline
        if shadow:
            self.top.paste(Image.new("RGBA", m.size, shadow + (255,)), (x0 + 2, y + 2), ring)
        self.top.paste(Image.new("RGBA", m.size, outline + (255,)), (x0, y), ring)
        fill = Image.new("RGBA", m.size, fill_top + (255,))
        ImageDraw.Draw(fill).rectangle((0, 4 + h * 55 // 100, m.width, m.height), fill=fill_bottom + (255,))
        self.top.paste(fill, (x0, y), m)
        return y + h + 6 + (2 if shadow else 0)

    def render(self):
        """The background and title are drawn in the hand-picked colours. The
        sprites' own colours are cut by median cut to the slots those leave, and
        a sprite pixel takes only one of those (or a hand-picked colour it is
        exactly): mapped to the nearest of all, a hero's skin turned sky blue."""
        fixed = list(dict.fromkeys(self.fixed))
        spare = 11 - len(fixed)
        own = [p[:3] for p in self.sprites.get_flattened_data() if p[3] > 127 and p[:3] not in fixed]
        extra = []
        if own and spare > 0:
            strip = Image.new("RGB", (len(own), 1))
            strip.putdata(own)
            q = strip.quantize(colors=min(spare, len(set(own))), method=self.method,
                               dither=Image.Dither.NONE)
            pal = q.getpalette()[:3 * len(q.getcolors())]
            extra = [tuple(pal[i:i + 3]) for i in range(0, len(pal), 3)]
        near = lambda p, pal: min(pal, key=lambda c: sum((a - b) ** 2 for a, b in zip(p, c)))
        out = self.bg.copy()
        px, sp = out.load(), self.sprites.load()
        cache = {}
        for y in range(128):
            for x in range(128):
                s = sp[x, y]
                if s[3] > 127:
                    c = s[:3]
                    if c not in fixed:
                        if c not in cache:
                            cache[c] = near(c, (extra + self.share) or fixed)
                        c = cache[c]
                    px[x, y] = c
        res = out.convert("RGBA")
        res.alpha_composite(self.top)
        res = res.convert("RGB")
        # what is left off the palette (the title's own colours are in it)
        pal = fixed + extra
        bad = {c for _, c in res.getcolors(1 << 16) if c not in pal}
        if bad:
            px = res.load()
            for y in range(128):
                for x in range(128):
                    if px[x, y] in bad:
                        px[x, y] = near(px[x, y], pal)
        return res


# ---------------------------------------------------------------- the picture
INK = (16, 16, 40)


def formula1():
    road, line, red = (172, 172, 172), (243, 243, 243), (220, 32, 32)   # the game's road
    p = Poster([road, line, red, INK])
    p.d.rectangle((0, 0, 127, 127), fill=road)
    # three lanes of 40, as the game's three: kerbs of 2 at the sides, lines of 2 between
    for y in range(0, 128, 8):
        c = red if (y // 8) % 2 else line
        p.d.rectangle((0, y, 1, y + 7), fill=c)
        p.d.rectangle((126, y, 127, y + 7), fill=c)
    for x in (42, 84):
        for y in range(-4, 128, 20):
            p.d.rectangle((x, y, x + 1, y + 10), fill=line)
    for y in range(0, 12, 4):
        for x in range(0, 128, 4):
            p.d.rectangle((x, y, x + 3, y + 3), fill=INK if (x // 4 + y // 4) % 2 else line)

    def car(src, body=None):
        """the game's car as it is: only its square of road (the light grey
        172) made see-through"""
        im = src.copy()
        px = im.load()
        for yy in range(im.height):
            for xx in range(im.width):
                r, g, b, a = px[xx, yy]
                if 165 <= (r + g + b) // 3 <= 180:
                    px[xx, yy] = (0, 0, 0, 0)
        return im
    pl, en = skin("formula1", "player"), skin("formula1", "enemy")
    lane = lambda k: 2 + k * 42 + 1                      # left edge of a 38-wide car in lane k
    p.sprite(car(en), lane(0), 48, 2)
    p.sprite(car(en), lane(2), 62, 2)
    p.sprite(car(pl), lane(1), 88, 2)
    p.title("FORMULA 1", 14, (255, 220, 40), (255, 140, 20), INK, None, width=120, max_size=34)
    return p.render()


def main():
    global IMPACT
    ap = argparse.ArgumentParser(description="the box art of this game's .chgame cart")
    ap.add_argument("--font", default=IMPACT, help="Impact's TTF file (default %(default)s)")
    ap.add_argument("--chgame", default=os.environ.get("CHGAME_DIR", "c:/github/CHGame"),
                    help="a CHGame clone, for its own picture check (skipped without one)")
    ap.add_argument("--show", type=int, metavar="N", help="also write metadata/boxart_xN.png, N times bigger")
    a = ap.parse_args()
    if not os.path.isfile(a.font):
        sys.exit("no font %s: give Impact's TTF file with --font" % a.font)
    IMPACT = a.font
    im = formula1()
    # the picture rule: CHGame's own check when there is a clone, else its gist
    problems = []
    if im.size != (128, 128):
        problems.append("not 128x128")
    if len(im.getcolors(1 << 16) or ()) > 11:
        problems.append("%d colours, 11 at most" % len(im.getcolors(1 << 16)))
    tools = os.path.join(a.chgame, "tools")
    if os.path.isfile(os.path.join(tools, "chcart", "model.py")):
        import io
        sys.path.insert(0, tools)
        from chcart.model import check_picture
        bio = io.BytesIO()
        im.save(bio, "PNG")
        problems += [i.message for i in check_picture(bio.getvalue(), "boxart")]
    if problems:
        sys.exit("box art breaks the picture rule: " + "; ".join(problems))
    out = os.path.join(ROOT, "metadata", "boxart.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, optimize=True)
    print("%s: %d colours" % (os.path.relpath(out, ROOT), len(im.getcolors(1 << 16))))
    if a.show:
        big = os.path.join(ROOT, "metadata", "boxart_x%d.png" % a.show)
        im.resize((128 * a.show, 128 * a.show), Image.NEAREST).save(big)
        print(os.path.relpath(big, ROOT))


if __name__ == "__main__":
    main()
