"""English lettering: draws the lines of gfx/letters/*.tsv into the pictures they name.

  python -X utf8 tools/letter.py [ID..]     PNGs of the result (all rows, or these) in work/gfx/en/
  tools/build.py inserts the same pictures, after gfx/en/ (hand-drawn PNGs, see insert.py).

One operation per line, top to bottom: `id  op  where  style  text`. id as in script/graphics.tsv; every copy of the row is
drawn alike. Places are x,y,w,h in the PNG that `gfx.py extract` writes.
  clear  rect                 paint over with the colour found most often on the rectangle's own edge
  rows   rect                 the same line by line with the line's leftmost colour, for stripes and gradients
  fill   rect  #rrggbb       paint a box; `#rrggbb/#rrggbb` = with a 1 pixel frame of the second colour; `-` = transparent;
                              `:20` at the end = the box turned 20 degrees to the left around its middle, as for text
  heal   rect  colours       take lettering off drawn art: each pixel of these colours takes the nearest other one's colour.
                              `#000000/#ffffff` = black letters with a white rim, `~90` after a colour = how far off it may
                              be (60), `+1` at the end = one pixel more all round, `*` = everything in the rectangle.
                              `@tb` last = only from the top and bottom (upright stripes), `@lr` sideways, `@l` one side.
                              `@130,70` last = only along the rays through that point (speed lines)
  copy   x,y,w,h,sx,sy        copy w x h from sx,sy to x,y, for patterned art
  poly   x,y,x,y..  #rrggbb   paint the area between these points (two points: a line), for art the lettering had covered
  text   rect  style  text    centred in the rectangle; `\\n` breaks the line, otherwise it wraps at spaces. Text that does
                              not fit the rectangle at the smallest size is an error.
  drawn  rect  #rrggbb  text  draws nothing: says that `fill` lines have set this word there pixel by pixel in this colour.
                              Counts as a text for every check; an error if the finished picture hasn't got its pixels.
  cell   n,x,y,w,h,px,py      sprites only: cell n gets a box of w x h at x,y from its centre, drawn at px,py of the picture
                              (use a place outside the original picture: the canvas grows). The cell's old sprites go.
Style: name:size:colour:outline colour:place:outline width:angle, any of them empty or left out at the end.
  size    14, or 11-14 = the largest of these that fits. Empty: bubble 11-14, narrow 14-16, sfx 18-48.
  colour  #rrggbb, or #rrggbb>#rrggbb = from the top of the letters to their foot (the big effects)
  place   letters out of l r (left, right), t b (top, bottom), o (keep inside the oval that fills the rectangle: bubbles),
          w (transparent here but white in the game: soft edges are mixed with white; without it they come out jagged)
  angle   degrees, turned to the left around the middle of the rectangle
  e.g. `bubble`, `bubble::::o`, `bubble:12:#ffffff:#000000:l`, `sfx:20-40:#ffe000>#ff4000:#000000::2:8`.
"""
import argparse
import collections
import sys
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

import gfx
import insert
import model
import nitro
from gfx import REPO, DoesNotFit

LETTERS = REPO / "gfx/letters"
OUT = REPO / "work/gfx/en"


class Style(NamedTuple):
    font: str
    size: str  # smallest-largest
    leading: float  # line distance / size


STYLES = {
    "bubble": Style("Boogaloo-Regular.ttf", "11-14", 1.0),
    "narrow": Style("MouseMemoirs-Regular.ttf", "14-16", 0.95),  # columns under about 45 pixels
    "sfx": Style("Bangers-Regular.ttf", "18-48", 0.95),  # below 18 pixels it fills in: use bubble
}
WHERE = {"clear": 4, "rows": 4, "fill": 4, "heal": 4, "text": 4, "drawn": 4, "copy": 6, "cell": 7}  # numbers under `where`
TEXTS = "text", "drawn"


class Op(NamedTuple):
    id: str
    op: str
    where: tuple
    style: str
    text: str
    line: str  # file:line, for messages


ONLY = set()  # scenes (names of files) to read; empty = all. preview.py: somebody else's half-written file doesn't matter


