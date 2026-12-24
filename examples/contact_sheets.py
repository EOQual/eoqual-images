#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Planches d'aperçus du catalogue, une par fournisseur (premier dossier du
champ ``file``) : vignette de chaque image, avec son nom, son GSD et ses
bandes ; les images infrarouge couleur s'affichent telles quelles (PIR,
R, V en rouge, vert, bleu), les images R, V, B, PIR en couleurs vraies.

    python examples/contact_sheets.py --root IMAGES               # IMAGES/<fournisseur>/planche.png
    python examples/contact_sheets.py --root IMAGES --out docs/technique/images --jpeg

Le pied de chaque planche reprend les attributions des images. Demande
Pillow (``pip install pillow``), hors des dépendances du paquet.
"""
from __future__ import annotations

import argparse
from collections import OrderedDict
from pathlib import Path

import numpy as np

from eoqual.images import images_root, load_catalog
from eoqual.images.reader import _open


def thumbnail(info, size: int) -> np.ndarray:
    """Vignette ``size × size`` (trois premières bandes, aperçus du fichier), carrée au centre."""
    from rasterio.enums import Resampling
    from rasterio.windows import Window

    with _open(info) as ds:
        side = min(ds.width, ds.height)
        win = Window((ds.width - side) // 2, (ds.height - side) // 2, side, side)
        data = ds.read([1, 2, 3], window=win, out_shape=(3, size, size), resampling=Resampling.average)
    return np.moveaxis(data, 0, -1).astype(np.uint8)


def _font(px: int):
    """Police TrueType (accents) : DejaVu Sans, Arial ou Helvetica si présentes, sinon police PIL par défaut."""
    from PIL import ImageFont

    for name in ("DejaVuSans.ttf", "Arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(name, px)
        except OSError:
            continue
    return ImageFont.load_default(px)


def sheet(infos, size: int = 240, cols: int = 6):
    """Planche PIL des images ``infos``, légendes et attributions comprises."""
    from PIL import Image, ImageDraw

    label = 28
    attributions = sorted({i.attribution for i in infos})
    rows = -(-len(infos) // cols)
    width = cols * (size + 4) + 4
    foot = 14 * len(attributions) + 8
    img = Image.new("RGB", (width, rows * (size + label + 4) + 4 + foot), "white")
    draw = ImageDraw.Draw(img)
    font = _font(11)
    for k, info in enumerate(infos):
        x, y = 4 + (k % cols) * (size + 4), 4 + (k // cols) * (size + label + 4)
        bands = info.extra.get("bands", ["red", "green", "blue"])
        tag = {"nir": "IRC (PIR, R, V)"}.get(bands[0], "R, V, B" + (", PIR" if "nir" in bands else ""))
        draw.text((x + 2, y), info.name, fill="black", font=font)
        draw.text((x + 2, y + 13), f"{100 * info.gsd:.0f} cm ; {tag}", fill=(90, 90, 90), font=font)
        img.paste(Image.fromarray(thumbnail(info, size)), (x, y + label))
    y = rows * (size + label + 4) + 6
    for a in attributions:
        draw.text((6, y), a, fill=(60, 60, 60), font=font)
        y += 14
    return img


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=None, help="dossier des images (défaut : EOQUAL_IMAGES)")
    ap.add_argument("--out", default=None, help="dossier des planches (défaut : <root>/<fournisseur>/planche.png)")
    ap.add_argument("--size", type=int, default=240, help="côté des vignettes en pixels")
    ap.add_argument("--jpeg", action="store_true", help="JPEG qualité 85 au lieu de PNG (documentation)")
    args = ap.parse_args(argv)

    root = Path(images_root(args.root))
    catalog = load_catalog(args.root)
    groups: "OrderedDict[str, list]" = OrderedDict()
    for info in catalog.values():
        rel = Path(info.location).relative_to(root)
        groups.setdefault(rel.parts[0] if len(rel.parts) > 1 else "racine", []).append(info)
    for provider, infos in groups.items():
        img = sheet(infos, args.size, cols=8 if len(infos) > 24 else 6)
        ext = "jpg" if args.jpeg else "png"
        dest = (Path(args.out) / f"planche_{provider}.{ext}") if args.out else \
            root / provider / f"planche.{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        img.save(dest, quality=85) if args.jpeg else img.save(dest)
        print(f"{provider} : {len(infos)} images -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
