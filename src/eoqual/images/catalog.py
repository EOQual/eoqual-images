#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Catalogue d'un dossier local d'images aériennes.

Les images ne sont pas distribuées avec le paquet : elles restent dans un
dossier, local ou distant (URL HTTP(S), compartiment S3 ;
:mod:`eoqual.images.storage`), désigné par l'argument ``root`` ou par la
variable d'environnement ``EOQUAL_IMAGES``. Ce dossier contient un fichier
``catalogue.json`` qui décrit chaque image : fichier (relatif au dossier,
ou emplacement absolu), taille du pixel au sol (GSD), origine, licence et
attribution, valeur sans données éventuelle.

Format de ``catalogue.json`` (§2 de ``docs/technique/catalogue.md``) ::

    {"images": [
        {"name": "pcrs_564400_6264000", "file": "PCRS_564400_6264000.tif",
         "gsd": 0.05, "collection": "PCRS image", "source": "IGN",
         "url": "https://cartes.gouv.fr/...", "licence": "Licence Ouverte",
         "attribution": "IGN – PCRS image"},
        ...
    ]}
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional, Tuple

from . import storage

#: Variable d'environnement donnant le dossier des images.
ENV_VAR = "EOQUAL_IMAGES"
#: Nom du fichier de catalogue, à la racine du dossier des images.
CATALOG_FILE = "catalogue.json"

_REQUIRED = ("name", "file", "gsd", "source", "licence", "attribution")
_OPTIONAL = ("collection", "url", "download", "place", "date", "platform", "sensor", "encoding", "nodata", "notes")


@dataclass(frozen=True)
class ImageInfo:
    """
    Description d'une image du catalogue. Champs :

    name : str
        Nom court, unique dans le catalogue (clé d'accès).
    location : str
        Emplacement du fichier : chemin local absolu, URL HTTP(S) ou
        adresse S3 (lisible par rasterio).
    gsd : float
        Taille du pixel au sol [m], celle du catalogue : elle prime sur le
        géoréférencement du fichier (absent, ou en degrés).
    source, licence, attribution : str
        Producteur, licence de réutilisation, mention à reproduire.
    collection, place, date, platform, sensor, notes : str
        Champs descriptifs, vides s'ils ne sont pas renseignés.
    url, download : str
        Page de la source, et lien de téléchargement (fichier, ou service
        de téléchargement de la collection).
    encoding : str
        Codage des niveaux : ``"srgb"`` (défaut, images 8 bits courantes)
        ou ``"linear"``.
    nodata : tuple of int, optional
        Valeur des pixels sans données que le fichier ne masque pas (ex.
        ``(0, 0, 0)`` pour des bords noirs), ``None`` sinon.
    """

    name: str
    location: str
    gsd: float
    source: str
    licence: str
    attribution: str
    collection: str = ""
    url: str = ""
    download: str = ""
    place: str = ""
    date: str = ""
    platform: str = ""
    sensor: str = ""
    encoding: str = "srgb"
    nodata: Optional[Tuple[int, ...]] = None
    notes: str = ""
    extra: Dict[str, object] = field(default_factory=dict, compare=False, repr=False)

    @property
    def is_remote(self) -> bool:
        """Fichier distant (HTTP(S) ou S3) ?"""
        return storage.is_remote(self.location)

    @property
    def path(self) -> Path:
        """Chemin du fichier local ; ``ValueError`` pour un fichier distant."""
        if self.is_remote:
            raise ValueError(f"{self.name} est distant ({self.location}) : utiliser location.")
        return Path(self.location)


