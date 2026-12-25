#!/usr/bin/env python3
"""Adapt the brand's own image (a cover, banner or key visual) into a background for each use.

The image is never redrawn or invented. For each use it is cleaned (text and logos the owner wants removed are
filled from their surroundings), cropped around its most detailed area, placed on the side away from the text,
and faded into a solid colour taken from the image's own edges. Text always sits on that solid area, never on the
image, so it stays readable however busy the image is. Light pages get the solid brand background instead: a dark,
glowing image doesn't belong on white paper.

Usage:
  python adapt_background.py <pack> <image> [--uses slide-title,slide-section,doc-cover,web-hero,social-post,...]
                             [--remove x0,y0,x1,y1 ...] [--focus x,y] [--theme dark]

  --remove   areas to clean out, as fractions of the image (0-1), e.g. baked-in text or a logo. Look at the image,
             then name each area. Several are allowed.
  --focus    the point that matters most, as fractions. Default: found automatically (the most detailed area).
  --theme    which theme the image belongs to. Default: the theme whose background is closest to the image's edges.

Needs Pillow and numpy.
"""
import argparse
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import contrast, load_pack, read_json, write_json  # noqa: E402
from validate_brand import validate  # noqa: E402

# use: size, where the text goes, share of the frame the image takes, what it's for
USES = {
    "slide-title":   ("1920x1080", "left",  0.60, "title slides"),
    "slide-section": ("1920x1080", "left",  0.42, "section dividers"),
    "doc-cover":     ("1240x1754", "top",   0.58, "document covers (A4)"),
    "web-hero":      ("1920x800",  "left",  0.58, "landing page hero"),
    "social-post":   ("1080x1080", "top",   0.58, "square social posts"),
    "social-cover":  ("1584x396",  "left",  0.55, "LinkedIn and profile covers"),
    "email-header":  ("1200x400",  "left",  0.48, "email headers (600px wide at 2x)"),
}
SOLID_USES = {"slide-content": ("1920x1080", "content slides"), "letterhead": ("1240x1754", "letterheads and document pages")}
DEFAULT_USES = "slide-title,slide-section,doc-cover,web-hero,social-post"


def need():
    try:
        import numpy as np
        from PIL import Image, ImageFilter
        return np, Image, ImageFilter
    except ImportError:
        raise SystemExit("adapt_background.py needs Pillow and numpy (pip install pillow numpy)")