def operations():
    """{id: [Op]}"""
    out = collections.defaultdict(list)
    ids = {r[0] for r in gfx.table(gfx.ROWS)}
    for path in sorted(p for p in LETTERS.glob("*.tsv") if not ONLY or p.stem in ONLY):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines()[1:], 2):
            where = f"{path.name}:{n}"
            cols = line.split("\t")
            count = cols[2].count(",") + 1 if len(cols) == 5 else 0
            if cols[0] not in ids or not (count >= 4 and count % 2 == 0 if cols[1:2] == ["poly"] else count and count == WHERE.get(cols[1])):
                sys.exit(f"{where}: not `id  op  where  style  text` with an id of script/graphics.tsv")
            out[cols[0]].append(Op(cols[0], cols[1], tuple(int(v) for v in cols[2].split(",")), cols[3], cols[4], where))
    return out


def words(text):
    """The words of a text in any order: the script and the letters may list the parts of a picture differently."""
    return sorted(text.replace("-\\n", "-").replace("\\n", " ").replace("|", " ").replace(" / ", " ").replace("~", " ").upper().split())


def unlettered(scenes=None):
    """What script/text.tsv asks for and the letters don't show yet: [message]."""
    import story
    kept = {line.split(" ")[0] for line in (REPO / "script/keep_jp.txt").read_text(encoding="utf-8").splitlines()}
    ops, bad = operations(), []
    for r in story.rows():
        if scenes and r["scene"] not in scenes:
            continue
        texts = [o.text for o in ops.get(r["id"], ()) if o.op in TEXTS]
        have = " ".join(texts)
        once = " ".join({tuple(words(t)): t for t in texts}.values())  # the script names a sign once, the art may repeat it
        if r["id"] in kept:
            if r["id"] in ops:
                bad.append(f"{r['id']}: lettered, but script/keep_jp.txt keeps it")
        elif words(r["en"]) not in (words(have), words(once)):
            bad.append(f"{r['id']}: " + (f"lettered {have!r}, the script has {r['en']!r}" if have else "not lettered"))
    return bad


def _wrap(text, font, width):
    out = []
    for part in text.split("\\n"):
        line = ""
        for word in part.split(" "):
            longer = f"{line} {word}".strip()
            if line and font.getlength(longer) > width:
                out.append(line)
                line = word
            else:
                line = longer
        out.append(line)
    return out


def _balanced(text, font, width):
    """Wrapped at spaces into as few lines as the width allows, the lines about equally long."""
    lines = _wrap(text, font, width)
    if "\\n" in text or len(lines) < 2:
        return lines
    low, high = width // 2, width
    while low < high:  # the narrowest box with as many lines
        mid = (low + high) // 2
        tried = _wrap(text, font, mid)
        if len(tried) == len(lines) and max(font.getlength(t) for t in tried) <= mid:
            high = mid
        else:
            low = mid + 1
    return _wrap(text, font, high)


def _oval(text, font, w, h, step, cap):
    """Lines that stay inside the ellipse in a w x h box, or None."""
    words = text.replace("\\n", " ").split(" ")
    for n in range(1, len(words) + 1):
        top = (h - step * (n - 1) - cap) / 2
        if top < 0:
            return None
        lines, left = [], list(words)
        for i in range(n):
            y0 = top + i * step - h / 2
            far = min(max(abs(y0), abs(y0 + cap)) / (h / 2), 1)
            room = w * (1 - far * far) ** 0.5
            line = ""
            while left and font.getlength(f"{line} {left[0]}".strip()) <= room:
                line = f"{line} {left.pop(0)}".strip()
            lines.append(line)
        if not left and all(lines):
            return lines
    return None


def _text(im, op):
    style = (op.style.split(":") + [""] * 6)[:7]
    if not style[6]:
        return _draw_text(im, op)
    # tilted: on a larger sheet, so that nothing is cut off at the picture's edge before it is turned
    x, y, w, h = op.where
    pad = w + h
    sheet = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    _draw_text(sheet, op._replace(where=(x + pad, y + pad, w, h)))
    im.alpha_composite(sheet.crop((pad, pad, pad + im.width, pad + im.height)))


