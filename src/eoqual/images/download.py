#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Téléchargement d'images de référence et description dans le catalogue.

Fournisseurs (licences ouvertes, précisées pour chacun) :

**PCRS image** (IGN, Géoplateforme). Dalles de 200 m × 200 m, 4000 × 4000
pixels à 5 cm, GeoTIFF RVB 8 bits en Lambert-93 (EPSG:2154), nommées
``PCRS_<x>_<y>`` d'après leur coin haut gauche, en mètres. Une dalle est
cherchée dans l'index de téléchargement (tuiles vectorielles
``IGNF_PCRS-produit``, celui du service
https://cartes.gouv.fr/telechargement/IGNF_PCRS), qui donne son URL (requête
WMS ``GetMap`` 4000 × 4000 sur la couche ``PCRS.LAMB93``) et sa date. Les
dalles absentes de l'index mais que le graphe PCRS de l'ANCT
(``GRAPHE.PCRS.ANCT``) donne sous licence ouverte et diffusées par la même
couche sont demandées par la même requête, sans date. L'index renvoie
certaines dalles vers le service de leur producteur (CA de Haguenau
2025, :data:`PCRS_PRODUCERS`) : elles sont décrites d'après la fiche du
producteur.

**Orthophotoplan de Toulouse Métropole** (millésimes 2022 et 2024). Dalles
de 1 750 m × 1 250 m, 35 000 × 25 000 pixels à 5 cm, JPEG 2000 RVB 8 bits en
RGF93 CC43 (EPSG:3943), nommées ``ORT_<année>_<x>_<y>`` d'après leur coin
haut gauche. Liste et liens : API du portail open data
(https://data.toulouse-metropole.fr, jeu ``orthophotoplan-<année>``). Une
dalle pèse près de 300 Mo et dépasse 800 millions de pixels :
:func:`extract` en tire un extrait GeoTIFF tuilé.

**DataGrandEst** (https://ftp.datagrandest.fr/opendata/). Orthophotographies
RVB à 5 cm de collectivités (:data:`DGE_SOURCES` : Grand Nancy 2023, sans
perte ; Grand Nancy 2022 et 2025 et Metz 2022, JPEG qualité 90 ; Nancy
2025 limité aux emprises de la mise à jour) et mosaïques
départementales de la BD ORTHO à 20 cm (IGN), RVB ou infrarouge couleur
(IRC : proche infrarouge, rouge, vert, dans cet ordre), JPEG qualité 90.
Ce sont des COG : les extraits sont lus à distance, par fenêtres, sans
télécharger la mosaïque.

**Métropole de Lyon** : 2023 à 5 cm (dalles CRAIG de 200 m, Lambert-93,
sans perte), en RVB et en infrarouge couleur superposables au pixel ;
2018 à 8 cm (dalles DataGrandLyon de 1 km, CC46), RVB non compressé et
infrarouge couleur JPEG. Extraits lus à distance (:data:`LYON_SOURCES`).

**Hauts-de-Seine** : 2018 à 8 cm, dalles de 1 km en JPEG (qualité ≈ 80)
avec fichier de calage, CC49 ; la dalle est téléchargée, les extraits
gardés en GeoTIFF.

**swisstopo, SWISSIMAGE 10 cm** (conditions OGD de swisstopo, mention
« ©swisstopo ») : COG de 1 km en MN95 ; R, V, B en JPEG qualité 95 jusqu'à
2025, R, V, B, proche infrarouge sans perte (ortho vraie) dès 2026.

**Pays-Bas, Beeldmateriaal.nl** (CC-BY 4.0) : orthophotos de printemps,
dalles de 1 km en RD New listées par l'index du portail ; 2025 à 5 cm
(blocs 3 à 5) ou 8 cm, RGB et CIR (proche infrarouge, rouge, vert) ; JPEG.

**Catalogne, ICGC** (CC-BY 4.0) : orthophoto locale à 10 cm, un COG par
commune et par année (EPSG:25831), RVB et IRC ; JPEG, masque hors commune.

**Région de Bruxelles-Capitale** (Paradigm, CC0 1.0 ; 2020 : CC-BY 4.0) :
orthophotos UrbIS à 5 cm, dalles de 1 km en Lambert belge 72 listées par
un flux Atom INSPIRE ; TIFF sans perte zippé, lu par fenêtres ; RGB et
« NIR » (proche infrarouge, rouge, vert). 2020 n'est diffusé qu'en ECW
(avec perte) : la dalle est téléchargée et l'extrait décodé par
``ecw2tiff`` (dépendance optionnelle ``[ecw]``).

**Eurométropole de Strasbourg, OrthoImage PSMV 2017** (Licence Ouverte
v2.0) : ortho vraie à 2,5 cm du périmètre sauvegardé, un ECW de 1 Go
zippé, téléchargé une fois pour tous les extraits, décodé par
``ecw2tiff`` ; CC48 (EPSG:3948).

**OpenAerialMap** (CC-BY 4.0) : images de drone téléchargées par leur
identifiant ; qualité très variable, à choisir une par une.

Un fichier téléchargé n'est renommé qu'après vérification (taille,
bandes, système de coordonnées et emprise attendus). Ligne de commande ::

    python -m eoqual.images.download pcrs PCRS_568600_6260800 --root IMAGES --catalogue
    python -m eoqual.images.download toulouse ORT_2024_1574165_2269250 --root IMAGES \\
        --extract capitole_2048 1574412.5 2268312.5 2048 --catalogue
    python -m eoqual.images.download datagrandest nancy_2023 --root IMAGES \
        --extract nancy_2023_44 933477.1 6846967.32 4096 --catalogue
    python -m eoqual.images.download datagrandest bdortho_irc_d67_2021 --tile 988 6877 --catalogue
    python -m eoqual.images.download lyon lyon_2023_irc --extract lyon_2023_irc_tetedor 844100 6521500 4000
    python -m eoqual.images.download hautsdeseine --extract hds_2018_antony 1647793 8172445 4096
    python -m eoqual.images.download oam 59e62b9b3d6412ef7220a5b7 --catalogue
    python -m eoqual.images.download bruxelles 2024_ns nir --extract bxl_2024_nir_atomium 148102.9 176102.9 4096
    python -m eoqual.images.download bruxelles 2020 rgb --extract bxl_2020_rgb_atomium 148102.9 176102.9 4096
    python -m eoqual.images.download swisstopo 2026 --extract swissimage_2026_geneve 2500380 1117437 4096
    python -m eoqual.images.download paysbas nl_2025_cir --extract nl_2025_cir_utrecht 136784 455836 4096
    python -m eoqual.images.download icgc irc barcelona 2024 --extract icgc_2024_irc_barcelona 430970 4582550 4096
    python -m eoqual.images.download strasbourg --extract stras_2017_cathedrale 2050299 7275486 4096
    python -m eoqual.images.download datagrandest nancy_2025 --extract nancy_2025_x 933000 6846000 4096
    python -m eoqual.images.download pcrs PCRS_1051400_6868000 --subdir CA_Haguenau/2025 --catalogue
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

from .catalog import CATALOG_FILE

AGENT = {"User-Agent": "eoqual-images"}

PCRS_INDEX = "https://data.geopf.fr/tms/1.0.0/IGNF_PCRS-produit/16/{x}/{y}.pbf"
PCRS_GRAPH = ("https://data.geopf.fr/wfs/ows?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature"
              "&typename=GRAPHE.PCRS.ANCT:graphe_pcrs_anct&outputFormat=json&count=5&SRSNAME=EPSG:2154"
              "&BBOX={x0},{y0},{x1},{y1},EPSG:2154")
PCRS_GETMAP = ("https://data.geopf.fr/wms-r?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=PCRS.LAMB93"
               "&FORMAT=image/geotiff&STYLES=&CRS=EPSG:2154&BBOX={x0},{y0},{x1},{y1}&WIDTH=4000&HEIGHT=4000"
               "&&FILENAME={name}.tif")
PCRS_SIZE, PCRS_PIXELS = 200, 4000

TLSE_API = "https://data.toulouse-metropole.fr/api/explore/v2.1/catalog/datasets/orthophotoplan-{year}/records"
TLSE_PAGE = "https://data.toulouse-metropole.fr/explore/dataset/orthophotoplan-{year}/information/"
TLSE_ORIGIN = (1575915, 2264250)            # coin haut gauche d'une dalle (CC43, m)
TLSE_SIZE = (1750, 1250)                    # largeur, hauteur d'une dalle (m)
TLSE_PIXELS = (35000, 25000)
TLSE_DATES = {2022: "2022-08", 2024: "2024-08"}  # prise de vue « début août » (fiche du jeu de données)


# ---------------------------------------------------------------------------
# Accès réseau
# ---------------------------------------------------------------------------

def _get(url: str, timeout: float = 120, tries: int = 4) -> bytes:
    """Contenu de ``url`` ; erreurs réseau retentées, erreurs HTTP 4xx levées aussitôt."""
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or k == tries - 1:
                raise
        except OSError:
            if k == tries - 1:
                raise
        time.sleep(min(5 * 2 ** k, 60))
    raise RuntimeError("inaccessible")  # pragma: no cover


def zip_members(url: str, tail: int = 1 << 17) -> List[str]:
    """
    Noms des membres d'un zip distant, lus dans son répertoire central (fin
    du fichier, ``tail`` octets demandés par une requête HTTP partielle) ;
    l'archive n'est pas téléchargée.
    """
    req = urllib.request.Request(url, headers=dict(AGENT, Range=f"bytes=-{tail}"))
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    names, i = [], data.find(b"PK\x01\x02")
    while i >= 0 and i + 46 <= len(data):
        n = struct.unpack_from("<H", data, i + 28)[0]
        extra, comment = struct.unpack_from("<HH", data, i + 30)
        names.append(data[i + 46:i + 46 + n].decode("utf-8", "replace"))
        i = data.find(b"PK\x01\x02", i + 46 + n + extra + comment)
    if not names:
        raise ValueError(f"{url} : répertoire central du zip introuvable")
    return names


def _fetch(url: str, dest: Path, verify: Callable[[Path], None], chunk: int = 1 << 22) -> Path:
    """Télécharge ``url`` dans ``dest.part``, vérifie, puis renomme en ``dest``."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=600) as r, \
                    open(part, "wb") as f:
                while True:
                    block = r.read(chunk)
                    if not block:
                        break
                    f.write(block)
            break
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or k == 3:
                raise
        except OSError:
            if k == 3:
                raise
        time.sleep(5 * 2 ** k)
    try:
        verify(part)
    except Exception:
        part.unlink(missing_ok=True)
        raise
    part.replace(dest)
    return dest


def _check_raster(path: Path, size: Tuple[int, int], epsg: int, bounds: Tuple[float, float, float, float],
                  blank: bool = False) -> None:
    """Raster RVB 8 bits de ``size`` (colonnes, lignes), dans ``epsg``, d'emprise ``bounds``."""
    import numpy as np
    import rasterio

    with rasterio.open(path) as d:
        ok = ((d.width, d.height) == size and d.count >= 3 and d.dtypes[0] == "uint8"
              and d.crs is not None and d.crs.to_epsg() == epsg
              and all(abs(a - b) < 1e-3 for a, b in zip(d.bounds, bounds)))
        if not ok:
            raise ValueError(f"{path.name} : contenu inattendu ({d.width} × {d.height}, {d.count} bandes, "
                             f"{d.dtypes[0]}, {d.crs}, {tuple(d.bounds)})")
        if blank:
            a = d.read((1, 2, 3), out_shape=(3, 500, 500)).astype(float)
            white = (a.std(axis=0) + np.abs(a.mean(axis=0) - 255.0)) <= 3
            if white.mean() > 0.01:
                raise ValueError(f"{path.name} : {100 * white.mean():.0f} % de pixels blancs (zone non couverte)")


# ---------------------------------------------------------------------------
# Lambert-93
# ---------------------------------------------------------------------------

# Projection conique conforme Lambert-93 (EPSG:2154) sur l'ellipsoïde GRS80 ;
# constantes et algorithmes des notes techniques IGN NTG 71 (ALG0003, ALG0004).
_E, _N, _C = 0.0818191910428158, 0.7256077650532670, 11754255.426096
_XS, _YS, _LON0 = 700000.0, 12655612.049876, math.radians(3.0)


def wgs84_to_lambert93(lat: float, lon: float) -> Tuple[float, float]:
    """Coordonnées Lambert-93 (m) d'un point en degrés (RGF93 ≈ WGS84 au mètre près)."""
    phi = math.radians(lat)
    es = _E * math.sin(phi)
    iso = math.log(math.tan(math.pi / 4 + phi / 2) * ((1 - es) / (1 + es)) ** (_E / 2))
    r = _C * math.exp(-_N * iso)
    g = _N * (math.radians(lon) - _LON0)
    return _XS + r * math.sin(g), _YS - r * math.cos(g)


def lambert93_to_wgs84(x: float, y: float) -> Tuple[float, float]:
    """Latitude et longitude (degrés) d'un point Lambert-93 (m)."""
    dx, dy = x - _XS, y - _YS
    lon = _LON0 + math.atan(dx / -dy) / _N
    iso = -math.log(math.hypot(dx, dy) / _C) / _N
    phi = 2 * math.atan(math.exp(iso)) - math.pi / 2
    for _ in range(30):
        es = _E * math.sin(phi)
        new = 2 * math.atan(((1 + es) / (1 - es)) ** (_E / 2) * math.exp(iso)) - math.pi / 2
        if abs(new - phi) < 1e-14:
            break
        phi = new
    return math.degrees(phi), math.degrees(lon)


# ---------------------------------------------------------------------------
# Polygones (shapefile) : zones de validité d'une source
# ---------------------------------------------------------------------------

def shp_polygons(data: bytes) -> List[List[List[Tuple[float, float]]]]:
    """
    Polygones d'un fichier ``.shp`` (types 5 et 15, coordonnées du
    fichier) : un polygone par enregistrement, liste d'anneaux de points.
    """
    if struct.unpack_from(">i", data, 0)[0] != 9994:
        raise ValueError("fichier .shp attendu")
    out, i = [], 100
    while i + 8 <= len(data):
        length = struct.unpack_from(">i", data, i + 4)[0] * 2
        rec = data[i + 8:i + 8 + length]
        i += 8 + length
        kind = struct.unpack_from("<i", rec, 0)[0]
        if kind == 0:
            continue
        if kind not in (5, 15):
            raise ValueError(f"type de forme {kind} : polygones attendus")
        nparts, npts = struct.unpack_from("<ii", rec, 36)
        parts = list(struct.unpack_from(f"<{nparts}i", rec, 44)) + [npts]
        pts = struct.unpack_from(f"<{2 * npts}d", rec, 44 + 4 * nparts)
        out.append([[(pts[2 * k], pts[2 * k + 1]) for k in range(parts[p], parts[p + 1])] for p in range(nparts)])
    return out


def in_polygon(polygon: List[List[Tuple[float, float]]], x: float, y: float) -> bool:
    """Point dans un polygone (anneaux extérieurs et trous, règle pair-impair)."""
    inside = False
    for ring in polygon:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
    return inside


def square_in_polygons(polygons, center: Tuple[float, float], half: float, step: float = 10.0) -> bool:
    """
    Carré de demi-côté ``half`` centré sur ``center`` entièrement dans l'un
    des polygones : bord échantillonné tous les ``step`` (unités du
    fichier) au plus.
    """
    n = max(1, int(math.ceil(2 * half / step)))
    cx, cy = center
    edge = [cx - half + 2 * half * k / n for k in range(n + 1)]
    edge_y = [cy - half + 2 * half * k / n for k in range(n + 1)]
    pts = [(x, cy - half) for x in edge] + [(x, cy + half) for x in edge] \
        + [(cx - half, y) for y in edge_y] + [(cx + half, y) for y in edge_y]
    return any(all(in_polygon(poly, x, y) for x, y in pts) for poly in polygons)


# ---------------------------------------------------------------------------
# Tuiles vectorielles (Mapbox Vector Tile) : propriétés des entités
# ---------------------------------------------------------------------------

def _varint(b: bytes, i: int) -> Tuple[int, int]:
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        s += 7
        if c < 0x80:
            return r, i


def _fields(b: bytes):
    i = 0
    while i < len(b):
        k, i = _varint(b, i)
        f, t = k >> 3, k & 7
        if t == 0:
            v, i = _varint(b, i)
        elif t == 1:
            v, i = b[i:i + 8], i + 8
        elif t == 2:
            n, i = _varint(b, i)
            v, i = b[i:i + n], i + n
        elif t == 5:
            v, i = b[i:i + 4], i + 4
        else:
            raise ValueError(f"type protobuf {t} inattendu")
        yield f, v


def _mvt_value(b: bytes):
    for f, v in _fields(b):
        if f == 1:
            return v.decode()
        if f == 2:
            return struct.unpack("<f", v)[0]
        if f == 3:
            return struct.unpack("<d", v)[0]
        if f in (4, 5):
            return v
        if f == 6:
            return (v >> 1) ^ -(v & 1)
        if f == 7:
            return bool(v)
    return None


def mvt_features(pbf: bytes) -> List[dict]:
    """Propriétés des entités d'une tuile vectorielle (toutes couches, géométries ignorées)."""
    if pbf[:2] == b"\x1f\x8b":
        pbf = gzip.decompress(pbf)
    out = []
    for f, layer in _fields(pbf):
        if f != 3:
            continue
        keys, values, feats = [], [], []
        for g, v in _fields(layer):
            if g == 3:
                keys.append(v.decode())
            elif g == 4:
                values.append(_mvt_value(v))
            elif g == 2:
                feats.append(v)
        for feat in feats:
            tags = []
            for g, v in _fields(feat):
                if g == 2:
                    j = 0
                    while j < len(v):
                        t, j = _varint(v, j)
                        tags.append(t)
            out.append({keys[tags[k]]: values[tags[k + 1]] for k in range(0, len(tags), 2)})
    return out


# ---------------------------------------------------------------------------
# Caméras (champ ``sensor`` des entrées)
# ---------------------------------------------------------------------------

#: Caméra de prise de vue d'après les métadonnées publiées par chaque fournisseur ; « probable » quand
#: elle s'en déduit sans y être écrite. Sources absentes : caméra non publiée, champ laissé vide.
SENSORS = {
    "ign_bdortho": ("Vexcel UltraCam Eagle Mark 3 (probable : caméras de l'IGN pour la BD ORTHO et le PCRS "
                    "depuis 2019-2020, focale 120 mm ; non indiqué dans les métadonnées)"),
    "lyon_2023": ("Vexcel UltraCam Osprey 4.1 et Vexcel UltraCam Eagle Mark 3 (vol de juillet-août 2023, "
                  "focale nadir 80 mm ; caméra de chaque cliché non précisée ; secteur du mont Verdun : "
                  "UltraCam Eagle Mark 3, focale 120 mm, septembre 2024)"),
    "swissimage_ads80": "Leica ADS80 (capteur à barrettes, focale 65 mm ; swisstopo jusqu'en 2016)",
    "swissimage_ads100": "Leica ADS100 (capteur à barrettes, focale 120 mm ; swisstopo 2017-2025)",
    "swissimage_dmc4s": "Leica DMC-4S (deux caméras, focale 107 mm ; swisstopo depuis 2026)",
    "bxl_2024": "Vexcel UltraCam Eagle Mark 3 (focale 120 mm, vols des 20 et 21 septembre 2024)",
    "bxl_2020": "Vexcel UltraCam Eagle Mark 3 (focale 100 mm, vols des 13 et 14 septembre 2020, axe est-ouest)",
}


def swissimage_sensor(year: int) -> str:
    """Caméra de SWISSIMAGE pour une année de vol (swisstopo : ADS80 jusqu'en 2016, ADS100 de 2017 à 2025, DMC-4S ensuite)."""
    if year >= 2026:
        return SENSORS["swissimage_dmc4s"]
    return SENSORS["swissimage_ads100"] if year >= 2017 else SENSORS["swissimage_ads80"]


def _with_sensor(entry: dict, sensor: str) -> dict:
    """Ajoute ``sensor`` à une entrée s'il est connu (champ absent sinon)."""
    if sensor:
        entry["sensor"] = sensor
    return entry


# ---------------------------------------------------------------------------
# PCRS image (IGN)
# ---------------------------------------------------------------------------

def pcrs_tile_name(x: float, y: float) -> str:
    """Nom de la dalle PCRS qui contient le point Lambert-93 ``(x, y)`` (m)."""
    x0 = int(math.floor(x / PCRS_SIZE)) * PCRS_SIZE
    y0 = int(math.ceil(y / PCRS_SIZE)) * PCRS_SIZE
    if y0 == y:                                   # point sur le bord haut : dalle du dessus
        y0 += PCRS_SIZE
    return f"PCRS_{x0}_{y0}"


def _pcrs_corner(name: str) -> Tuple[int, int]:
    m = re.fullmatch(r"PCRS_(\d+)_(\d+)", name)
    if not m:
        raise ValueError(f"{name!r} : nom de dalle PCRS attendu, PCRS_<x>_<y>")
    return int(m.group(1)), int(m.group(2))


def pcrs_lookup(name: str) -> Optional[dict]:
    """
    URL de téléchargement d'une dalle PCRS et sa description, ``None`` si
    la dalle n'est pas diffusée sous licence ouverte.

    Returns
    -------
    dict or None
        ``name``, ``url``, ``date`` (vide si inconnue), ``producer`` (vide
        si inconnu), ``origin`` (``"index"`` ou ``"graphe"``).
    """
    x0, y0 = _pcrs_corner(name)
    lat, lon = lambert93_to_wgs84(x0 + PCRS_SIZE / 2, y0 - PCRS_SIZE / 2)
    n = 2 ** 16
    tx = int((lon + 180) / 360 * n)
    ty = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    feats = []
    for attempt in range(3):                      # tuile d'index vide : 404, parfois aussi à tort
        try:
            feats = mvt_features(_get(PCRS_INDEX.format(x=tx, y=ty)))
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
            time.sleep(3 if attempt < 2 else 0)
    for f in feats:
        if f.get("name") == name and f.get("url"):
            return {"name": name, "url": f["url"], "date": str(f.get("timestamp", "")), "producer": "",
                    "origin": "index"}
    cx, cy = x0 + PCRS_SIZE // 2, y0 - PCRS_SIZE // 2
    graph = json.loads(_get(PCRS_GRAPH.format(x0=cx - 1, y0=cy - 1, x1=cx + 1, y1=cy + 1)))
    for f in graph.get("features", []):
        p = f.get("properties", {})
        if p.get("licence") == "ouvert_lo" and p.get("diffusion_layer") == "PCRS.LAMB93":
            url = PCRS_GETMAP.format(x0=x0, y0=y0 - PCRS_SIZE, x1=x0 + PCRS_SIZE, y1=y0, name=name)
            return {"name": name, "url": url, "date": "", "producer": str(p.get("nom_acteur", "")),
                    "origin": "graphe"}
    return None


def download_pcrs(names: Iterable[str], dest: Path, log: Callable = print) -> List[dict]:
    """
    Télécharge des dalles PCRS dans ``dest`` (``<nom>.tif``) ; une dalle
    déjà présente n'est pas retéléchargée.

    Returns
    -------
    list of dict
        Une description par dalle diffusée (:func:`pcrs_lookup`, plus
        ``path``) ; les dalles non diffusées sont signalées par ``log`` et
        omises.
    """
    dest = Path(dest)
    out = []
    names = list(names)
    for k, name in enumerate(names, 1):
        rec = pcrs_lookup(name)
        if rec is None:
            log(f"[{k}/{len(names)}] {name} : non diffusée sous licence ouverte")
            continue
        path = dest / f"{name}.tif"
        if path.exists():
            status = "déjà présente"
        else:
            x0, y0 = _pcrs_corner(name)
            bounds = (x0, y0 - PCRS_SIZE, x0 + PCRS_SIZE, y0)
            t0 = time.time()
            _fetch(rec["url"], path, lambda p: _check_raster(p, (PCRS_PIXELS, PCRS_PIXELS), 2154, bounds, True))
            status = f"téléchargée ({path.stat().st_size / 1e6:.0f} Mo, {time.time() - t0:.0f} s)"
        log(f"[{k}/{len(names)}] {name} ({rec['origin']}) : {status}")
        out.append(dict(rec, path=path))
    return out


#: Producteurs dont l'index de téléchargement PCRS renvoie vers leur propre service (motif de l'URL → description
#: d'après leur fiche de métadonnées) ; la date de l'index est celle de la publication, pas de la prise de vue.
PCRS_PRODUCERS = {
    "websig.agglo-haguenau.fr": {
        "prefix": "haguenau_2025",
        "collection": "Orthophotographie PCRS 2025, Communauté d'Agglomération de Haguenau",
        "source": "Communauté d'Agglomération de Haguenau",
        "url": "https://www.datagrandest.fr/geonetwork/srv/api/records/4b3b47d8-e7d1-4f4e-81fa-3dc3e47235e2",
        "licence": "Licence Ouverte v2.0 (Etalab)",
        "attribution": "Communauté d'Agglomération de Haguenau – orthophotographie PCRS 2025",
        "place": "CA de Haguenau", "date": "2025-08-08", "platform": "avion",
        "notes": ("Prise de vue les 8 et 9 août 2025 (fiche DataGrandEst) ; dalle servie par le WMS de la CA "
                  "(couche CAH-ORTHO_PCRS_AOUT_2025) d'après l'index PCRS ; la forêt au nord du territoire vient "
                  "de la BD ORTHO de l'IGN (20 cm, pas 5 cm).")},
}


def pcrs_producer(url: str) -> Optional[dict]:
    """Description du producteur d'une dalle PCRS servie hors Géoplateforme (:data:`PCRS_PRODUCERS`), sinon ``None``."""
    host = urllib.parse.urlparse(url).hostname or ""
    return next((v for k, v in PCRS_PRODUCERS.items() if host == k), None)


def pcrs_entry(rec: dict, file: str, **extra) -> dict:
    """Entrée de catalogue d'une dalle PCRS (``file`` relatif au dossier des images)."""
    notes = "Dalle 4000 × 4000 ; nom = coordonnées Lambert-93 (EPSG:2154) du coin haut gauche, en mètres."
    if rec.get("origin") == "graphe":
        notes += (" Absente de l'index de téléchargement ; licence ouverte et producteur ("
                  f"{rec.get('producer', '')}) d'après le graphe PCRS de l'ANCT ; date non fournie.")
    e = {"name": rec["name"].lower(), "file": file, "collection": "PCRS image", "source": "IGN",
         "url": "https://cartes.gouv.fr/telechargement/IGNF_PCRS", "licence": "Licence Ouverte (Etalab)",
         "attribution": "IGN – PCRS image", "gsd": 0.05, "place": "France (Lambert-93)", "date": rec.get("date", ""),
         "notes": notes, "encoding": "srgb", "download": rec["url"]}
    prod = pcrs_producer(rec["url"])
    if prod:
        x0, y0 = _pcrs_corner(rec["name"])
        e.update({k: v for k, v in prod.items() if k not in ("notes", "prefix")})
        e["name"] = f"{prod['prefix']}_{x0}_{y0}"
        e["notes"] = f"{notes} {prod['notes']}"
        e["bands"] = _RGB
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Orthophotoplan de Toulouse Métropole
# ---------------------------------------------------------------------------

def toulouse_tile_name(x: float, y: float, year: int) -> str:
    """Nom de la dalle de l'orthophotoplan ``year`` qui contient le point CC43 ``(x, y)`` (m)."""
    (ox, oy), (w, h) = TLSE_ORIGIN, TLSE_SIZE
    x0 = ox + math.floor((x - ox) / w) * w
    y0 = oy + math.ceil((y - oy) / h) * h
    if y0 == y:
        y0 += h
    return f"ORT_{year}_{int(x0)}_{int(y0)}"


def _tlse_parts(name: str) -> Tuple[int, int, int]:
    m = re.fullmatch(r"ORT_(\d{4})_(\d+)_(\d+)", name)
    if not m:
        raise ValueError(f"{name!r} : nom de dalle attendu, ORT_<année>_<x>_<y>")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def toulouse_bounds(name: str) -> Tuple[float, float, float, float]:
    """Emprise (gauche, bas, droite, haut) d'une dalle, en CC43 (m)."""
    _, x0, y0 = _tlse_parts(name)
    return x0, y0 - TLSE_SIZE[1], x0 + TLSE_SIZE[0], y0


def toulouse_lookup(name: str) -> Optional[dict]:
    """
    Lien de téléchargement (JPEG 2000) d'une dalle de l'orthophotoplan,
    ``None`` si elle n'existe pas.

    Returns
    -------
    dict or None
        ``name``, ``year``, ``url``, ``date``.
    """
    year, _, _ = _tlse_parts(name)
    query = urllib.parse.urlencode({"where": f'num_dalle="{name}"', "limit": 1})
    try:
        data = json.loads(_get(f"{TLSE_API.format(year=year)}?{query}"))
    except urllib.error.HTTPError as exc:
        if exc.code in (400, 404):
            raise ValueError(f"orthophotoplan {year} : jeu de données absent ou sans champ num_dalle / lien_image "
                             f"(seuls les millésimes à dalles JPEG 2000, 2022 et 2024, sont pris en charge)") from exc
        raise
    for r in data.get("results", []):
        if r.get("num_dalle") != name:
            continue
        if not r.get("lien_image"):
            raise ValueError(f"orthophotoplan {year} : dalles sans lien JPEG 2000 (lien_image) ; seuls les "
                             f"millésimes 2022 et 2024 sont pris en charge")
        return {"name": name, "year": year, "url": r["lien_image"], "date": TLSE_DATES.get(year, str(year))}
    return None


def download_toulouse(names: Iterable[str], dest: Path, log: Callable = print) -> List[dict]:
    """
    Télécharge des dalles de l'orthophotoplan (``<nom>.jp2``, près de
    300 Mo chacune) dans ``dest`` ; une dalle déjà présente n'est pas
    retéléchargée.

    Returns
    -------
    list of dict
        Une description par dalle (:func:`toulouse_lookup`, plus ``path``).
    """
    dest = Path(dest)
    out = []
    names = list(names)
    for k, name in enumerate(names, 1):
        rec = toulouse_lookup(name)
        if rec is None:
            log(f"[{k}/{len(names)}] {name} : absente du portail")
            continue
        path = dest / f"{name}.jp2"
        if path.exists():
            status = "déjà présente"
        else:
            t0 = time.time()
            _fetch(rec["url"], path, lambda p: _check_raster(p, TLSE_PIXELS, 3943, toulouse_bounds(name)))
            status = f"téléchargée ({path.stat().st_size / 1e6:.0f} Mo, {time.time() - t0:.0f} s)"
        log(f"[{k}/{len(names)}] {name} : {status}")
        out.append(dict(rec, path=path))
    return out


def toulouse_entry(rec: dict, name: str, file: str, place: str = "", source_tile: str = "", **extra) -> dict:
    """Entrée de catalogue d'une dalle de l'orthophotoplan ou d'un de ses extraits."""
    year = rec["year"]
    notes = "RGF93 CC43 (EPSG:3943)."
    if source_tile:
        notes = f"Extrait de la dalle {source_tile} de l'orthophotoplan (RGF93 CC43, EPSG:3943)."
    e = {"name": name, "file": file, "collection": f"Orthophotoplan {year}", "source": "Toulouse Métropole",
         "url": TLSE_PAGE.format(year=year), "licence": "Licence Ouverte v2.0 (Etalab)",
         "attribution": f"Toulouse Métropole – Orthophotoplan {year}", "gsd": 0.05, "place": place or "Toulouse Métropole",
         "date": rec.get("date", ""), "platform": "avion", "notes": notes, "encoding": "srgb", "download": rec["url"]}
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# DataGrandEst
# ---------------------------------------------------------------------------

DGE_FTP = "https://ftp.datagrandest.fr/opendata/"
DGE_RECORD = "https://www.datagrandest.fr/geonetwork/srv/api/records/{}"
# Orthophotographies à 5 cm dont la fiche DataGrandEst donne la Licence Ouverte v2.0 (COG lisibles par fenêtres).
DGE_SOURCES = {
    "nancy_2023": {"path": "metropole-nancy/Nancy_2023_5cm_L93.cog", "year": 2023, "gsd": 0.05,
                   "producer": "Métropole du Grand Nancy", "record": "ORTHO_2023_ECW", "place": "Grand Nancy",
                   "compression": "LZW (sans perte)"},
    "nancy_2022": {"path": "metropole-nancy/orthophoto_grandnancy_2022_5cm_l93_cog.tif", "year": 2022,
                   "gsd": 0.05, "producer": "Métropole du Grand Nancy", "record": "ORTHO_2022_ECW",
                   "place": "Grand Nancy", "compression": "JPEG YCbCr qualité 90 (avec perte)"},
    "metz_2022": {"path": "metropole-metz/ortho_metz_2022_5cm_COG.tif", "year": 2022, "gsd": 0.05,
                  "producer": "Eurométropole de Metz",
                  "record": "metzmetropole_fdp_ort_2022_5cm_79278b0234a86c4e765c3e4808a0f5f7", "place": "Metz",
                  "compression": "JPEG YCbCr qualité 90 (avec perte)"},
    # Ortho 2024 (25 juin) actualisée le 28 avril 2025 sur un tiers de la zone urbanisée : seuls les extraits
    # entièrement dans les emprises publiées de la mise à jour (``zones``) sont de 2025.
    "nancy_2025": {"path": "metropole-nancy/Photo_aerienne_2025/ECW_L93/GrandNancy_2024-MAJ_2025-RVB_5cm_L93_cog.tif",
                   "year": 2025, "date": "2025-04-28", "gsd": 0.05, "producer": "Métropole du Grand Nancy",
                   "record": "1751355133512-1", "place": "Grand Nancy",
                   "compression": "JPEG YCbCr qualité 90 (avec perte), COG tiré d'un ECW",
                   "zones": "metropole-nancy/Photo_aerienne_2025/Emprises_maj_2025.zip"},
}
DGE_BDORTHO_BANDS = {"irc": ["nir", "red", "green"], "rvb": ["red", "green", "blue"]}


def dge_source(source: str) -> dict:
    """
    Description d'une source DataGrandEst : une clé de :data:`DGE_SOURCES`,
    ou ``bdortho_<irc|rvb>_d<département>_<année>`` pour les mosaïques COG
    départementales de la BD ORTHO à 20 cm (IGN, diffusées par
    DataGrandEst ; IRC : canaux proche infrarouge, rouge, vert, dans cet
    ordre).
    """
    if source in DGE_SOURCES:
        return dict(DGE_SOURCES[source], key=source, url=DGE_FTP + DGE_SOURCES[source]["path"],
                    bands=DGE_BDORTHO_BANDS["rvb"])
    m = re.fullmatch(r"bdortho_(irc|rvb)_d(\d{2})_(\d{4})", source)
    if not m:
        raise ValueError(f"{source!r} : source DataGrandEst inconnue ({', '.join(DGE_SOURCES)}, "
                         f"ou bdortho_<irc|rvb>_d<département>_<année>)")
    kind, dept, year = m.group(1), m.group(2), int(m.group(3))
    path = f"ign/bd-ortho/{dept}/ortho_{kind}_d{dept}_{year}.cog.tif"
    return {"key": source, "path": path, "url": DGE_FTP + path, "year": year, "gsd": 0.2, "producer": "IGN",
            "record": f"FR-200052264-IGNF_ORTHOHR_{kind.upper()}_LAMB93_D{dept}_{year}",
            "place": f"département {dept}", "compression": "JPEG YCbCr qualité 90 (avec perte)",
            "bands": DGE_BDORTHO_BANDS[kind]}


def dge_bdortho_bounds(x_km: int, y_km: int) -> Tuple[int, int, int, int]:
    """Emprise Lambert-93 d'une dalle BD ORTHO de 1 km (``x_km``, ``y_km`` : coin haut gauche, en km)."""
    return x_km * 1000, (y_km - 1) * 1000, (x_km + 1) * 1000, y_km * 1000


def dge_extract(source: str, dest: Path, *, center: Optional[Tuple[float, float]] = None, size: Optional[int] = None,
                tile_km: Optional[Tuple[int, int]] = None) -> Path:
    """
    Extrait d'une source DataGrandEst lu à distance : carré de ``size``
    pixels centré sur ``center`` (coordonnées de la source), ou dalle
    BD ORTHO de 1 km ``tile_km`` (5000 × 5000 pixels). Refusé si plus de
    1 % des pixels sont blancs (hors de la zone couverte).
    """
    src = dge_source(source)
    if tile_km is not None:
        return extract_bounds(src["url"], dge_bdortho_bounds(*tile_km), dest, max_white=0.01)
    if center is None or size is None:
        raise ValueError("dge_extract : center et size, ou tile_km")
    if src.get("zones"):
        if not square_in_polygons(dge_zones(source), center, size * src["gsd"] / 2):
            raise ValueError(f"{source} : l'extrait de {size} pixels centré en {center} sort des emprises de "
                             f"{src['year']} ({src['zones']})")
    return extract(src["url"], center, size, dest, max_white=0.01)


def dge_zones(source: str) -> List[List[List[Tuple[float, float]]]]:
    """Polygones des emprises de validité d'une source (zip de shapefile ``zones`` de :data:`DGE_SOURCES`)."""
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(_get(DGE_FTP + dge_source(source)["zones"]))) as z:
        shp = [n for n in z.namelist() if n.lower().endswith(".shp")]
        if len(shp) != 1:
            raise ValueError(f"{source} : un fichier .shp attendu dans les emprises, trouvé {shp}")
        return shp_polygons(z.read(shp[0]))


def dge_entry(source: str, name: str, file: str, place: str = "", **extra) -> dict:
    """Entrée de catalogue d'un extrait d'une source DataGrandEst."""
    src = dge_source(source)
    ign = src["producer"] == "IGN"
    kind = "IRC" if src["bands"][0] == "nir" else "RVB"
    e = {"name": name, "file": file,
         "collection": f"BD ORTHO {kind} {src['year']}" if ign else f"Orthophotographie {src['year']} ({src['producer']})",
         "source": src["producer"] if not ign else "IGN, diffusion DataGrandEst",
         "url": DGE_RECORD.format(src["record"]),
         "licence": "Licence Ouverte (Etalab)" if ign else "Licence Ouverte v2.0 (Etalab)",
         "attribution": f"IGN – BD ORTHO {kind} {src['year']}, via DataGrandEst" if ign
         else f"{src['producer']} – orthophotographie {src['year']}, via DataGrandEst",
         "gsd": src["gsd"], "place": place or src["place"], "date": src.get("date", str(src["year"])),
         "notes": (f"Extrait de {src['path']} (DataGrandEst) ; compression de la source : {src['compression']}."
                   + (" Entièrement dans les emprises de la mise à jour (pixels de cette date)." if src.get("zones")
                      else "")),
         "encoding": "srgb", "download": src["url"], "bands": src["bands"]}
    _with_sensor(e, SENSORS["ign_bdortho"] if ign and src["year"] >= 2021 else "")
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Métropole de Lyon (CRAIG 2023, DataGrandLyon 2018)
# ---------------------------------------------------------------------------

CRAIG_DALLES = ("https://opendata@drive.opendata.craig.fr/public.php/webdav/3d/2023_grand_lyon/03_Orthophoto/"
                "02_Dalles_ortho5cm/")       # partage public « opendata » (identifiant sans mot de passe)
GRANDLYON_FILES = "https://data.grandlyon.com/files/grandlyon/imagerie/"
_RGB, _IRC = ["red", "green", "blue"], ["nir", "red", "green"]
# Dalles lues par fenêtres. 2023 : 200 m, 4000 × 4000, Lambert-93, nom = coin haut gauche en hm ;
# 2018 : 1 km, 12 500 × 12 500, CC46, nom = coin bas gauche en km. IRC : proche infrarouge, rouge, vert.
LYON_SOURCES = {
    "lyon_2023_rvb": {"year": 2023, "gsd": 0.05, "epsg": 2154, "tile": 200, "pixels": 4000, "bands": _RGB,
                      "url": CRAIG_DALLES + "RVB/{x}-{y}_RVB.tif", "corner": "haut_hm",
                      "producer": "Métropole de Lyon et CRAIG", "compression": "deflate (sans perte)",
                      "page": "https://www.data.gouv.fr/datasets/orthophotographie-couleur-5-cm-grand-lyon-pva-ete-2023"},
    "lyon_2023_irc": {"year": 2023, "gsd": 0.05, "epsg": 2154, "tile": 200, "pixels": 4000, "bands": _IRC,
                      "url": CRAIG_DALLES + "IRC/{x}-{y}_IRC.tif", "corner": "haut_hm",
                      "producer": "Métropole de Lyon et CRAIG", "compression": "deflate (sans perte)",
                      "page": "https://www.data.gouv.fr/datasets/6836523e18d64a73d170839a"},
    "lyon_2018_rvb": {"year": 2018, "gsd": 0.08, "epsg": 3946, "tile": 1000, "pixels": 12500, "bands": _RGB,
                      "url": GRANDLYON_FILES + "ortho2018/ortho/tiff/1km_8cm_CC46/{x}_{y}_08_CC46.tif",
                      "corner": "bas_km", "producer": "Métropole de Lyon", "compression": "aucune",
                      "page": "https://www.data.gouv.fr/datasets/655d379340e3679efa8254f0"},
    "lyon_2018_irc": {"year": 2018, "gsd": 0.08, "epsg": 3946, "tile": 1000, "pixels": 12500, "bands": _IRC,
                      "url": GRANDLYON_FILES + "ortho2018/infrarouge/GeoTiff_YcBcR/1km_8cm_CC46/{x}_{y}_08_IR_CC46.tif",
                      "corner": "bas_km", "producer": "Métropole de Lyon", "compression": "JPEG YCbCr (avec perte)",
                      "page": "https://www.data.gouv.fr/datasets/655d37e46d84f7f19ea24156"},
}


def lyon_tile(source: str, x: float, y: float) -> Tuple[str, Tuple[float, float, float, float]]:
    """URL et emprise (gauche, bas, droite, haut) de la dalle de ``source`` contenant le point (x, y)."""
    src = LYON_SOURCES[source]
    t = src["tile"]
    left, bottom = math.floor(x / t) * t, math.floor(y / t) * t
    if src["corner"] == "haut_hm":
        url = src["url"].format(x=left // 100, y=(bottom + t) // 100)
    else:
        url = src["url"].format(x=left // 1000, y=bottom // 1000)
    return url, (left, bottom, left + t, bottom + t)


def lyon_extract(source: str, dest: Path, center: Tuple[float, float], size: int) -> Path:
    """
    Extrait ``size`` × ``size`` centré sur ``center`` (coordonnées de la
    source), lu par fenêtres dans la dalle qui le contient ; l'extrait
    doit tenir dans cette dalle.
    """
    src = LYON_SOURCES[source]
    url, (l, b, r, t) = lyon_tile(source, *center)
    half = size * src["gsd"] / 2
    if not (l + half <= center[0] <= r - half and b + half <= center[1] <= t - half):
        raise ValueError(f"{source} : l'extrait de {size} pixels centré en {center} déborde de la dalle {url}")
    with _open(url) as d:
        if d.crs is None or d.crs.to_epsg() != src["epsg"] or abs(d.res[0] - src["gsd"]) > 1e-6:
            raise ValueError(f"{url} : EPSG:{src['epsg']} à {src['gsd']} m attendu")
    return extract(url, center, size, dest, max_white=0.01)


def lyon_entry(source: str, name: str, file: str, place: str = "Métropole de Lyon", **extra) -> dict:
    """Entrée de catalogue d'un extrait d'une source de :data:`LYON_SOURCES`."""
    src = LYON_SOURCES[source]
    kind = "IRC" if src["bands"][0] == "nir" else "RVB"
    e = {"name": name, "file": file, "collection": f"Orthophotographie {kind} {src['year']} de la Métropole de Lyon",
         "source": src["producer"], "url": src["page"], "licence": "Licence Ouverte v2.0 (Etalab)",
         "attribution": f"{src['producer']} – orthophotographie {kind} {src['year']}", "gsd": src["gsd"],
         "place": place, "date": str(src["year"]), "platform": "avion",
         "notes": f"Extrait d'une dalle (EPSG:{src['epsg']}) ; compression de la source : {src['compression']}.",
         "encoding": "srgb", "download": lyon_tile(source, *extra["center"])[0] if "center" in extra else src["url"],
         "bands": src["bands"]}
    _with_sensor(e, SENSORS["lyon_2023"] if src["year"] == 2023 else "")
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Département des Hauts-de-Seine
# ---------------------------------------------------------------------------

HDS_API = ("https://opendata.hauts-de-seine.fr/api/explore/v2.1/catalog/datasets/"
           "fr-229200506-orthophotographie-{year}/records")
HDS_PAGE = "https://opendata.hauts-de-seine.fr/explore/dataset/fr-229200506-orthophotographie-{year}/"
HDS_SOURCES = {2018: {"gsd": 0.08, "epsg": 3949, "pixels": 12500, "date": "2018-05"}}   # prise de vue 4 et 6 mai 2018


def hds_tile_name(x: float, y: float) -> str:
    """Dalle de 1 km contenant (x, y) en CC49 : ``<xmin>_<ymax>`` en km."""
    return f"{math.floor(x / 1000)}_{math.floor(y / 1000) + 1}"


def hds_lookup(tile: str, year: int = 2018) -> Optional[str]:
    """URL du zip (JPEG + .jgw) de la dalle ``tile`` (``<xmin>_<ymax>`` en km), ``None`` si absente."""
    q = urllib.parse.urlencode({"where": f'dalle="{tile}"', "limit": 1})
    res = json.loads(_get(f"{HDS_API.format(year=year)}?{q}"))["results"]
    if not res or not res[0].get("fichier_image"):
        return None
    return res[0]["fichier_image"]["url"]


def hds_extract(tile: str, extracts: Iterable[Tuple[str, Tuple[float, float], int]], dest: Path,
                year: int = 2018, log: Callable = print) -> List[Path]:
    """
    Télécharge le zip de la dalle (≈ 30 Mo), vérifie le JPEG (taille,
    emprise d'après son .jgw), en tire les extraits ``(nom, centre CC49,
    taille)`` en GeoTIFF (EPSG:3949 ajouté : le JPEG n'en porte pas), puis
    efface la dalle.
    """
    import shutil
    import tempfile
    import zipfile

    src = HDS_SOURCES[year]
    url = hds_lookup(tile, year)
    if url is None:
        raise ValueError(f"dalle {tile} absente de l'orthophotographie {year} des Hauts-de-Seine")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".hds_", dir=dest))
    try:
        zpath = work / "dalle.zip"
        zpath.write_bytes(_get(url, timeout=600))
        stem = f"ORT_{year}_{tile}"
        with zipfile.ZipFile(zpath) as z:
            for ext in (".jpg", ".jgw"):                 # membres attendus seulement
                (work / f"{stem}{ext}").write_bytes(z.read(f"{stem}{ext}"))
        x, ymax = (int(v) * 1000 for v in tile.split("_"))
        n = src["pixels"]
        with _open(work / f"{stem}.jpg") as d:
            b = d.bounds
            if (d.width, d.height) != (n, n) or max(abs(b.left - x), abs(b.top - ymax)) > 0.1:
                raise ValueError(f"{stem} : {d.width} × {d.height}, coin ({b.left}, {b.top}) ; attendu {n} × {n} "
                                 f"en ({x}, {ymax})")
        out = []
        for name, center, size in extracts:
            out.append(extract(work / f"{stem}.jpg", center, size, dest / f"{name}.tif", max_white=0.01,
                               crs=f"EPSG:{src['epsg']}"))
            log(f"extrait {name} : {out[-1]}")
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


def hds_entry(name: str, file: str, tile: str, year: int = 2018, place: str = "Hauts-de-Seine", **extra) -> dict:
    """Entrée de catalogue d'un extrait de l'orthophotographie des Hauts-de-Seine."""
    src = HDS_SOURCES[year]
    e = {"name": name, "file": file, "collection": f"Orthophotographie {year} des Hauts-de-Seine",
         "source": "Département des Hauts-de-Seine", "url": HDS_PAGE.format(year=year),
         "licence": "Licence Ouverte (Etalab)", "attribution": f"Département des Hauts-de-Seine – orthophotographie {year}",
         "gsd": src["gsd"], "place": place, "date": src["date"], "platform": "avion",
         "notes": (f"Extrait de la dalle ORT_{year}_{tile} (1 km, JPEG avec perte, qualité ≈ 80 d'après sa table de "
                   f"quantification), RGF93 CC49 (EPSG:{src['epsg']})."),
         "encoding": "srgb", "download": HDS_PAGE.format(year=year), "bands": _RGB}
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# swisstopo (SWISSIMAGE 10 cm)
# ---------------------------------------------------------------------------

SWISSIMAGE_ITEM = "https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissimage-dop10/items/{}"
SWISSIMAGE_PAGE = "https://www.swisstopo.admin.ch/en/orthoimage-swissimage-10"
SWISSIMAGE_TERMS = "https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices"


def swissimage_tile(x: float, y: float, year: int) -> str:
    """Dalle SWISSIMAGE de 1 km contenant (x, y) en MN95 (EPSG:2056) : nom = coin bas gauche en km."""
    return f"swissimage-dop10_{year}_{math.floor(x / 1000)}-{math.floor(y / 1000)}"


def swissimage_lookup(tile: str) -> Optional[dict]:
    """URL du COG à 10 cm de la dalle (API STAC de swisstopo), ``None`` si le millésime ne la couvre pas."""
    try:
        item = json.loads(_get(SWISSIMAGE_ITEM.format(tile)))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    assets = [a for a in item["assets"].values() if abs(float(a.get("eo:gsd", 0)) - 0.1) < 1e-9]
    if not assets:
        return None
    return {"tile": tile, "url": assets[0]["href"], "year": int(tile.split("_")[1])}


def swissimage_extract(year: int, dest: Path, center: Tuple[float, float], size: int) -> Tuple[Path, List[str]]:
    """
    Extrait ``size`` × ``size`` centré sur ``center`` (MN95), lu par
    fenêtres dans le COG de la dalle qui le contient. Rend le chemin et les
    bandes : R, V, B (2017–2025, JPEG qualité 95) ou R, V, B, proche
    infrarouge (dès 2026, sans perte, ortho vraie).
    """
    from rasterio.enums import ColorInterp

    rec = swissimage_lookup(swissimage_tile(*center, year))
    if rec is None:
        raise ValueError(f"SWISSIMAGE {year} : pas de dalle en {center}")
    with _open(rec["url"]) as d:
        if d.crs is None or d.crs.to_epsg() != 2056 or abs(d.res[0] - 0.1) > 1e-6:
            raise ValueError(f"{rec['url']} : EPSG:2056 à 0,1 m attendu ({d.crs}, {d.res[0]} m)")
        nir = d.count >= 4 and d.colorinterp[3] == ColorInterp.nir
    bands = ["red", "green", "blue"] + (["nir"] if nir else [])
    return extract(rec["url"], center, size, dest, max_white=0.01, nir=nir), bands


def swissimage_entry(year: int, name: str, file: str, bands: List[str], place: str = "Suisse", **extra) -> dict:
    """Entrée de catalogue d'un extrait de SWISSIMAGE 10 cm."""
    nir = "nir" in bands
    tile = swissimage_tile(*extra["center"], year) if "center" in extra else ""
    e = {"name": name, "file": file, "collection": f"SWISSIMAGE 10 cm {year}", "source": "Office fédéral de topographie swisstopo",
         "url": SWISSIMAGE_PAGE, "licence": "Conditions d'utilisation des géodonnées gratuites de swisstopo (OGD)",
         "attribution": "©swisstopo", "gsd": 0.1, "place": place, "date": str(year), "platform": "avion",
         "notes": (f"Extrait de la dalle {tile} (MN95, EPSG:2056) ; "
                   + ("R, V, B, proche infrarouge, sans perte, ortho vraie." if nir else "R, V, B, JPEG qualité 95.")
                   + f" Conditions : {SWISSIMAGE_TERMS}"),
         "encoding": "srgb", "download": swissimage_lookup(tile)["url"] if tile else SWISSIMAGE_PAGE, "bands": bands}
    _with_sensor(e, swissimage_sensor(year))
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Pays-Bas : Beeldmateriaal.nl (orthophotos de printemps, haute résolution)
# ---------------------------------------------------------------------------

NL_INDEX = "https://fsn1.your-objectstorage.com/hwh-portal/20230609_tmp/links/nationaal/Nederland/{}.json"
NL_PAGE = "https://www.beeldmateriaal.nl/dataroom"
# Index GeoJSON du portail https://basisdata.nl/hwh-portal/download/ : une dalle de 1 km par entrée (URL,
# taille, sha256, emprise en RD New, EPSG:28992). Dalles JPEG YCbCr (avec perte). 2025 : 5 cm sur les blocs 3 à 5
# (vol couplé au lidar AHN), 8 cm ailleurs ; 2024 et 2026 : 8 cm. CIR : proche infrarouge, rouge, vert.
NL_SOURCES = {
    "nl_2025_rgb": {"index": "BM_HRL2025O_RGB_TIF", "year": 2025, "bands": _RGB, "date": "2025-01/2025-06"},
    "nl_2025_cir": {"index": "BM_HRL2025O_CIR_TIF", "year": 2025, "bands": _IRC, "date": "2025-01/2025-06"},
    "nl_2026_rgb": {"index": "BM_HRL2026O_RGB_TIF", "year": 2026, "bands": _RGB, "date": "2026"},
    "nl_2026_cir": {"index": "BM_HRL2026O_CIR_TIF", "year": 2026, "bands": _IRC, "date": "2026"},
    "nl_2024_rgb": {"index": "BM_HRL2024O_TIF", "year": 2024, "bands": _RGB, "date": "2024"},
}


def nl_index(source: str, cache: Optional[Path] = None) -> List[dict]:
    """
    Dalles ``.tif`` de l'index d'une source de :data:`NL_SOURCES` :
    ``{"url", "size", "sha256", "bounds"}`` (gauche, bas, droite, haut en
    RD New). ``cache`` : dossier où garder l'index (20 à 40 Mo).
    """
    name = NL_SOURCES[source]["index"]
    path = Path(cache) / f"{name}.json" if cache else None
    if path is not None and path.exists():
        raw = path.read_bytes()
    else:
        raw = _get(NL_INDEX.format(name), timeout=600)
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    out = []
    for f in json.loads(raw)["features"]:
        props = f["properties"]
        if not props["file"].endswith(".tif"):                # l'index liste aussi les .aux.xml
            continue
        ring = f["geometry"]["coordinates"][0]
        xs, ys = [c[0] for c in ring], [c[1] for c in ring]
        out.append({"url": props["file"], "size": props.get("size"), "sha256": props.get("sha256"),
                    "bounds": (min(xs), min(ys), max(xs), max(ys))})
    return out


def nl_find(tiles: List[dict], x: float, y: float) -> Optional[dict]:
    """Dalle de l'index contenant (x, y) (emprise de l'index, les noms ne suivent pas la même convention selon l'année)."""
    for t in tiles:
        l, b, r, u = t["bounds"]
        if l <= x < r and b <= y < u:
            return t
    return None


def nl_extract(source: str, dest: Path, center: Tuple[float, float], size: int,
               tiles: Optional[List[dict]] = None, cache: Optional[Path] = None) -> Tuple[Path, float]:
    """
    Extrait ``size`` × ``size`` centré sur ``center`` (RD New), lu par
    fenêtres dans la dalle qui le contient ; rend le chemin et le GSD lu
    dans la dalle (5 ou 8 cm).
    """
    tiles = tiles if tiles is not None else nl_index(source, cache)
    t = nl_find(tiles, *center)
    if t is None:
        raise ValueError(f"{source} : pas de dalle en {center}")
    with _open(t["url"]) as d:
        if d.crs is None or d.crs.to_epsg() != 28992:
            raise ValueError(f"{t['url']} : EPSG:28992 attendu ({d.crs})")
        gsd = round(d.res[0], 4)
    half = size * gsd / 2
    l, b, r, u = t["bounds"]
    if not (l + half <= center[0] <= r - half and b + half <= center[1] <= u - half):
        raise ValueError(f"{source} : l'extrait de {size} pixels centré en {center} déborde de la dalle {t['url']}")
    return extract(t["url"], center, size, dest, max_white=0.01), gsd


def nl_entry(source: str, name: str, file: str, gsd: float, place: str = "Pays-Bas", **extra) -> dict:
    """Entrée de catalogue d'un extrait d'une source de :data:`NL_SOURCES`."""
    src = NL_SOURCES[source]
    kind = "CIR" if src["bands"][0] == "nir" else "RGB"
    e = {"name": name, "file": file, "collection": f"Beeldmateriaal {src['year']} orthoHR {kind}",
         "source": "Beeldmateriaal Nederland (Het Waterschapshuis, Kadaster)", "url": NL_PAGE,
         "licence": "CC-BY 4.0", "attribution": "Beeldmateriaal.nl (CC-BY 4.0)", "gsd": gsd, "place": place,
         "date": src["date"], "platform": "avion",
         "notes": (f"Extrait d'une dalle de 1 km (index {src['index']}), RD New (EPSG:28992) ; JPEG YCbCr (avec perte) ; "
                   "prise de vue de printemps, arbres sans feuilles."),
         "encoding": "srgb", "download": NL_INDEX.format(src["index"]), "bands": src["bands"]}
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Catalogne : ICGC, orthophoto locale à 10 cm
# ---------------------------------------------------------------------------

ICGC_LOCAL = "https://datacloud.icgc.cat/datacloud/orto-local/tif_unzip/"
ICGC_PAGE = "https://www.icgc.cat/en/Geoinformation-and-Maps/Data-and-products/Image/Local-orthophoto"
# Un COG par commune et par année (ETRS89 UTM 31N, EPSG:25831), 10 cm, JPEG YCbCr (avec perte), masque hors du
# territoire communal ; RVB, ou IRC (proche infrarouge, rouge, vert) aux mêmes emprises.


def icgc_local_url(kind: str, commune: str, year: int) -> str:
    """URL du COG de l'orthophoto locale ``kind`` (``rgb`` ou ``irc``) d'une commune (nom du fichier ICGC)."""
    if kind not in ("rgb", "irc"):
        raise ValueError("kind : 'rgb' ou 'irc'")
    return f"{ICGC_LOCAL}orto-local-{kind}-10cm-{commune}-{year}.tif"


def icgc_local_list() -> List[Tuple[str, str, int]]:
    """Orthophotos locales publiées : ``(kind, commune, année)``, d'après la liste du dossier."""
    html = _get(ICGC_LOCAL).decode("utf-8", "replace")
    return [(m.group(1), m.group(2), int(m.group(3)))
            for m in re.finditer(r"orto-local-(rgb|irc)-10cm-([a-z0-9-]+)-(\d{4})\.tif", html)]


def icgc_extract(kind: str, commune: str, year: int, dest: Path, center: Optional[Tuple[float, float]] = None,
                 size: int = 4096) -> Tuple[Path, Tuple[float, float]]:
    """
    Extrait ``size`` × ``size`` de l'orthophoto locale, centré sur
    ``center`` (EPSG:25831) ou, par défaut, sur le centre de l'image ;
    refusé si plus de 1 % des pixels sont hors du masque. Rend le chemin et
    le centre.
    """
    url = icgc_local_url(kind, commune, year)
    with _open(url) as d:
        if d.crs is None or d.crs.to_epsg() != 25831 or abs(d.res[0] - 0.1) > 1e-6:
            raise ValueError(f"{url} : EPSG:25831 à 0,1 m attendu")
        if center is None:
            center = d.xy(d.height // 2, d.width // 2)
    return extract(url, center, size, dest, max_white=0.01), tuple(center)


def icgc_entry(kind: str, commune: str, year: int, name: str, file: str, place: str = "", **extra) -> dict:
    """Entrée de catalogue d'un extrait de l'orthophoto locale de l'ICGC."""
    e = {"name": name, "file": file, "collection": f"Ortofoto local {kind.upper()} 10 cm {year} (ICGC)",
         "source": "Institut Cartogràfic i Geològic de Catalunya (ICGC)", "url": ICGC_PAGE, "licence": "CC-BY 4.0",
         "attribution": "Institut Cartogràfic i Geològic de Catalunya (ICGC), CC BY 4.0", "gsd": 0.1,
         "place": place or f"{commune} (Catalogne)", "date": str(year), "platform": "avion",
         "notes": f"Extrait de orto-local-{kind}-10cm-{commune}-{year}.tif (EPSG:25831) ; JPEG YCbCr (avec perte).",
         "encoding": "srgb", "download": icgc_local_url(kind, commune, year),
         "bands": _RGB if kind == "rgb" else _IRC}
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Région de Bruxelles-Capitale : orthophotos UrbIS (Paradigm)
# ---------------------------------------------------------------------------

BXL_FEED = "https://urbisdownload.datastore.brussels/atomfeed/{}-en.xml"
BXL_PAGE = "https://datastore.brussels/web/data/dataset/{}"
# Flux Atom INSPIRE d'un jeu « Orthophoto - <année> (axe) » ; 2024 : deux jeux, prises de vue d'axe nord-sud et
# est-ouest. Dalles de 1 km à 5 cm (20 000 × 20 000) en Lambert belge 72 (EPSG:31370), nom = coin bas gauche en km ;
# TIFF non compressé dans un zip (deflate), lu par fenêtres ; RGB, et « NIR » = proche infrarouge, rouge, vert.
# 2020 : 5 cm en ECW seulement (ondelettes, avec perte, ≈ 15:1), décodé par ecw2tiff après téléchargement de la dalle.
BXL_FEEDS = {"2024_ns": "791c9293-e20e-4189-8bdc-e73f8b2fa54c", "2024_eo": "0cddaccd-30e4-40a3-92ca-78bf3d8c88b3",
             "2023": "f32ea605-e11a-11ee-bcc0-00090ffe0001", "2020": "d98e2b91-cea0-4e2b-a188-cb3c1cd7fe83"}
# Licence par flux (fiche de métadonnées) : CC0 1.0 sauf 2020, publié sous CC-BY 4.0.
BXL_LICENCES = {"d98e2b91-cea0-4e2b-a188-cb3c1cd7fe83": "CC-BY 4.0"}


def bxl_tiles(feed: str) -> List[dict]:
    """
    Dalles à 5 cm d'un flux (clé de :data:`BXL_FEEDS` ou identifiant) :
    ``{"url", "x_km", "y_km", "kind", "date", "format"}``, ``format`` valant
    ``"tiff"`` ou ``"ecw"`` ; le TIFF (sans perte) est seul gardé quand la
    dalle est diffusée dans les deux formats.
    """
    xml = _get(BXL_FEED.format(BXL_FEEDS.get(feed, feed))).decode("utf-8", "replace")
    found: Dict[tuple, dict] = {}
    for m in re.finditer(r'href="([^"]*/(TIFF|ECW)/Ortho_31370_\2_(\d{3})(\d{3})_(\d{8})_5_(RGB|NIR)\.zip)"', xml,
                         re.IGNORECASE):
        t = {"url": m.group(1), "x_km": int(m.group(3)), "y_km": int(m.group(4)), "date": m.group(5),
             "kind": m.group(6).lower(), "format": m.group(2).lower()}
        key = (t["x_km"], t["y_km"], t["kind"])
        if key not in found or (t["format"] == "tiff" and found[key]["format"] == "ecw"):
            found[key] = t
    return list(found.values())


def bxl_find(tiles: List[dict], kind: str, center: Tuple[float, float]) -> Optional[dict]:
    """Dalle ``kind`` contenant ``center`` (EPSG:31370), ``None`` si absente."""
    xk, yk = math.floor(center[0] / 1000), math.floor(center[1] / 1000)
    match = [t for t in tiles if t["x_km"] == xk and t["y_km"] == yk and t["kind"] == kind]
    return match[0] if match else None


def bxl_extract(feed: str, kind: str, dest: Path, center: Tuple[float, float], size: int,
                tiles: Optional[List[dict]] = None) -> Tuple[Path, str]:
    """
    Extrait ``size`` × ``size`` (5 cm) centré sur ``center`` (EPSG:31370) ;
    rend le chemin et la date de prise de vue (AAAA-MM-JJ). TIFF : lu à
    distance dans le zip de la dalle ; ECW : dalle téléchargée, extrait
    décodé par :func:`ecw_extract`, dalle effacée.
    """
    tiles = tiles if tiles is not None else bxl_tiles(feed)
    t = bxl_find(tiles, kind, center)
    if t is None:
        raise ValueError(f"Bruxelles {feed} : pas de dalle {kind} en {center}")
    xk, yk = t["x_km"], t["y_km"]
    half = size * 0.05 / 2
    if not (xk * 1000 + half <= center[0] <= (xk + 1) * 1000 - half
            and yk * 1000 + half <= center[1] <= (yk + 1) * 1000 - half):
        raise ValueError(f"Bruxelles : l'extrait de {size} pixels centré en {center} déborde de la dalle {t['url']}")
    date = f"{t['date'][:4]}-{t['date'][4:6]}-{t['date'][6:]}"
    if t.get("format") == "ecw":
        geo = {"epsg": 31370, "gsd": 0.05, "origin": (xk * 1000, (yk + 1) * 1000), "pixels": (20000, 20000)}
        return ecw_extract(t["url"], center, size, Path(dest), geo, max_white=0.01), date
    # nom du TIFF dans le zip : celui du zip en 2024, autre en 2023 (UrbOrthoY23_…_8bit_LB72_U.tif) → lu dans le zip
    tifs = [m for m in zip_members(t["url"]) if m.lower().endswith((".tif", ".tiff"))]
    if len(tifs) != 1:
        raise ValueError(f"{t['url']} : un seul TIFF attendu dans le zip, trouvé {tifs}")
    path = f"/vsizip//vsicurl/{t['url']}/{tifs[0]}"
    with _open(path) as d:
        if d.crs is None or d.crs.to_epsg() != 31370 or abs(d.res[0] - 0.05) > 1e-6:
            raise ValueError(f"{t['url']} : EPSG:31370 à 0,05 m attendu")
    return extract(path, center, size, dest, max_white=0.01), date


def bxl_entry(feed: str, kind: str, name: str, file: str, date: str, place: str = "Bruxelles",
              fmt: str = "tiff", **extra) -> dict:
    """
    Entrée de catalogue d'un extrait des orthophotos de Bruxelles ; ``fmt``
    : format de la dalle source (``"tiff"`` ou ``"ecw"``, champ ``format``
    de :func:`bxl_tiles`).
    """
    fid = BXL_FEEDS.get(feed, feed)
    licence = BXL_LICENCES.get(fid, "CC0 1.0")
    axis = {"2024_ns": " (axe nord-sud)", "2024_eo": " (axe est-ouest)"}.get(feed, "")
    source = ("ECW (ondelettes, avec perte, ≈ 15:1) décodé par ecw2tiff" if fmt == "ecw"
              else "TIFF non compressé zippé (sans perte)")
    e = {"name": name, "file": file, "collection": f"Orthophoto {date[:4]}{axis}, Région de Bruxelles-Capitale",
         "source": "Paradigm (Région de Bruxelles-Capitale)", "url": BXL_PAGE.format(fid), "licence": licence,
         "attribution": ("Paradigm – Orthophoto Bruxelles (CC0)" if licence == "CC0 1.0"
                         else f"Paradigm – Orthophoto Bruxelles {date[:4]} ({licence})"), "gsd": 0.05,
         "place": place, "date": date, "platform": "avion",
         "notes": (f"Extrait d'une dalle de 1 km (Lambert belge 72, EPSG:31370), {source} ; "
                   + ("bandes proche infrarouge, rouge, vert." if kind == "nir" else "bandes R, V, B.")),
         "encoding": "srgb", "download": BXL_FEED.format(fid), "bands": _IRC if kind == "nir" else _RGB}
    _with_sensor(e, {"2024": SENSORS["bxl_2024"], "2020": SENSORS["bxl_2020"]}.get(date[:4], ""))
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Strasbourg : OrthoImage PSMV 2017 (Eurométropole de Strasbourg)
# ---------------------------------------------------------------------------

# Ortho vraie à 2,5 cm du périmètre sauvegardé (Grande Île, Neustadt), calculée sur le photomaillage 3D des vols du
# 18 octobre 2017 ; un ECW v2 de 1,1 Go (124 000 × 80 000, ≈ 27:1) dans un zip deflate. L'en-tête ne porte pas de
# projection (« LOCAL », datum RGF93) : CC48 (EPSG:3948) d'après le nom du fichier, vérifié sur la cathédrale.
STRAS_PSMV = {"url": ("https://s3.eu-west-2.wasabisys.com/ems-sgct-photomaillage/DATA/PSMV_2017/"
                      "ORTHOIMAGE_PSMV2017/ORTHOIMAGE_PSMV2017_CC48.zip"),
              "page": "https://data.strasbourg.eu/explore/dataset/orthoimage_psmv_2017/",
              "geo": {"epsg": 3948, "gsd": 0.025, "origin": (2049100.0, 7276800.0), "pixels": (124000, 80000),
                      "header_crs": False},
              "date": "2017-10-18"}


def strasbourg_extract(extracts: Iterable[Tuple[str, Tuple[float, float], int]], dest: Path,
                       log: Callable = print) -> List[Optional[Path]]:
    """
    Extraits ``(nom, centre CC48, taille)`` de l'OrthoImage PSMV 2017 :
    zip de 1 Go téléchargé une fois, extraits décodés par ecw2tiff
    (:func:`ecw_extracts`, extra ``[ecw]``), écrits dans ``dest/<nom>.tif``,
    zip effacé ; un extrait dont plus de 1 % des pixels sont blancs ou
    noirs (hors du périmètre) est signalé et rendu ``None``.
    """
    jobs = [(Path(dest) / f"{name}.tif", center, size) for name, center, size in extracts]
    return ecw_extracts(STRAS_PSMV["url"], jobs, STRAS_PSMV["geo"], max_white=0.01, log=log, skip_errors=True)


def strasbourg_entry(name: str, file: str, place: str = "Strasbourg", **extra) -> dict:
    """Entrée de catalogue d'un extrait de l'OrthoImage PSMV 2017 de Strasbourg."""
    e = {"name": name, "file": file, "collection": "OrthoImage PSMV 2017, Eurométropole de Strasbourg",
         "source": "Ville et Eurométropole de Strasbourg", "url": STRAS_PSMV["page"],
         "licence": "Licence Ouverte v2.0 (Etalab)",
         "attribution": "Ville et Eurométropole de Strasbourg – OrthoImage PSMV 2017", "gsd": 0.025, "place": place,
         "date": STRAS_PSMV["date"], "platform": "avion",
         "notes": ("Extrait de l'ortho vraie du périmètre sauvegardé, calculée sur le photomaillage 3D (artefacts "
                   "possibles : textures étirées, ombres mélangées, éléments mobiles partiels) ; ECW avec perte "
                   "(≈ 27:1) décodé par ecw2tiff ; CC48 (EPSG:3948) d'après le nom du fichier, l'en-tête n'en "
                   "portant pas ; bandes R, V, B."),
         "encoding": "srgb", "download": STRAS_PSMV["url"], "bands": _RGB}
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# OpenAerialMap
# ---------------------------------------------------------------------------

OAM_API = "https://api.openaerialmap.org/meta/{}"
OAM_BROWSE = "https://imagery.hotosm.org/browse?selected_id={}"


def oam_lookup(image_id: str) -> dict:
    """Fiche d'une image OpenAerialMap (identifiant de 24 caractères hexadécimaux)."""
    if not re.fullmatch(r"[0-9a-f]{24}", image_id):
        raise ValueError(f"{image_id!r} : identifiant OpenAerialMap attendu (24 caractères hexadécimaux)")
    r = json.loads(_get(OAM_API.format(image_id)))["results"]
    props = r.get("properties") or {}
    return {"id": image_id, "url": r["uuid"], "title": r.get("title", ""), "provider": r.get("provider", ""),
            "licence": props.get("license", ""), "sensor": props.get("sensor", ""), "gsd": float(r["gsd"]),
            "date": (r.get("acquisition_start") or "")[:10], "platform": r.get("platform", ""),
            "size": int(r.get("file_size") or 0)}


def download_oam(ids: Iterable[str], dest: Path, log: Callable = print) -> List[dict]:
    """
    Télécharge des images OpenAerialMap (fichier d'origine, nom inchangé),
    vérifiées : taille annoncée par la fiche, GeoTIFF lisible à trois bandes
    au moins. Qualité très variable (drones, souvent sans contrôle de
    géométrie ni de flou de bougé) : à choisir image par image.
    """
    import rasterio

    out = []
    for image_id in ids:
        rec = oam_lookup(image_id)
        path = Path(dest) / rec["url"].rsplit("/", 1)[1]

        def verify(p, rec=rec):
            if rec["size"] and p.stat().st_size != rec["size"]:
                raise ValueError(f"{p.name} : {p.stat().st_size} octets, {rec['size']} annoncés")
            with rasterio.open(p) as d:
                if d.count < 3:
                    raise ValueError(f"{p.name} : {d.count} bande(s)")

        if path.exists():
            verify(path)
            log(f"{image_id} : déjà présent ({path.name})")
        else:
            _fetch(rec["url"], path, verify)
            log(f"{image_id} : {path.name}")
        out.append(dict(rec, path=path))
    return out


def oam_entry(rec: dict, name: str, file: str, place: str = "", **extra) -> dict:
    """Entrée de catalogue d'une image OpenAerialMap."""
    e = {"name": name, "file": file, "gsd": rec["gsd"], "collection": "OpenAerialMap", "licence": rec["licence"],
         "platform": "drone" if rec["platform"] == "uav" else rec["platform"], "source": rec["provider"],
         "attribution": f"{rec['provider']}, via OpenAerialMap ({rec['licence']})", "url": OAM_BROWSE.format(rec["id"]),
         "place": place, "date": rec["date"], "sensor": rec["sensor"], "notes": f"Titre OAM « {rec['title']} ».",
         "encoding": "srgb", "download": rec["url"]}
    e.update(extra)
    return e


# ---------------------------------------------------------------------------
# Extraits et catalogue
# ---------------------------------------------------------------------------

def _open(src):
    """Ouverture rasterio ; une URL HTTP(S) est lue par fenêtres (GDAL /vsicurl/)."""
    import rasterio

    src = str(src)
    if src.startswith("/vsi"):                                  # chemin GDAL déjà formé (ex. /vsizip//vsicurl/…)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN=os.environ.get("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")):
            return rasterio.open(src)
    if src.startswith(("http://", "https://")):
        # pas de listage du dossier distant ; option limitée à cette ouverture (les fichiers locaux gardent leurs
        # fichiers annexes, ex. .jgw)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN=os.environ.get("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")):
            return rasterio.open("/vsicurl/" + src)
    return rasterio.open(src)


def _write_window(d, win, dest: Path, max_white: Optional[float], crs=None, nir: bool = False) -> Path:
    import numpy as np
    import rasterio
    from rasterio.enums import ColorInterp, Resampling

    if win.col_off < 0 or win.row_off < 0 or win.col_off + win.width > d.width or win.row_off + win.height > d.height:
        raise ValueError(f"extrait {win.width} × {win.height} en ({win.col_off}, {win.row_off}) : hors de l'image "
                         f"({d.width} × {d.height})")
    data = d.read((1, 2, 3, 4) if nir else (1, 2, 3), window=win)
    if max_white is not None:
        from rasterio.enums import MaskFlags
        if MaskFlags.per_dataset in d.mask_flag_enums[0] or MaskFlags.nodata in d.mask_flag_enums[0]:
            invalid = (d.read_masks(1, window=win) == 0).mean()      # masque du fichier (hors zone couverte)
            if invalid > max_white:
                raise ValueError(f"{dest.name} : {100 * invalid:.1f} % de pixels sans données (masque du fichier)")
        white = (data[:3].min(axis=0) >= 252).mean()
        if white > max_white:
            raise ValueError(f"{dest.name} : {100 * white:.1f} % de pixels blancs (hors de la zone couverte ?)")
    profile = {"driver": "GTiff", "width": int(win.width), "height": int(win.height), "count": len(data), "dtype": "uint8",
               "crs": crs or d.crs, "transform": d.window_transform(win), "tiled": True, "blockxsize": 512,
               "blockysize": 512, "compress": "deflate", "predictor": 2, "interleave": "pixel", "photometric": "RGB"}
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    with rasterio.open(part, "w", **profile) as out:
        out.write(data)
        if nir:                                         # 4e bande : proche infrarouge, pas alpha
            out.colorinterp = [ColorInterp.red, ColorInterp.green, ColorInterp.blue, ColorInterp.nir]
        levels = [f for f in (2, 4, 8) if min(win.width, win.height) // f >= 256]
        if levels:
            out.build_overviews(levels, Resampling.average)
    part.replace(dest)
    return dest


def extract(src, center: Tuple[float, float], size: int, dest: Path, max_white: Optional[float] = None,
            crs=None, nir: bool = False) -> Path:
    """
    Extrait carré de ``size`` pixels centré sur ``center`` (coordonnées du
    fichier), écrit en GeoTIFF tuilé 512 × 512, compressé sans perte
    (deflate), avec aperçus internes (2, 4, 8).

    ``src`` : fichier local, ou URL HTTP(S) d'un COG, lu par fenêtres. Le
    coin haut gauche tombe sur le pixel le plus proche de
    ``center − size/2`` ; l'extrait doit tenir dans l'image. ``max_white``
    : fraction maximale de pixels blancs (zones sans données des
    mosaïques), contrôle omis si ``None``. ``crs`` : système de
    coordonnées à écrire si le fichier source n'en porte pas (JPEG et
    fichier de calage ``.jgw``). ``nir`` : garder la 4e bande (proche
    infrarouge d'une image R, V, B, PIR).
    """
    from rasterio.windows import Window

    with _open(src) as d:
        col, row = ~d.transform @ center
        c0, r0 = int(round(col - size / 2)), int(round(row - size / 2))
        return _write_window(d, Window(c0, r0, size, size), Path(dest), max_white, crs, nir)


def extract_bounds(src, bounds: Tuple[float, float, float, float], dest: Path,
                   max_white: Optional[float] = None) -> Path:
    """Extrait d'emprise ``bounds`` (gauche, bas, droite, haut, coordonnées du fichier), comme :func:`extract`."""
    from rasterio.windows import from_bounds

    with _open(src) as d:
        win = from_bounds(*bounds, transform=d.transform).round_offsets().round_lengths()
        return _write_window(d, win, Path(dest), max_white)


ECW_INSTALL = 'pip install "eoqual-images[ecw] @ git+https://github.com/EOQual/eoqual-images.git"'


def ecw_extract(url: str, center: Tuple[float, float], size: int, dest: Path, geo: dict,
                max_white: Optional[float] = None) -> Path:
    """
    Extrait carré d'une image ECW diffusée dans un zip, écrit comme par
    :func:`extract` (GeoTIFF tuilé, deflate, aperçus) ; cas d'un seul
    extrait de :func:`ecw_extracts`.
    """
    return ecw_extracts(url, [(Path(dest), center, size)], geo, max_white=max_white)[0]


def ecw_extracts(url: str, jobs: Iterable[Tuple[Path, Tuple[float, float], int]], geo: dict,
                 max_white: Optional[float] = None, log: Callable = lambda s: None,
                 skip_errors: bool = False) -> List[Optional[Path]]:
    """
    Extraits carrés ``(dest, centre, taille)`` d'une image ECW diffusée
    dans un zip, écrits comme par :func:`extract` (GeoTIFF tuilé, deflate,
    aperçus).

    GDAL ne lit l'ECW qu'avec le pilote propriétaire du SDK ERDAS : le zip
    est téléchargé une fois dans un dossier temporaire à côté du premier
    extrait, seul son membre ``.ecw`` est décompressé, les extraits sont
    décodés par ``ecw2tiff`` (décodeur libre, dépendance optionnelle
    ``[ecw]``), puis le dossier est effacé. ``geo`` : géométrie attendue de
    l'image, contrôlée avant décodage : ``{"epsg", "gsd", "origin": (x, y)
    du coin haut gauche, "pixels": (colonnes, lignes)}`` ; le système de
    coordonnées est écrit d'après ``geo["epsg"]``, ecw2tiff ne le déduisant
    pas de toutes les en-têtes ECW v2. ``geo["header_crs"] = False`` :
    en-tête sans projection (« LOCAL »), EPSG donné par le producteur, non
    contrôlé. Un extrait est refusé si plus de ``max_white`` de ses pixels
    sont blancs ou noirs (hors de la zone couverte) ; ``skip_errors`` : un
    extrait refusé est signalé par ``log`` et rendu ``None``, les autres
    sont écrits (sinon : ``ValueError``).
    """
    import shutil
    import tempfile
    import zipfile

    try:
        import ecw2tiff
    except ImportError as exc:
        raise ImportError(f"lecture ECW : ecw2tiff requis ({ECW_INSTALL})") from exc

    jobs = [(Path(d), c, int(s)) for d, c, s in jobs]
    if not jobs:
        return []
    jobs[0][0].parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=".ecw_", dir=jobs[0][0].parent))
    try:
        def _verify(p: Path) -> None:
            if not zipfile.is_zipfile(p):
                raise ValueError(f"{url} : zip attendu")

        zpath = _fetch(url, work / "dalle.zip", _verify)
        with zipfile.ZipFile(zpath) as z:
            members = [m for m in z.namelist() if m.lower().endswith(".ecw") and "/" not in m and "\\" not in m]
            if len(members) != 1:
                raise ValueError(f"{url} : un fichier .ecw attendu à la racine du zip, trouvé {members}")
            ecw = work / "dalle.ecw"
            with z.open(members[0]) as src, open(ecw, "wb") as out:
                shutil.copyfileobj(src, out, 1 << 22)
        zpath.unlink()
        reader = ecw2tiff.EcwReader(str(ecw))
        info = reader.info
        gsd, (ox, oy) = geo["gsd"], geo["origin"]
        crs_ok = (not geo.get("header_crs", True) or info.get("epsg") == geo["epsg"]
                  or f"EPSG:{geo['epsg']}" in (info.get("projection") or ""))
        ok = ((info["width"], info["height"]) == tuple(geo["pixels"]) and info["bands"] >= 3 and crs_ok
              and abs(info["cell_size"][0] - gsd) < 1e-6 and abs(info["cell_size"][1] + gsd) < 1e-6
              and max(abs(info["origin"][0] - ox), abs(info["origin"][1] - oy)) < 1e-3)
        if not ok:
            raise ValueError(f"{members[0]} : {info['width']} × {info['height']}, {info['bands']} bandes, "
                             f"{info.get('projection')}, pas {info['cell_size']}, origine {info['origin']} ; "
                             f"attendu {geo}")
        out: List[Optional[Path]] = []
        for dest, center, size in jobs:
            try:
                out.append(_ecw_window(reader, info, geo, dest, center, size, max_white))
            except ValueError as exc:
                if not skip_errors:
                    raise
                log(f"{dest.stem} : {exc}")
                out.append(None)
                continue
            log(f"extrait {dest.stem} : {out[-1]}")
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _ecw_window(reader, info: dict, geo: dict, dest: Path, center: Tuple[float, float], size: int,
                max_white: Optional[float]) -> Path:
    """Décode et écrit un extrait (:func:`ecw_extracts`)."""
    import numpy as np
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    from rasterio.windows import Window

    gsd, (ox, oy) = geo["gsd"], geo["origin"]
    c0 = int(round((center[0] - ox) / gsd - size / 2))
    r0 = int(round((oy - center[1]) / gsd - size / 2))
    if c0 < 0 or r0 < 0 or c0 + size > info["width"] or r0 + size > info["height"]:
        raise ValueError(f"{dest.name} : extrait {size} × {size} en ({c0}, {r0}) : hors de l'image "
                         f"({info['width']} × {info['height']})")
    buf, w, h, ch = reader.tile(c0, r0, size, size)
    data = np.frombuffer(buf, np.uint8).reshape(h, w, ch)[:, :, :3].transpose(2, 0, 1)
    if max_white is not None:
        black = (data.max(axis=0) <= 3).mean()
        if black > max_white:
            raise ValueError(f"{dest.name} : {100 * black:.1f} % de pixels noirs (hors de la zone couverte ?)")
    profile = {"driver": "GTiff", "width": w, "height": h, "count": 3, "dtype": "uint8",
               "crs": f"EPSG:{geo['epsg']}", "transform": from_origin(ox + c0 * gsd, oy - r0 * gsd, gsd, gsd)}
    with MemoryFile() as mem:
        with mem.open(**profile) as d:
            d.write(data)
        with mem.open() as d:
            return _write_window(d, Window(0, 0, w, h), dest, max_white)


def add_to_catalog(entries: Iterable[dict], root) -> Path:
    """
    Ajoute (ou met à jour, par ``name``) des entrées dans le
    ``catalogue.json`` du dossier local ``root``, créé s'il manque.
    """
    path = Path(root) / CATALOG_FILE
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"images": []}
    index = {e["name"]: i for i, e in enumerate(doc["images"])}
    for e in entries:
        if e["name"] in index:
            doc["images"][index[e["name"]]].update(e)
        else:
            index[e["name"]] = len(doc["images"])
            doc["images"].append(e)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Ligne de commande