def edge_colour(a):
    """Median colour of the image's outer border: the colour the image fades into."""
    np = need()[0]
    h, w, _ = a.shape
    b = max(2, min(h, w) // 40)
    border = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    return tuple(int(v) for v in np.median(border, axis=0))


def clean(a, boxes):
    """Fill each box from its surroundings, so baked-in text or logos disappear.

    Normalised blur (blur of the known pixels divided by blur of the mask) at a radius big enough to reach the
    middle of the box, blended in with a feathered edge so no rectangle shows. It removes the text but can't
    restore fine detail behind it: a clean original, without the text, is always better.
    """
    np, Image, ImageFilter = need()
    if not boxes:
        return a
    h, w, _ = a.shape
    hole = np.zeros((h, w), np.float32)
    for x0, y0, x1, y1 in boxes:
        hole[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1
    known = 1 - hole
    reach = max(max(y1 - y0, 0) * h for x0, y0, x1, y1 in boxes)
    radius = max(4.0, reach * 0.6)
    blur = lambda x: np.asarray(Image.fromarray(x.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), np.float32)
    mb = blur(known * 255) / 255
    fill = np.stack([blur(a[..., c] * known) / np.maximum(mb, 1e-3) for c in range(3)], -1)
    soft = np.asarray(Image.fromarray((hole * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(2.0, radius * 0.15))), np.float32) / 255
    soft = np.maximum(soft, hole)[..., None]
    return np.clip(a * (1 - soft) + fill * soft, 0, 255).astype(np.uint8)


def focus_box(a, base):
    """The most detailed area: pixels that differ most from the edge colour. Returns the weighted centre."""
    np = need()[0]
    d = np.abs(a.astype(np.float32) - np.array(base, np.float32)).sum(-1)
    d = np.where(d > np.percentile(d, 90), d, 0)
    if d.sum() == 0:
        return 0.5, 0.5
    ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    return float((xs * d).sum() / d.sum() / a.shape[1]), float((ys * d).sum() / d.sum() / a.shape[0])


def compose(src, base, size, side, share, focus):
    """Place the image on the side away from the text and fade it into the solid base colour."""
    np, Image, ImageFilter = need()
    W, H = size
    canvas = Image.new("RGB", (W, H), base)
    if side == "left":
        iw, ih, ox, oy = int(W * share), H, W - int(W * share), 0
    else:
        iw, ih, ox, oy = W, int(H * share), 0, H - int(H * share)
    # crop the source to the image area's aspect, around the focus, as large as the source allows
    sw, sh = src.size
    ar = iw / ih
    cw, ch = (sw, sw / ar) if sw / sh < ar else (sh * ar, sh)
    cx, cy = focus[0] * sw, focus[1] * sh
    x0 = min(max(cx - cw / 2, 0), sw - cw)
    y0 = min(max(cy - ch / 2, 0), sh - ch)
    part = src.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((iw, ih), Image.LANCZOS)
    upscale = iw / cw
    # fade toward the text side, and softly at the far edges so it never looks pasted on
    fade = np.ones((ih, iw), np.float32)
    n = int((iw if side == "left" else ih) * 0.45)
    ramp = np.linspace(0, 1, n) ** 1.6
    if side == "left":
        fade[:, :n] *= ramp[None, :]
    else:
        fade[:n, :] *= ramp[:, None]
    mask = Image.fromarray((fade * 255).astype(np.uint8))
    canvas.paste(part, (ox, oy), mask)
    # text may go where the image is under 10% strength: the solid part plus the faintest end of the fade
    clear = round(1 - share + share * 0.45 * 0.1 ** (1 / 1.6), 3)
    text_area = (0, 0, clear, 1) if side == "left" else (0, 0, 1, clear)
    return canvas, text_area, upscale


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("pack")
    ap.add_argument("image")
    ap.add_argument("--uses", default=DEFAULT_USES, help="comma list of: " + ", ".join(list(USES) + list(SOLID_USES)))
    ap.add_argument("--remove", nargs="*", default=[], help="x0,y0,x1,y1 fractions to clean out (text, logos)")
    ap.add_argument("--focus", help="x,y fractions of the point that matters most")
    ap.add_argument("--theme")
    ap.add_argument("--name", default="image", help="short name for the files, e.g. cover")
    a = ap.parse_args()
    np, Image, _ = need()

    pack = load_pack(a.pack)
    src_img = Image.open(a.image).convert("RGB")
    arr = np.asarray(src_img)
    boxes = [tuple(float(v) for v in b.split(",")) for b in a.remove]
    arr = clean(arr, boxes)
    base = edge_colour(arr)
    base_hex = "#{:02X}{:02X}{:02X}".format(*base)

    def bg(theme):
        return pack.color("color.role.background", theme)
    themes = list(pack.themes)
    theme = a.theme or min(themes, key=lambda t: abs(contrast(bg(t), "#000000") - contrast(base_hex, "#000000")))
    try:
        text = pack.color("color.role.text", theme)
    except Exception:
        raise SystemExit(f"theme '{theme}' needs colour roles first (brand_edit.py derive)")
    if contrast(text, base_hex) < 4.5:
        print(f"note: the image's edge colour {base_hex} gives {theme} text only {contrast(text, base_hex):.1f}:1; using the "
              f"theme background {bg(theme)} for the text area instead")
        base_hex = bg(theme)
        base = tuple(int(base_hex[i:i + 2], 16) for i in (1, 3, 5))
    focus = tuple(float(v) for v in a.focus.split(",")) if a.focus else focus_box(arr, base)
    src = Image.fromarray(arr)

    os.makedirs(pack.path("assets/backgrounds"), exist_ok=True)
    items, notes = [], []
    stamp = f"adapt_background.py from {os.path.basename(a.image)} on {dt.date.today().isoformat()}"
    for use in [u.strip() for u in a.uses.split(",") if u.strip()]:
        if use in SOLID_USES:
            size, what = SOLID_USES[use]
            for t in themes:
                w, h = (int(x) for x in size.split("x"))
                rel = f"assets/backgrounds/solid-{use}-{t}.png"
                Image.new("RGB", (w, h), bg(t)).save(pack.path(rel))
                items.append({"id": f"solid-{use}-{t}", "file": rel, "theme": t, "style": "solid", "size": size, "use": what,
                              "layout": "solid", "colors": {"base": bg(t), "ink": bg(t), "opacity": 0}, "generated": stamp})
            continue
        if use not in USES:
            raise SystemExit(f"unknown use '{use}'. Choose from: {', '.join(list(USES) + list(SOLID_USES))}")
        size, side, share, what = USES[use]
        w, h = (int(x) for x in size.split("x"))
        im, area, up = compose(src, base, (w, h), side, share, focus)
        rel = f"assets/backgrounds/{a.name}-{use}.png"
        im.save(pack.path(rel), optimize=True)
        if up > 1.6:
            notes.append(f"{use}: the image is enlarged {up:.1f}x and may look soft; a larger original would help")
        items.append({"id": f"{a.name}-{use}", "file": rel, "theme": theme, "style": "image", "size": size, "use": what,
                      "layout": "beside", "textArea": {"side": side, "box": list(area)},
                      "colors": {"base": base_hex, "ink": base_hex, "opacity": 0}, "generated": stamp})

    m = read_json(pack.path("brand.json"))
    bgm = m.setdefault("backgrounds", {})
    ids = {i["id"] for i in items}
    bgm["items"] = [b for b in bgm.get("items", []) if b["id"] not in ids] + items
    src_rel = f"assets/backgrounds/source-{a.name}{os.path.splitext(a.image)[1].lower()}"
    if not os.path.exists(pack.path(src_rel)):
        src_img.save(pack.path(src_rel))
    bgm["recipe"] = {"type": "image", "source": src_rel, "remove": [list(b) for b in boxes], "focus": [round(v, 3) for v in focus],
                     "theme": theme, "base": base_hex}
    write_json(pack.path("brand.json"), m)
    errs, _ = validate(pack.root)
    for e in errs:
        print("ERROR", e)
    print(f"{len(items)} background(s) for {theme} from {os.path.basename(a.image)}; text area {base_hex}, focus {focus[0]:.2f},{focus[1]:.2f}.")
    for n in notes:
        print("note:", n)
    if boxes:
        print("note: cleaned areas lose the detail behind them (they show as smooth patches). Ask the owner for the "
              "original without text; it gives a much better result.")
    print("Proposals: look at every one, then show them to the owner before keeping them.")


if __name__ == "__main__":
    main()