def images_root(root=None) -> str:
    """
    Dossier des images : ``root`` s'il est donné, sinon la variable
    d'environnement ``EOQUAL_IMAGES`` ; chemin local, URL HTTP(S) ou
    adresse S3.

    Returns
    -------
    str
        Emplacement normalisé (chemin absolu, ou URL sans barre finale).

    Raises
    ------
    FileNotFoundError
        Ni ``root`` ni ``EOQUAL_IMAGES``, ou dossier local absent.
    """
    value = root if root is not None else os.environ.get(ENV_VAR)
    if not value:
        raise FileNotFoundError(f"Dossier des images non indiqué : passer root=… ou définir la variable "
                                f"d'environnement {ENV_VAR}.")
    location = storage.normalize_root(value)
    if not storage.is_directory(location):
        raise FileNotFoundError(f"Dossier des images introuvable : {location}")
    return location


def _entry(raw: dict, root: str) -> ImageInfo:
    missing = [k for k in _REQUIRED if k not in raw]
    if missing:
        raise ValueError(f"Entrée du catalogue {raw.get('name', raw.get('file', '?'))!r} : champs manquants "
                         f"{missing}.")
    gsd = float(raw["gsd"])
    if not gsd > 0:
        raise ValueError(f"Entrée {raw['name']!r} : gsd doit être positif (mètres).")
    encoding = raw.get("encoding", "srgb")
    if encoding not in ("srgb", "linear"):
        raise ValueError(f"Entrée {raw['name']!r} : encoding vaut 'srgb' ou 'linear'.")
    nodata = raw.get("nodata")
    known = set(_REQUIRED) | set(_OPTIONAL)
    return ImageInfo(
        name=str(raw["name"]), location=storage.join(root, raw["file"]), gsd=gsd, source=str(raw["source"]),
        licence=str(raw["licence"]), attribution=str(raw["attribution"]),
        **{k: str(raw.get(k, "")) for k in ("collection", "url", "download", "place", "date", "platform", "sensor", "notes")},
        encoding=encoding, nodata=None if nodata is None else tuple(int(v) for v in nodata),
        extra={k: v for k, v in raw.items() if k not in known},
    )


def load_catalog(root=None, *, check_files: bool = True) -> Dict[str, ImageInfo]:
    """
    Lit ``catalogue.json`` du dossier des images.

    Parameters
    ----------
    root : str or Path, optional
        Dossier des images (chemin, URL HTTP(S) ou adresse S3) ; défaut :
        ``EOQUAL_IMAGES``.
    check_files : bool, default True
        Vérifier que chaque fichier existe (une requête par fichier pour
        un emplacement distant).

    Returns
    -------
    dict
        ``{name: ImageInfo}``, dans l'ordre du fichier.

    Raises
    ------
    FileNotFoundError
        Catalogue ou image absents.
    ValueError
        Entrée incomplète ou invalide, nom en double.
    """
    base = images_root(root)
    location = storage.join(base, CATALOG_FILE)
    try:
        data = json.loads(storage.read_text(location))
    except (FileNotFoundError, OSError) as exc:
        raise FileNotFoundError(f"Catalogue illisible : {location} ({exc}) ; format : "
                                f"docs/technique/catalogue.md §2.") from exc
    out: Dict[str, ImageInfo] = {}
    for raw in data.get("images", []):
        info = _entry(raw, base)
        if info.name in out:
            raise ValueError(f"Nom en double dans le catalogue : {info.name!r}.")
        if check_files and not storage.exists(info.location):
            raise FileNotFoundError(f"Image du catalogue absente : {info.location}")
        out[info.name] = info
    return out


def image_info(name, root=None) -> ImageInfo:
    """
    Description d'une image : ``name`` est un nom du catalogue, ou déjà un
    :class:`ImageInfo` (renvoyé tel quel).

    Raises
    ------
    KeyError
        Nom absent du catalogue (le message liste les noms disponibles).
    """
    if isinstance(name, ImageInfo):
        return name
    catalog = load_catalog(root, check_files=False)
    if name not in catalog:
        raise KeyError(f"Image {name!r} absente du catalogue ; noms disponibles : {', '.join(catalog)}.")
    return catalog[name]