# ---------------------------------------------------------------------------

def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def main(argv=None) -> int:
    from .catalog import images_root

    ap = argparse.ArgumentParser(prog="python -m eoqual.images.download", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", default=None, help="dossier local des images (défaut : EOQUAL_IMAGES)")
    ap.add_argument("--catalogue", action="store_true", help="décrire les fichiers dans catalogue.json")
    sub = ap.add_subparsers(dest="provider", required=True)
    p = sub.add_parser("pcrs", help="dalles PCRS image (IGN)")
    p.add_argument("names", nargs="+", metavar="PCRS_X_Y")
    p.add_argument("--subdir", default="PCRS", help="sous-dossier (défaut : PCRS)")
    t = sub.add_parser("toulouse", help="dalles de l'orthophotoplan de Toulouse Métropole")
    t.add_argument("names", nargs="+", metavar="ORT_ANNEE_X_Y")
    t.add_argument("--subdir", default=None,
                   help="sous-dossier (défaut : Orthophotoplan_Toulouse_Metropole/<année>)")
    t.add_argument("--extract", nargs=4, action="append", default=[], metavar=("NOM", "X", "Y", "TAILLE"),
                   help="extrait TAILLE × TAILLE pixels centré en (X, Y) CC43, d'une des dalles ; répétable")
    t.add_argument("--no-tile-entry", action="store_true", help="ne pas décrire les dalles entières au catalogue")
    g = sub.add_parser("datagrandest", help="orthophotographies de DataGrandEst (extraits lus à distance)")
    g.add_argument("source", help=f"{', '.join(DGE_SOURCES)}, ou bdortho_<irc|rvb>_d<département>_<année>")
    g.add_argument("--extract", nargs=4, action="append", default=[], metavar=("NOM", "X", "Y", "TAILLE"),
                   help="extrait TAILLE × TAILLE pixels centré en (X, Y), coordonnées de la source ; répétable")
    g.add_argument("--tile", nargs=2, type=int, action="append", default=[], metavar=("X_KM", "Y_KM"),
                   help="dalle BD ORTHO de 1 km (coin haut gauche, km Lambert-93) ; répétable")
    g.add_argument("--subdir", default=None, help="sous-dossier (défaut : Data_Grand_Est/<année>)")
    ly = sub.add_parser("lyon", help="orthophotographies de la Métropole de Lyon (extraits lus à distance)")
    ly.add_argument("source", choices=sorted(LYON_SOURCES))
    ly.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y), coordonnées de la source, tenant dans une dalle ; répétable")
    ly.add_argument("--subdir", default=None, help="sous-dossier (défaut : Metropole_de_Lyon/<année>)")
    hd = sub.add_parser("hautsdeseine", help="orthophotographie des Hauts-de-Seine (dalle téléchargée, extraits gardés)")
    hd.add_argument("--year", type=int, default=2018, choices=sorted(HDS_SOURCES))
    hd.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y) CC49 ; répétable")
    hd.add_argument("--subdir", default=None, help="sous-dossier (défaut : Hauts_de_Seine/<année>)")
    sw = sub.add_parser("swisstopo", help="SWISSIMAGE 10 cm (extraits lus à distance ; R, V, B, PIR dès 2026)")
    sw.add_argument("year", type=int)
    sw.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y) MN95 ; répétable")
    sw.add_argument("--subdir", default=None, help="sous-dossier (défaut : swisstopo/<année>)")
    nl = sub.add_parser("paysbas", help="Beeldmateriaal.nl, orthophotos de printemps (extraits lus à distance)")
    nl.add_argument("source", choices=sorted(NL_SOURCES))
    nl.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y) RD New ; répétable")
    nl.add_argument("--subdir", default=None, help="sous-dossier (défaut : Beeldmateriaal_NL/<année>)")
    ic = sub.add_parser("icgc", help="orthophoto locale 10 cm de l'ICGC, Catalogne (extraits lus à distance)")
    ic.add_argument("kind", choices=["rgb", "irc"])
    ic.add_argument("commune", help="nom de commune du fichier ICGC (ex. barcelona)")
    ic.add_argument("year", type=int)
    ic.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y) EPSG:25831 ; répétable")
    ic.add_argument("--subdir", default=None, help="sous-dossier (défaut : ICGC_Catalunya/<année>)")
    bx = sub.add_parser("bruxelles", help="orthophotos de Bruxelles, 5 cm (extraits lus à distance dans les zips ; "
                                          "2020 : ECW, dalle téléchargée, extra [ecw])")
    bx.add_argument("feed", help=f"{', '.join(BXL_FEEDS)}, ou identifiant d'un flux Atom « Orthophoto »")
    bx.add_argument("kind", choices=["rgb", "nir"])
    bx.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y) EPSG:31370 ; répétable")
    bx.add_argument("--subdir", default=None, help="sous-dossier (défaut : Bruxelles/<année de prise de vue>)")
    st = sub.add_parser("strasbourg", help="OrthoImage PSMV 2017 de Strasbourg, 2,5 cm (zip ECW de 1 Go "
                                           "téléchargé une fois, extra [ecw])")
    st.add_argument("--extract", nargs=4, action="append", default=[], required=True, metavar=("NOM", "X", "Y", "TAILLE"),
                    help="extrait centré en (X, Y) CC48 (EPSG:3948) ; répétable")
    st.add_argument("--subdir", default="Strasbourg/2017", help="sous-dossier (défaut : Strasbourg/2017)")
    oa = sub.add_parser("oam", help="images OpenAerialMap (fichier d'origine)")
    oa.add_argument("ids", nargs="+", metavar="IDENTIFIANT")
    oa.add_argument("--subdir", default="OpenAerialMap", help="sous-dossier (défaut : OpenAerialMap)")
    args = ap.parse_args(argv)

    root = Path(images_root(args.root))
    entries = []
    missing = 0
    if args.provider == "pcrs":
        recs = download_pcrs(args.names, root / args.subdir)
        missing = len(args.names) - len(recs)
        entries = [pcrs_entry(r, _relative(r["path"], root)) for r in recs]
    elif args.provider == "lyon":
        sub_dir = root / (args.subdir or f"Metropole_de_Lyon/{LYON_SOURCES[args.source]['year']}")
        for name, x, y, size in args.extract:
            center = (float(x), float(y))
            try:
                path = lyon_extract(args.source, sub_dir / f"{name}.tif", center, int(size))
            except (ValueError, OSError) as exc:
                print(f"{name} : {exc}")
                missing += 1
                continue
            print(f"extrait {name} : {path}")
            entries.append(lyon_entry(args.source, name, _relative(path, root), center=list(center)))
    elif args.provider == "hautsdeseine":
        sub_dir = root / (args.subdir or f"Hauts_de_Seine/{args.year}")
        by_tile: Dict[str, list] = {}
        for name, x, y, size in args.extract:
            center = (float(x), float(y))
            by_tile.setdefault(hds_tile_name(*center), []).append((name, center, int(size)))
        for tile, jobs in by_tile.items():
            try:
                paths = hds_extract(tile, jobs, sub_dir, args.year)
            except (ValueError, OSError) as exc:
                print(f"dalle {tile} : {exc}")
                missing += len(jobs)
                continue
            entries += [hds_entry(n, _relative(p, root), tile, args.year, center=list(c))
                        for (n, c, _), p in zip(jobs, paths)]
    elif args.provider in ("swisstopo", "paysbas", "icgc"):
        if args.provider == "swisstopo":
            sub_dir = root / (args.subdir or f"swisstopo/{args.year}")
        elif args.provider == "paysbas":
            sub_dir = root / (args.subdir or f"Beeldmateriaal_NL/{NL_SOURCES[args.source]['year']}")
            tiles = nl_index(args.source, cache=root / "Beeldmateriaal_NL" / ".index")
        else:
            sub_dir = root / (args.subdir or f"ICGC_Catalunya/{args.year}")
        for name, x, y, size in args.extract:
            center, dest = (float(x), float(y)), sub_dir / f"{name}.tif"
            try:
                if args.provider == "swisstopo":
                    path, bands = swissimage_extract(args.year, dest, center, int(size))
                    entry = swissimage_entry(args.year, name, _relative(path, root), bands, center=list(center))
                elif args.provider == "paysbas":
                    path, gsd = nl_extract(args.source, dest, center, int(size), tiles=tiles)
                    entry = nl_entry(args.source, name, _relative(path, root), gsd, center=list(center))
                else:
                    path, _ = icgc_extract(args.kind, args.commune, args.year, dest, center, int(size))
                    entry = icgc_entry(args.kind, args.commune, args.year, name, _relative(path, root),
                                       center=list(center))
            except (ValueError, OSError) as exc:
                print(f"{name} : {exc}")
                missing += 1
                continue
            print(f"extrait {name} : {path}")
            entries.append(entry)
    elif args.provider == "bruxelles":
        tiles = bxl_tiles(args.feed)
        for name, x, y, size in args.extract:
            center = (float(x), float(y))
            year = tiles[0]["date"][:4] if tiles else "0000"
            try:
                path, date = bxl_extract(args.feed, args.kind, root / (args.subdir or f"Bruxelles/{year}") / f"{name}.tif",
                                         center, int(size), tiles=tiles)
            except (ValueError, OSError) as exc:
                print(f"{name} : {exc}")
                missing += 1
                continue
            print(f"extrait {name} : {path}")
            fmt = bxl_find(tiles, args.kind, center)["format"]
            entries.append(bxl_entry(args.feed, args.kind, name, _relative(path, root), date, fmt=fmt,
                                     center=list(center)))
    elif args.provider == "strasbourg":
        jobs = [(name, (float(x), float(y)), int(size)) for name, x, y, size in args.extract]
        try:
            paths = strasbourg_extract(jobs, root / args.subdir)
        except (ValueError, OSError) as exc:
            print(f"Strasbourg : {exc}")
            missing = len(jobs)
            paths = []
        missing += sum(p is None for p in paths)
        entries = [strasbourg_entry(n, _relative(p, root), center=list(c))
                   for (n, c, _), p in zip(jobs, paths) if p is not None]
    elif args.provider == "oam":
        recs = download_oam(args.ids, root / args.subdir)
        entries = [oam_entry(r, f"oam_{r['id']}", _relative(r["path"], root)) for r in recs]
    elif args.provider == "datagrandest":
        src = dge_source(args.source)
        sub_dir = root / (args.subdir or f"Data_Grand_Est/{src['year']}")
        jobs = [(n, dict(center=(float(x), float(y)), size=int(size))) for n, x, y, size in args.extract]
        jobs += [(f"{args.source}_{x}_{y}", dict(tile_km=(x, y))) for x, y in args.tile]
        if not jobs:
            raise SystemExit("datagrandest : au moins un --extract ou un --tile")
        for name, where in jobs:
            try:
                path = dge_extract(args.source, sub_dir / f"{name}.tif", **where)
            except (ValueError, OSError) as exc:
                print(f"{name} : {exc}")
                missing += 1
                continue
            print(f"extrait {name} : {path}")
            entries.append(dge_entry(args.source, name, _relative(path, root)))
    else:
        years = {_tlse_parts(n)[0] for n in args.names}
        recs = []
        for year in sorted(years):
            sub_dir = root / (args.subdir or f"Orthophotoplan_Toulouse_Metropole/{year}")
            recs += download_toulouse([n for n in args.names if _tlse_parts(n)[0] == year], sub_dir)
        missing = len(args.names) - len(recs)
        if not args.no_tile_entry:
            entries = [toulouse_entry(r, r["name"].lower(), _relative(r["path"], root)) for r in recs]
        for name, x, y, size in args.extract:
            center = (float(x), float(y))
            src = [r for r in recs if toulouse_bounds(r["name"])[0] <= center[0] <= toulouse_bounds(r["name"])[2]
                   and toulouse_bounds(r["name"])[1] <= center[1] <= toulouse_bounds(r["name"])[3]]
            if not src:
                raise SystemExit(f"extrait {name} : centre hors des dalles demandées")
            r = src[0]
            path = extract(r["path"], center, int(size), Path(r["path"]).parent / f"{name}.tif")
            print(f"extrait {name} : {path}")
            entries.append(toulouse_entry(r, name, _relative(path, root), source_tile=r["name"]))
    if args.catalogue and entries:
        print(f"catalogue : {len(entries)} entrées dans {add_to_catalog(entries, root)}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
