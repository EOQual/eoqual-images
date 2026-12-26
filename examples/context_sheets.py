#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Planches de situation du catalogue, une par fournisseur : chaque image est
encadrée en rouge sur une orthophoto de son voisinage (côté ``--factor``
fois l'emprise de l'image), demandée au WMS national du pays.

    python examples/context_sheets.py --root IMAGES               # IMAGES/<fournisseur>/situation.png
    python examples/context_sheets.py --root IMAGES --only PCRS   # un fournisseur

L'emprise vient du géoréférencement du fichier lui-même (coins de la
transformation, reprojetés en EPSG:3857 par GDAL) : la planche vérifie
donc aussi le géoréférencement, et montre d'où vient chaque extrait. Le
WMS est choisi par le code EPSG de l'image, sinon par la position de son
centre. Les fonds téléchargés sont gardés dans ``<root>/.situation/``
(``--refresh`` pour les redemander). Demande Pillow, hors des dépendances
du paquet, et un accès au réseau.
"""
from __future__ import annotations

import argparse
import io
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from pathlib import Path

import numpy as np

from eoqual.images import images_root, load_catalog
from eoqual.images.reader import _open

from contact_sheets import _font

# Fonds d'orthophotos : WMS 1.3.0, tous interrogés en EPSG:3857.
# epsg : codes des images servies ; lonlat : (ouest, sud, est, nord) si le code est absent.
SERVICES = OrderedDict([
    ("nl", dict(url="https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0", layer="Actueel_orthoHR",
                epsg={28992}, lonlat=(3.2, 50.7, 7.3, 53.6), attribution="Fond : PDOK – Luchtfoto Actueel")),
    ("be", dict(url="https://wms.ngi.be/inspire/ortho/service", layer="orthoimage_coverage",
                epsg={31370, 3812}, lonlat=(2.5, 49.5, 6.4, 51.5), attribution="Fond : IGN Belgique – orthophotos")),
    ("ch", dict(url="https://wms.geo.admin.ch/", layer="ch.swisstopo.swissimage",
                epsg={2056, 21781}, lonlat=(5.9, 45.8, 10.5, 47.8), attribution="Fond : ©swisstopo – SWISSIMAGE")),
    ("cat", dict(url="https://geoserveis.icgc.cat/servei/catalunya/orto-territorial/wms",
                 layer="ortofoto_color_vigent", epsg={25831}, lonlat=(0.15, 40.5, 3.35, 42.9),
                 attribution="Fond : ICGC – Ortofoto de Catalunya")),
    ("fr", dict(url="https://data.geopf.fr/wms-r", layer="ORTHOIMAGERY.ORTHOPHOTOS",
                epsg={2154, *range(3942, 3951)}, lonlat=(-5.2, 41.3, 9.6, 51.1),
                attribution="Fond : IGN – BD ORTHO")),
    ("us", dict(url="https://imagery.nationalmap.gov/arcgis/services/USGSNAIPImagery/ImageServer/WMSServer",
                layer="USGSNAIPImagery:NaturalColor", epsg=set(), lonlat=(-125.0, 24.0, -66.0, 49.5),
                attribution="Fond : USGS – NAIP")),
])

USER_AGENT = "eoqual-images (examples/context_sheets.py)"


def footprint(info):
    """Coins de l'image en EPSG:3857 (4 × 2), centre en degrés (lon, lat), code EPSG ou None."""
    from rasterio.warp import transform

    with _open(info) as ds:
        if ds.crs is None:
            raise ValueError(f"{info.name} : image sans géoréférencement")
        cols = [0, ds.width, ds.width, 0]
        rows = [0, 0, ds.height, ds.height]
        xs, ys = zip(*(ds.transform * (c, r) for c, r in zip(cols, rows)))
        crs, epsg = ds.crs, ds.crs.to_epsg()
    mx, my = transform(crs, "EPSG:3857", list(xs), list(ys))
    lon, lat = transform(crs, "EPSG:4326", [float(np.mean(xs))], [float(np.mean(ys))])
    return np.column_stack([mx, my]), (lon[0], lat[0]), epsg


def service_for(epsg, lonlat) -> str:
    """Clé de ``SERVICES`` : par code EPSG de l'image, sinon par position du centre."""
    for key, s in SERVICES.items():
        if epsg in s["epsg"]:
            return key
    lon, lat = lonlat
    for key, s in SERVICES.items():
        w, so, e, n = s["lonlat"]
        if w <= lon <= e and so <= lat <= n:
            return key
    raise LookupError(f"aucun fond pour lon={lon:.4f}, lat={lat:.4f}")


def context_bbox(corners: np.ndarray, factor: float):
    """Carré EPSG:3857 de côté ``factor`` × la plus grande dimension de l'emprise, même centre."""
    lo, hi = corners.min(0), corners.max(0)
    half = factor * float((hi - lo).max()) / 2
    cx, cy = (lo + hi) / 2
    return cx - half, cy - half, cx + half, cy + half


