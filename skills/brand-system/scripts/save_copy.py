#!/usr/bin/env python3
"""Save a dated copy of the working files for the user to download and bring back later.

  <slug>-source-v<version>-<date>-<time>.zip       the source pack, with the open draft if there is one
  <slug>-dashboard-v<version>-<date>-<time>.html   the dashboard (with --dashboard; run refresh.py first)

Usage:  python save_copy.py <pack_dir> [-o dist/] [--dashboard]
"""
import argparse
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import read_json  # noqa: E402
from versioning import stamp  # noqa: E402


def add_folder(z, folder, base):
    for root, _, files in os.walk(folder):
        for fn in sorted(files):
            if fn != ".DS_Store":
                full = os.path.join(root, fn)
                z.write(full, os.path.relpath(full, base))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("-o", "--out", default="dist")
    ap.add_argument("--dashboard", action="store_true", help="save the dashboard instead of the source pack")
    a = ap.parse_args()
    root = os.path.abspath(a.pack)
    m = read_json(os.path.join(root, "brand.json"))
    slug, version, when = m["brand"]["slug"], m["brand"].get("version") or "1.0.0", stamp()
    os.makedirs(a.out, exist_ok=True)

    if a.dashboard:
        dash = os.path.join(root, "dashboard.html")
        if not os.path.exists(dash):
            sys.exit("no dashboard yet: run refresh.py first")
        out = os.path.join(a.out, f"{slug}-dashboard-v{version}-{when}.html")
        shutil.copyfile(dash, out)
        print(out)
        return

    folders = [root]
    if m.get("pendingDraft"):
        draft = os.path.normpath(os.path.join(root, m["pendingDraft"]["path"]))
        if os.path.isdir(draft):
            folders.append(draft)
    out = os.path.join(a.out, f"{slug}-source-v{version}-{when}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in folders:
            add_folder(z, folder, os.path.dirname(root))
    print(out)


if __name__ == "__main__":
    main()
