#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Contrôle du catalogue : ``python -m eoqual.images [--root DOSSIER]``.

Liste les images (taille, GSD du catalogue et du géoréférencement,
licence) et signale les écarts : fichier absent ou illisible, GSD du
catalogue différent de plus de 1 % de celui du fichier, fichier du
dossier ou d'un de ses sous-dossiers absent du catalogue.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import storage
from .catalog import CATALOG_FILE, images_root, load_catalog
from .reader import georeferenced_gsd, image_shape


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=None, help="dossier des images (défaut : EOQUAL_IMAGES)")
    args = ap.parse_args(argv)
    root = images_root(args.root)
    catalog = load_catalog(root, check_files=False)
    problems = []
    print(f"{storage.join(root, CATALOG_FILE)} : {len(catalog)} images\n")
    print("| nom | taille | GSD (cm) | GSD du fichier (cm) | licence |")
    print("|---|---|---|---|---|")
    for name, info in catalog.items():
        if not storage.exists(info.location):
            problems.append(f"{name} : fichier absent ({info.location})")
            continue
        try:
            rows, cols = image_shape(info)
            geo = georeferenced_gsd(info)
        except Exception as exc:                                   # noqa: BLE001 — signalé, pas bloquant
            problems.append(f"{name} : illisible ({exc})")
            continue
        geo_txt = "—" if geo is None else f"{100 * geo[0]:.2f}"
        if geo is not None and abs(geo[0] - info.gsd) > 0.01 * info.gsd:
            problems.append(f"{name} : GSD du catalogue {100 * info.gsd:.2f} cm, du fichier {geo_txt} cm")
        print(f"| {name} | {rows} × {cols} | {100 * info.gsd:.2f} | {geo_txt} | {info.licence} |")
    if not storage.is_remote(root):                       # fichiers du dossier local non catalogués
        listed = {i.location for i in catalog.values()}
        files = [f for ext in ("*.tif", "*.jp2") for f in Path(root).rglob(ext)]   # sous-dossiers compris
        for f in sorted(files):
            if str(f.resolve()) not in listed:
                problems.append(f"{f.relative_to(root)} : absent du catalogue")
    if problems:
        print("\nÀ vérifier :")
        for p in problems:
            print(f"- {p}")
    return 1 if any("absent (" in p or "illisible" in p for p in problems) else 0


if __name__ == "__main__":
    sys.exit(main())