def fetch(service: str, bbox, size: int, cache: Path, refresh: bool = False):
    """Fond ``size × size`` (PIL RGB) du service sur ``bbox`` EPSG:3857, gardé dans ``cache``."""
    from PIL import Image

    s = SERVICES[service]
    query = dict(SERVICE="WMS", VERSION="1.3.0", REQUEST="GetMap", LAYERS=s["layer"], STYLES="",
                 CRS="EPSG:3857", BBOX=",".join(f"{v:.2f}" for v in bbox), WIDTH=size, HEIGHT=size,
                 FORMAT="image/jpeg")
    if not refresh and cache.exists():
        return Image.open(cache).convert("RGB")
    req = urllib.request.Request(s["url"] + ("&" if "?" in s["url"] else "?") + urllib.parse.urlencode(query),
                                 headers={"User-Agent": USER_AGENT})
    for attempt in range(4):  # passerelles parfois saturées (504) : nouvel essai après 5, 10, 20 s
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
                kind = r.headers.get("Content-Type", "")
            break
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            if attempt == 3 or (isinstance(exc, urllib.error.HTTPError) and exc.code < 500):
                raise
            time.sleep(5 * 2 ** attempt)
    if not kind.startswith("image/"):
        raise RuntimeError(f"{service} : réponse {kind!r} : {data[:300]!r}")
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(data)
    return Image.open(io.BytesIO(data)).convert("RGB")


def situation(info, size: int, factor: float, cache_dir: Path, refresh: bool = False):
    """Vignette PIL : fond de situation avec l'emprise de l'image en rouge ; clé du service."""
    from PIL import ImageDraw

    corners, lonlat, epsg = footprint(info)
    service = service_for(epsg, lonlat)
    x0, y0, x1, y1 = context_bbox(corners, factor)
    img = fetch(service, (x0, y0, x1, y1), size, cache_dir / f"{info.name}_{factor:g}.jpg", refresh)
    px = [((x - x0) / (x1 - x0) * size, (y1 - y) / (y1 - y0) * size) for x, y in corners]
    ImageDraw.Draw(img).polygon(px, outline=(255, 0, 0), width=2)
    return img, service


def _fit(draw, text: str, font, width: int) -> str:
    """``text`` tronqué (« … ») pour tenir dans ``width`` pixels."""
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def sheet(infos, size: int, cols: int, factor: float, cache_dir: Path, refresh: bool = False):
    """Planche PIL : vignettes de situation, nom, lieu et rôle ; attributions des images et des fonds."""
    from PIL import Image, ImageDraw

    label = 28
    tiles, services, failed = [], set(), []
    for info in infos:
        try:
            tile, service = situation(info, size, factor, cache_dir, refresh)
            services.add(service)
        except Exception as exc:  # fond indisponible : case grise, nom gardé
            tile = Image.new("RGB", (size, size), (200, 200, 200))
            failed.append(f"{info.name} : {exc}")
        tiles.append(tile)
    attributions = sorted({i.attribution for i in infos}) + \
        [SERVICES[k]["attribution"] for k in SERVICES if k in services]
    rows = -(-len(infos) // cols)
    width = cols * (size + 4) + 4
    foot = 14 * len(attributions) + 8
    img = Image.new("RGB", (width, rows * (size + label + 4) + 4 + foot), "white")
    draw = ImageDraw.Draw(img)
    font = _font(11)
    for k, (info, tile) in enumerate(zip(infos, tiles)):
        x, y = 4 + (k % cols) * (size + 4), 4 + (k // cols) * (size + label + 4)
        role = {"train": "A", "val": "V", "test": "T"}.get(info.extra.get("split"), "")
        draw.text((x + 2, y), f"{role + ' ' if role else ''}{info.name}", fill="black", font=font)
        draw.text((x + 2, y + 13), _fit(draw, info.extra.get("locality", info.place), font, size - 4),
                  fill=(90, 90, 90), font=font)
        img.paste(tile, (x, y + label))
    y = rows * (size + label + 4) + 6
    for a in attributions:
        draw.text((6, y), a, fill=(60, 60, 60), font=font)
        y += 14
    return img, failed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=None, help="dossier des images (défaut : EOQUAL_IMAGES)")
    ap.add_argument("--out", default=None, help="dossier des planches (défaut : <root>/<fournisseur>/situation.png)")
    ap.add_argument("--only", nargs="*", default=None, help="fournisseurs à traiter (premier dossier de file)")
    ap.add_argument("--size", type=int, default=240, help="côté des vignettes en pixels")
    ap.add_argument("--factor", type=float, default=4.0, help="côté du voisinage / plus grande dimension de l'image")
    ap.add_argument("--refresh", action="store_true", help="redemander les fonds déjà gardés")
    args = ap.parse_args(argv)

    root = Path(images_root(args.root))
    groups: "OrderedDict[str, list]" = OrderedDict()
    for info in load_catalog(args.root).values():
        rel = Path(info.location).relative_to(root)
        groups.setdefault(rel.parts[0] if len(rel.parts) > 1 else "racine", []).append(info)
    status = 0
    for provider, infos in groups.items():
        if args.only and provider not in args.only:
            continue
        img, failed = sheet(infos, args.size, 8 if len(infos) > 24 else 6, args.factor,
                            root / ".situation" / provider, args.refresh)
        dest = (Path(args.out) / f"situation_{provider}.png") if args.out else root / provider / "situation.png"
        dest.parent.mkdir(parents=True, exist_ok=True)
        img.save(dest)
        print(f"{provider} : {len(infos)} images -> {dest}")
        for f in failed:
            print("  fond indisponible :", f)
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
