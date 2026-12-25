#!/usr/bin/env python3
"""Pull candidate brand values out of uploaded material, for the user to confirm.

Reads: PDF brand guidelines, SVG/PNG/JPG logos and images, and Office files (.pptx/.docx/.xlsx/.potx/.dotx),
whose theme holds the company's official colour scheme and fonts.
Writes: candidates.json with colours (hex + where found + nearby label), fonts, logo files and notes.
Nothing here is applied to the brand automatically: extraction is lossy (CMYK and Pantone values are
approximate or unconvertible, raster colours drift), so every candidate needs a human yes.

Usage:  python ingest.py <file> [<file> ...] [-o candidates.json] [--images DIR]
Needs:  Pillow for raster images, pypdf for PDFs (pip install pillow pypdf). Missing libraries skip that file type.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET

HEX_RE = re.compile(r"#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b")
RGB_RE = re.compile(r"\bR(?:GB)?\s*[:=]?\s*(\d{1,3})[\s,/]+G?\s*[:=]?\s*(\d{1,3})[\s,/]+B?\s*[:=]?\s*(\d{1,3})\b")
RGBFN_RE = re.compile(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", re.I)
CMYK_RE = re.compile(r"\bC\s*[:=]?\s*(\d{1,3})[\s,/]+M\s*[:=]?\s*(\d{1,3})[\s,/]+Y\s*[:=]?\s*(\d{1,3})[\s,/]+K\s*[:=]?\s*(\d{1,3})\b")
PANTONE_RE = re.compile(r"\b(?:PANTONE|PMS)\s*([0-9]{3,4}\s?[A-Z]{0,2}|[A-Za-z]+\s[A-Za-z]*\s?C)\b", re.I)
FONT_WORD_RE = re.compile(r"\b(?:typeface|font|font family|primary font|secondary font|headline font|body font)s?\s*[:\-–]?\s*([A-Z][A-Za-z0-9 ]{2,30})")
VOICE_RE = re.compile(r"\b(tone of voice|our voice|we sound|we are|we write|personality)\b", re.I)
GENERIC_PDF_FONTS = {"Helvetica", "Times", "Courier", "Symbol", "ZapfDingbats", "Arial", "ArialMT", "TimesNewRoman"}
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


class Found:
    def __init__(self):
        self.colours = defaultdict(lambda: {"count": 0, "sources": set(), "labels": set(), "kind": set()})
        self.fonts = defaultdict(lambda: {"sources": set(), "how": set()})
        self.logos = []
        self.voice = []
        self.notes = []

    def colour(self, hx, source, label=None, kind="hex", n=1):
        hx = norm(hx)
        c = self.colours[hx]
        c["count"] += n
        c["sources"].add(source)
        c["kind"].add(kind)
        if label:
            c["labels"].add(label.strip()[:40])

    def font(self, family, source, how):
        family = clean_font(family)
        if family and family not in GENERIC_PDF_FONTS:
            self.fonts[family]["sources"].add(source)
            self.fonts[family]["how"].add(how)

    def result(self):
        cols = sorted(self.colours.items(), key=lambda kv: -kv[1]["count"])
        return {
            "colours": [{"hex": h, "count": v["count"], "labels": sorted(v["labels"]), "sources": sorted(v["sources"]),
                         "approximate": v["kind"] <= {"cmyk", "raster"}, "kind": sorted(v["kind"])} for h, v in cols],
            "fonts": [{"family": f, "sources": sorted(v["sources"]), "how": sorted(v["how"])} for f, v in self.fonts.items()],
            "logos": self.logos,
            "voice": self.voice[:12],
            "notes": self.notes,
        }


def norm(hx):
    hx = hx.lstrip("#").upper()
    if len(hx) == 3:
        hx = "".join(ch * 2 for ch in hx)
    return "#" + hx


def rgb_hex(r, g, b):
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(v))) for v in (r, g, b)))


def cmyk_hex(c, m, y, k):
    c, m, y, k = (min(100, int(v)) / 100 for v in (c, m, y, k))
    return rgb_hex(255 * (1 - c) * (1 - k), 255 * (1 - m) * (1 - k), 255 * (1 - y) * (1 - k))


def clean_font(name):
    name = name.split("+")[-1]                      # subset prefix ABCDEF+Font
    name = re.sub(r"[-,]?(Bold|Italic|Regular|Medium|Light|Black|Semibold|SemiBold|ExtraBold|Thin|Oblique|Book|Roman|MT|PS)+$", "", name)
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name).strip(" -")   # SpaceGrotesk -> Space Grotesk
    return name


def label_before(text, start):
    line = text.rfind("\n", 0, start)
    chunk = text[line + 1:start].strip(" :-–|")
    words = re.findall(r"[A-Za-z][A-Za-z ]{1,30}$", chunk)
    return words[-1].strip() if words else None


def scan_text(text, source, f):
    for mt in HEX_RE.finditer(text):
        f.colour(mt.group(0), source, label_before(text, mt.start()))
    for rx in (RGB_RE, RGBFN_RE):
        for mt in rx.finditer(text):
            r, g, b = (int(x) for x in mt.groups())
            if max(r, g, b) <= 255:
                f.colour(rgb_hex(r, g, b), source, label_before(text, mt.start()), kind="rgb")
    for mt in CMYK_RE.finditer(text):
        f.colour(cmyk_hex(*mt.groups()), source, label_before(text, mt.start()), kind="cmyk")
    for mt in PANTONE_RE.finditer(text):
        f.notes.append(f"{source}: Pantone {mt.group(1).strip()} mentioned. Pantone has no exact screen value; ask for the official hex.")
    for mt in FONT_WORD_RE.finditer(text):
        f.font(mt.group(1).split("  ")[0].strip(), source, "named in text")
    for line in text.splitlines():
        if VOICE_RE.search(line) and 20 < len(line.strip()) < 240:
            f.voice.append({"source": source, "text": line.strip()})


def do_pdf(path, f, images_dir):
    src = os.path.basename(path)
    try:
        from pypdf import PdfReader
    except ImportError:
        f.notes.append(f"{src}: pypdf not installed; PDF skipped (pip install pypdf)")
        return
    reader = PdfReader(path)
    text = "\n".join((p.extract_text() or "") for p in reader.pages)
    scan_text(text, src, f)
    for page in reader.pages:
        res = page.get("/Resources") or {}
        fonts = res.get("/Font") or {}
        try:
            for ref in fonts.values():
                base = ref.get_object().get("/BaseFont")
                if base:
                    f.font(str(base).lstrip("/"), src, "embedded in PDF")
        except Exception:  # odd PDFs: font dictionaries are optional
            pass
    if not text.strip():
        f.notes.append(f"{src}: no extractable text (scanned?). Look at the pages visually instead.")
    if images_dir and shutil.which("pdfimages"):
        out = os.path.join(images_dir, os.path.splitext(src)[0])
        os.makedirs(images_dir, exist_ok=True)
        subprocess.run(["pdfimages", "-png", path, out], check=False)
        imgs = sorted(p for p in os.listdir(images_dir) if p.startswith(os.path.basename(out)))
        f.notes.append(f"{src}: extracted {len(imgs)} embedded image(s) to {images_dir}; check them for logos")


def do_svg(path, f):
    src = os.path.basename(path)
    with open(path, encoding="utf-8", errors="ignore") as fh:
        svg = fh.read()
    for mt in re.finditer(r"(?:fill|stroke|stop-color)\s*[:=]\s*[\"']?\s*(#[0-9A-Fa-f]{3,6})\b", svg):
        f.colour(mt.group(1), src, kind="svg")
    for mt in RGBFN_RE.finditer(svg):
        f.colour(rgb_hex(*mt.groups()), src, kind="svg")
    for mt in re.finditer(r"font-family\s*[:=]\s*[\"']?([^;\"'>]+)", svg):
        f.font(mt.group(1).split(",")[0].strip(" '\""), src, "used in SVG")
    if "logo" in src.lower() or "<svg" in svg[:400]:
        f.logos.append({"file": path, "format": "svg", "liveText": bool(re.search(r"<text[\s>]", svg))})


def do_raster(path, f):
    src = os.path.basename(path)
    try:
        from PIL import Image
    except ImportError:
        f.notes.append(f"{src}: Pillow not installed; image skipped")
        return
    im = Image.open(path).convert("RGBA")
    im.thumbnail((256, 256))
    pixels = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    px = [p for p in pixels if p[3] > 200]   # ignore transparent pixels
    if not px:
        return
    rgb = Image.new("RGB", (len(px), 1))
    rgb.putdata([p[:3] for p in px])
    q = rgb.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()
    counts = Counter(q.get_flattened_data() if hasattr(q, "get_flattened_data") else q.getdata())
    total = sum(counts.values())
    for idx, n in counts.most_common(8):
        r, g, b = pal[idx * 3: idx * 3 + 3]
        share = n / total
        if share < 0.03:
            continue
        if min(r, g, b) > 242:   # near-white background
            continue
        f.colour(rgb_hex(r, g, b), src, f"{round(share * 100)}% of image", kind="raster", n=max(1, round(share * 10)))
    w, h = Image.open(path).size
    if "logo" in src.lower():
        f.logos.append({"file": path, "format": os.path.splitext(path)[1][1:].lower(), "size": [w, h]})


def do_office(path, f):
    src = os.path.basename(path)
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        f.notes.append(f"{src}: not a readable Office file")
        return
    themes = [n for n in z.namelist() if re.search(r"theme/theme\d*\.xml$", n)]
    if not themes:
        f.notes.append(f"{src}: no theme found")
    for t in themes[:1]:
        root = ET.fromstring(z.read(t))
        scheme = root.find(".//a:clrScheme", NS)
        if scheme is not None and scheme.get("name", "").strip().lower() in ("office", "office theme", "office 2007 - 2010", "office 2013 - 2022"):
            f.notes.append(f"{src}: uses the default Office colour scheme ('{scheme.get('name')}'), not a brand theme; its colours are skipped")
            scheme = None
        if scheme is not None:
            for slot in scheme:
                name = slot.tag.split("}")[1]
                c = slot.find("a:srgbClr", NS)
                if c is not None:
                    f.colour("#" + c.get("val"), src, f"theme {name}", kind="office-theme", n=3)
        for kind in ("majorFont", "minorFont"):
            latin = root.find(f".//a:fontScheme/a:{kind}/a:latin", NS)
            if latin is not None and latin.get("typeface") and latin.get("typeface") not in ("Calibri", "Calibri Light", "Cambria", "Aptos", "Aptos Display"):
                f.font(latin.get("typeface"), src, "Office theme " + ("headings" if kind == "majorFont" else "body"))
    media = [n for n in z.namelist() if "/media/" in n and re.search(r"\.(svg|png|jpe?g|emf)$", n, re.I)]
    if media:
        f.notes.append(f"{src}: contains {len(media)} media file(s); a logo may be among them: {', '.join(os.path.basename(m) for m in media[:6])}")


def main():
    ap = argparse.ArgumentParser(description="Extract candidate brand values from uploads")
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", "--out", default="candidates.json")
    ap.add_argument("--images", help="folder to extract PDF images into (needs pdfimages)")
    a = ap.parse_args()
    f = Found()
    for path in a.files:
        if not os.path.exists(path):
            f.notes.append(f"not found: {path}")
            continue
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".pdf":
                do_pdf(path, f, a.images)
            elif ext == ".svg":
                do_svg(path, f)
            elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                do_raster(path, f)
            elif ext in (".pptx", ".potx", ".docx", ".dotx", ".xlsx", ".xltx"):
                do_office(path, f)
            elif ext in (".md", ".txt", ".html", ".css"):
                with open(path, encoding="utf-8", errors="ignore") as fh:
                    scan_text(fh.read(), os.path.basename(path), f)
            else:
                f.notes.append(f"{os.path.basename(path)}: file type not supported; read it directly")
        except Exception as e:  # one bad file must not stop the rest
            f.notes.append(f"{os.path.basename(path)}: could not read ({e.__class__.__name__}: {e})")
    res = f.result()
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)
    print(f"{len(res['colours'])} colour(s), {len(res['fonts'])} font(s), {len(res['logos'])} logo file(s) → {a.out}")
    for c in res["colours"][:10]:
        print(f"  {c['hex']}  ×{c['count']:<3} {', '.join(c['labels'])[:40]:40s} {'≈ approximate' if c['approximate'] else ''}")
    for ft in res["fonts"]:
        print(f"  font: {ft['family']}  ({'; '.join(ft['how'])})")
    for n in res["notes"]:
        print("  note:", n)


if __name__ == "__main__":
    main()