def _draw_text(im, op):
    name, *more = op.style.split(":")
    size, colour, outline, side, thick, angle = (more + [""] * 6)[:6]
    style = STYLES[name]
    low, _, high = (size or style.size).partition("-")
    x, y, w, h = op.where
    edge = int(thick or 1) if outline else 0
    for size in range(int(high or low), int(low) - 1, -1):  # the largest that fits
        font = ImageFont.truetype(str(REPO / "fonts" / style.font), size)
        step = round(size * style.leading) + max(edge - 1, 0)
        top = font.getbbox("H")
        cap = top[3] - top[1]
        if "o" in side:
            lines = _oval(op.text, font, w - 2 * edge, h - 2 * edge, step, cap)
            if not lines:
                continue
        else:
            lines = _balanced(op.text, font, w - 2 * edge)
        height = step * (len(lines) - 1) + cap + 2 * edge
        wide = max(font.getlength(t) for t in lines) + 2 * edge
        if wide <= w and height <= h:
            break
    else:
        raise DoesNotFit(f"{op.line}: does not fit its box {w}x{h} at size {low}: {op.text}")
    ink = Image.new("L", im.size)
    rim = Image.new("L", im.size)
    y0 = y + (0 if "t" in side else h - height if "b" in side else (h - height) // 2) - top[1] + edge
    for i, t in enumerate(lines):
        room = w - font.getlength(t)
        x0 = x + (edge if "l" in side else room - edge if "r" in side else room / 2)
        ImageDraw.Draw(ink).text((round(x0), y0 + i * step), t, font=font, fill=255)
        ImageDraw.Draw(rim).text((round(x0), y0 + i * step), t, font=font, fill=255, stroke_width=edge)
    first, _, last = (colour or "#000000").partition(">")
    paint = Image.new("RGBA", im.size, first)
    if last:  # from the top of each line to its foot
        a, b = (np.array(ImageColor.getrgb(c)[:3], float) for c in (first, last))
        rows = np.arange(im.height) - (y0 + top[1])
        t = np.clip(rows - np.clip(rows // step, 0, len(lines) - 1) * step, 0, cap) / cap
        px = np.array(paint)
        px[..., :3] = np.round(a + (b - a) * t[:, None])[:, None]
        paint = Image.fromarray(px, "RGBA")
    if edge:  # the full colour also where the rim is half there: mixed with black it leaves grey specks round light rims
        layer = Image.merge("RGBA", (*Image.new("RGB", im.size, outline).split(), rim))
        layer.alpha_composite(Image.merge("RGBA", (*paint.split()[:3], ink)))
    else:
        layer = Image.merge("RGBA", (*paint.split()[:3], ink))
    if angle:
        layer = layer.rotate(float(angle), Image.BICUBIC, center=(x + w / 2, y + h / 2))
    if "w" in side:
        px = np.array(im)
        px[(np.array(layer)[..., 3] > 40) & (px[..., 3] < 128)] = 255
        im.paste(Image.fromarray(px, "RGBA"))
    im.alpha_composite(layer)


def _heal(im, rect, style):
    """Paint lettering over with the art around it: every pixel of the named colours takes the nearest other pixel."""
    x, y, w, h = rect
    style, _, sides = style.partition("@")
    names, _, more = style.partition("+")
    ways = [d for k, d in {"l": (0, -1), "t": (-1, 0), "r": (0, 1), "b": (1, 0)}.items() if not sides or k in sides]
    # `@x,y`: no ways, the rays through that point (below)
    whole = np.array(im)
    # one pixel more on each side, so that a rectangle that is wiped completely has something to start from
    x1, y1 = max(x - 1, 0), max(y - 1, 0)
    part = whole[y1:y + h + 1, x1:x + w + 1]
    inside = np.zeros(part.shape[:2], bool)
    inside[y - y1:y - y1 + h, x - x1:x - x1 + w] = True
    if names == "*":
        gone = inside.copy()
    else:
        t = part.astype(int)
        gone = np.zeros_like(inside)
        for c in names.split("/"):
            c, _, tol = c.partition("~")
            gone |= (np.abs(t[..., :3] - ImageColor.getrgb(c)[:3]).sum(-1) <= int(tol or 60)) & (t[..., 3] > 0)
        for _ in range(int(more or 0)):
            grown = gone.copy()
            grown[1:] |= gone[:-1]
            grown[:-1] |= gone[1:]
            grown[:, 1:] |= gone[:, :-1]
            grown[:, :-1] |= gone[:, 1:]
            gone = grown
        gone &= inside
    if "," in sides:
        cx, cy = map(int, sides.split(","))
        lost = np.zeros(whole.shape[:2], bool)
        lost[y1:y + h + 1, x1:x + w + 1] = gone
        source = whole.copy()
        for py, px in np.argwhere(lost):
            far = max(np.hypot(px - cx, py - cy), 1)
            dx, dy = (px - cx) / far, (py - cy) / far
            for step in range(1, max(whole.shape)):
                near = [(round(py + s * step * dy), round(px + s * step * dx)) for s in (1, -1) if s > 0 or step < far]
                near = [(a, b) for a, b in near if 0 <= a < lost.shape[0] and 0 <= b < lost.shape[1]
                        and not lost[a, b] and source[a, b, 3]]
                if near:
                    whole[py, px] = source[near[0]]
                    break
            else:
                raise DoesNotFit(f"heal {rect}: nothing along the ray through {px},{py}")
        im.paste(Image.fromarray(whole, "RGBA"))
        return
    turn = 0
    while gone.any():
        done = np.zeros_like(gone)
        first = turn % len(ways)
        for dy, dx in ways[first:] + ways[:first]:
            near = np.roll(gone, (-dy, -dx), (0, 1))
            if dy:
                near[-1 if dy > 0 else 0] = True
            else:
                near[:, -1 if dx > 0 else 0] = True
            take = gone & ~near & ~done
            part[take] = np.roll(part, (-dy, -dx), (0, 1))[take]
            done |= take
        if not done.any():
            raise DoesNotFit(f"heal {rect}: nothing on that side of the rectangle to copy")
        gone &= ~done
        turn += 1
    im.paste(Image.fromarray(whole, "RGBA"))


def _edge_colour(im, rect):
    a = np.array(im)[rect[1]:rect[1] + rect[3], rect[0]:rect[0] + rect[2]]
    ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    colours, count = np.unique(ring, axis=0, return_counts=True)
    return tuple(int(v) for v in colours[count.argmax()])


def drawn(rgba, op):
    """Mask of the pixels of a `drawn` word in this picture: its colour, or the palette's nearest to it, in its rectangle."""
    x, y, w, h = op.where
    mask = np.zeros(rgba.shape[:2], bool)
    part = rgba[y:y + h, x:x + w].astype(int)
    mask[y:y + h, x:x + w] = (np.abs(part[..., :3] - ImageColor.getrgb(op.style)).sum(-1) < 60) & (part[..., 3] >= 128)
    return mask


def letter(pic, ops):
    """The picture with the operations done: what insert() takes."""
    px, colours = gfx.decode(pic)
    before = colours[px]
    im = Image.fromarray(before, "RGBA")
    boxes = []
    w, h = im.size
    for op in ops:
        if op.op == "cell":
            boxes.append(op.where)
            w, h = max(w, op.where[5] + op.where[3]), max(h, op.where[6] + op.where[4])
    if boxes and pic.kind != "cells":
        raise DoesNotFit(f"{pic.id}: `cell` is for sprites")
    w, h = -(-w // 8) * 8, -(-h // 8) * 8
    big = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    big.paste(im)
    im = big
    for op in ops:
        if op.op == "text":
            _text(im, op)
        elif op.op == "heal":
            _heal(im, op.where, op.style)
        elif op.op == "copy":
            x, y, bw, bh, sx, sy = op.where
            im.paste(im.crop((sx, sy, sx + bw, sy + bh)), (x, y))
        elif op.op == "poly":
            if len(op.where) == 4:
                ImageDraw.Draw(im).line(op.where, fill=op.style)
            else:
                ImageDraw.Draw(im).polygon(op.where, fill=op.style)
        elif op.op not in ("cell", "drawn"):
            x, y, bw, bh = op.where
            if op.op == "rows":
                for y1 in range(y, y + bh):
                    ImageDraw.Draw(im).line((x, y1, x + bw - 1, y1), fill=im.getpixel((x, y1)))
                continue
            style, _, angle = op.style.partition(":")
            fill, _, frame = style.partition("/")
            if angle:
                pad = bw + bh
                sheet = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
                ImageDraw.Draw(sheet).rectangle((x + pad, y + pad, x + pad + bw - 1, y + pad + bh - 1), fill=fill, outline=frame or None)
                sheet = sheet.rotate(float(angle), Image.NEAREST, center=(pad + x + bw / 2, pad + y + bh / 2))
                im.alpha_composite(sheet.crop((pad, pad, pad + im.width, pad + im.height)))
                continue
            colour = _edge_colour(im, op.where) if op.op == "clear" else (0, 0, 0, 0) if fill == "-" else ImageColor.getrgb(fill)
            ImageDraw.Draw(im).rectangle((x, y, x + bw - 1, y + bh - 1), fill=colour, outline=frame or None)
    after = np.array(im)
    for op in ops:
        if op.op == "drawn" and drawn(after, op).sum() < 3 * len(op.text.replace(" ", "")):
            raise DoesNotFit(f"{op.line}: {op.text!r} is not there in {op.style}")
    if pic.kind == "tex":
        return _snap_texture(pic, px, colours, before, after)
    bpp = gfx.read_tiles(gfx.read(pic.tiles)).bpp
    out = np.zeros(after.shape[:2], np.uint8)
    out[:px.shape[0], :px.shape[1]] = px
    old = np.zeros_like(after)
    old[:before.shape[0], :before.shape[1]] = before
    changed = (old != after).any(-1)
    rows = np.unique(px[(px & 15) != 0] >> 4).tolist() if bpp == 4 else [0]
    n = 16 if bpp == 4 else 256
    strange = np.where(np.isin(np.arange(len(colours)), px), 0, 40)
    # sprites have one palette row each, screens one per tile
    areas = [(x, y, 8, 8) for y in range(0, h, 8) for x in range(0, w, 8)]
    if pic.kind == "cells":
        cells = gfx.read_cells(gfx.read(pic.map))
        areas = [(x, y, *cells[c][k].box[2:]) for (c, k), (x, y) in insert._spots(cells)[0].items()]
        areas += [(b[5], b[6], b[3], b[4]) for b in boxes]
    for x, y, aw, ah in areas:
        at = np.s_[y:y + ah, x:x + aw]
        if not changed[at].any():
            continue
        t = after[at].astype(int)
        on = t[..., 3] >= 128
        best = None
        for r in rows:
            # numbers the picture doesn't use may show another colour in the game: only when clearly nearer
            d = np.abs(t[..., None, :3] - colours[r * n + 1:(r + 1) * n, :3].astype(int)).sum(-1) + strange[r * n + 1:(r + 1) * n]
            total = np.where(on, d.min(-1), 0).sum()
            if best is None or total < best[0]:
                best = total, np.where(on, d.argmin(-1) + 1 + r * n, 0)
        out[at] = best[1]
        changed[at] = False
    if changed.any():
        y, x = np.argwhere(changed)[0]
        raise DoesNotFit(f"{ops[0].line}: draws at {x},{y}, where the picture has no sprite")
    return insert.Boxes(out, boxes) if boxes else out[:px.shape[0], :px.shape[1]] if pic.kind == "cells" else out


def _snap_texture(pic, px, colours, before, after):
    if nitro.textures()[pic.tiles.removeprefix("3d/").removesuffix(".ntft_")][0] == 5 and model.INSIDE not in pic.tiles:
        raise DoesNotFit(f"{pic.id}: compressed texture, not supported yet")
    changed = (before != after).any(-1)
    want = after[changed].astype(int)
    have = colours[np.unique(px)].astype(int)  # only values the picture uses: others can be past the palette's end
    d = np.abs(want[:, None] - have[None]).sum(-1) + 2 * np.abs(want[:, None, 3] - have[None, :, 3])
    out = px.copy()
    out[changed] = np.unique(px)[d.argmin(-1)]
    return out


def _job(job):
    try:
        return letter(*job), None
    except DoesNotFit as e:
        return None, f"{job[0].png}: {e}"


def edits(ids=None):
    """{(kind, map, tiles): picture} for insert(), and what went wrong."""
    ops = operations()
    jobs = [(p, ops[p.id]) for p in gfx.pictures() if p.id in ops and (not ids or p.id in ids)]
    done = gfx.for_all(_job, jobs) if len(jobs) > 100 else [_job(j) for j in jobs]
    return ({(p.kind, p.map, p.tiles): new for (p, _), (new, e) in zip(jobs, done) if not e}, [e for _, e in done if e])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    a = ap.parse_args()
    done, bad = edits(set(a.ids))
    for pic in gfx.pictures():
        new = done.get((pic.kind, pic.map, pic.tiles))
        if new is not None:
            path = OUT / pic.png
            path.parent.mkdir(parents=True, exist_ok=True)
            gfx.save_png(path, new.px if isinstance(new, insert.Boxes) else new, gfx.decode(pic)[1])
    print(f"{len(done)} pictures -> {OUT.relative_to(REPO).as_posix()}")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
