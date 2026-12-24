#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lecture des images du catalogue par fenêtres (rasterio / GDAL).

Une fenêtre est un quadruplet ``(row, col, rows, cols)`` en pixels de
l'image à pleine résolution : coin supérieur gauche, puis hauteur et
largeur. Les images de drone dépassent souvent 25 000 × 25 000 pixels
(plus de 2 Go décompressées) : elles se lisent par fenêtres, jamais en
entier. Un fichier distant (HTTP(S), S3) est lu de la même façon ; seules
les tuiles touchées par la fenêtre sont transférées si le fichier est
tuilé (COG, §4 de ``docs/technique/catalogue.md``).
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import List, Optional, Tuple

import numpy as np

from .catalog import ImageInfo, image_info
from .color import luminance, srgb_to_linear

Window = Tuple[int, int, int, int]


#: Options GDAL des fichiers distants, sauf si l'environnement les fixe déjà : pas de listage du
#: dossier distant à l'ouverture (recherche de fichiers annexes ; lent sur S3, bloquant sur certains
#: serveurs HTTP).
REMOTE_GDAL_OPTIONS = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR"}


@contextmanager
def _open(info: ImageInfo):
    """Jeu de données rasterio (chemin local, ``https://…`` ou ``s3://…``), options GDAL des fichiers distants."""
    import rasterio

    options = {k: v for k, v in REMOTE_GDAL_OPTIONS.items() if k not in os.environ} if info.is_remote else {}
    with rasterio.Env(**options):
        with rasterio.open(info.location) as ds:
            yield ds


def _rio_window(win: Window):
    from rasterio.windows import Window as RioWindow

    row, col, rows, cols = (int(v) for v in win)
    return RioWindow(col, row, cols, rows)


def _check_window(win: Optional[Window], shape: Tuple[int, int]) -> Window:
    if win is None:
        return (0, 0, shape[0], shape[1])
    row, col, rows, cols = (int(v) for v in win)
    if rows < 1 or cols < 1 or row < 0 or col < 0 or row + rows > shape[0] or col + cols > shape[1]:
        raise ValueError(f"Fenêtre {win} hors de l'image {shape[0]} × {shape[1]}.")
    return (row, col, rows, cols)


def image_shape(name, root=None) -> Tuple[int, int]:
    """Taille ``(lignes, colonnes)`` de l'image à pleine résolution."""
    with _open(image_info(name, root)) as ds:
        return ds.height, ds.width


def georeferenced_gsd(name, root=None) -> Optional[Tuple[float, float]]:
    """
    Taille du pixel ``(x, y)`` [m] lue dans le géoréférencement du fichier,
    ``None`` s'il n'y en a pas ou s'il n'est pas en mètres (coordonnées
    géographiques en degrés). Sert à vérifier le ``gsd`` du catalogue.
    """
    with _open(image_info(name, root)) as ds:
        crs = ds.crs
        if crs is None or not crs.is_projected:
            return None
        factor = crs.linear_units_factor[1] if hasattr(crs, "linear_units_factor") else 1.0
        return float(ds.res[0] * factor), float(ds.res[1] * factor)


def read_image(name, window: Optional[Window] = None, *, root=None, gray: bool = False, linear: bool = False,
               factor: int = 1) -> np.ndarray:
    """
    Lit une image du catalogue, ou une fenêtre, en flottants dans [0, 1].

    Parameters
    ----------
    name : str or eoqual.images.ImageInfo
        Nom du catalogue.
    window : (row, col, rows, cols), optional
        Fenêtre en pixels à pleine résolution ; défaut : toute l'image
        (à éviter pour les grandes images).
    gray : bool, default False
        Rendre la luminance relative ``Y`` (niveaux linéaires,
        :func:`eoqual.images.color.luminance`) au lieu des trois bandes.
        ``gray`` et ``linear`` sont refusés (``ValueError``) pour une
        entrée dont le champ ``bands`` n'est pas ``red, green, blue``
        (ex. infrarouge couleur : proche infrarouge, rouge, vert) ; les
        trois premières bandes sont alors rendues dans l'ordre du fichier.
    linear : bool, default False
        Bandes RVB décodées en niveaux linéaires (si le catalogue indique
        ``encoding = "srgb"``) ; sans effet avec ``gray``, toujours
        linéaire.
    factor : int, default 1
        Réduction entière par moyenne des blocs ``factor × factor``, faite
        par GDAL sur les niveaux codés (aperçus des fichiers s'ils
        existent). Pour un **aperçu** seulement : une réduction maîtrisée
        (sans repliement, à un GSD visé) se fait à pleine résolution avec
        eoqual-resampling.

    Returns
    -------
    np.ndarray
        ``(rows // factor, cols // factor, 3)``, ou ``(…, …)`` avec
        ``gray`` ; float64.
    """
    from rasterio.enums import Resampling

    info = image_info(name, root)
    factor = int(factor)
    if factor < 1:
        raise ValueError("factor doit être un entier ≥ 1.")
    bands = info.extra.get("bands")
    if (gray or linear) and bands and list(bands[:3]) != ["red", "green", "blue"]:
        raise ValueError(f"{info.name} : bandes {bands}, pas R, V, B ; luminance et décodage sRGB sans objet.")
    with _open(info) as ds:
        if ds.count < 3:
            raise ValueError(f"{info.name} : image RVB attendue, {ds.count} bande(s).")
        win = _check_window(window, (ds.height, ds.width))
        out = (3, max(win[2] // factor, 1), max(win[3] // factor, 1))
        data = ds.read([1, 2, 3], window=_rio_window(win), out_shape=out,
                       resampling=Resampling.average if factor > 1 else Resampling.nearest)
        scale = float(np.iinfo(data.dtype).max) if np.issubdtype(data.dtype, np.integer) else 1.0
    rgb = np.moveaxis(data, 0, -1).astype(np.float64) / scale
    if gray:
        return luminance(rgb, encoding=info.encoding)
    if linear and info.encoding == "srgb":
        return srgb_to_linear(rgb)
    return rgb


def valid_mask(name, window: Optional[Window] = None, *, root=None, factor: int = 1) -> np.ndarray:
    """
    Pixels avec données : masque du fichier (masque interne, transparence
    ou valeur ``nodata`` déclarée), et pixels différents du ``nodata`` du
    catalogue (bords noirs non masqués, par exemple).

    Returns
    -------
    np.ndarray of bool
        ``(rows // factor, cols // factor)`` ; avec ``factor > 1``, un
        pixel réduit est valide si l'échantillon retenu par GDAL (plus
        proche voisin) l'est.
    """
    from rasterio.enums import Resampling

    info = image_info(name, root)
    factor = int(factor)
    with _open(info) as ds:
        win = _check_window(window, (ds.height, ds.width))
        shape = (max(win[2] // factor, 1), max(win[3] // factor, 1))
        rw = _rio_window(win)
        ok = ds.dataset_mask(window=rw, out_shape=shape, resampling=Resampling.nearest) > 0
        if info.nodata is not None:
            bands = list(range(1, len(info.nodata) + 1))
            data = ds.read(bands, window=rw, out_shape=(len(bands), *shape), resampling=Resampling.nearest)
            ok &= ~np.all(data == np.asarray(info.nodata, dtype=data.dtype)[:, None, None], axis=0)
    return ok


def sample_windows(name, size, count: int, *, rng=None, root=None, min_valid: float = 1.0,
                   max_tries: Optional[int] = None) -> List[Window]:
    """
    Tire au hasard ``count`` fenêtres carrées de ``size`` pixels dont au
    moins une fraction ``min_valid`` des pixels a des données.

    Les candidats sont d'abord filtrés sur un masque réduit (cellules de
    ``size // 4`` pixels), puis vérifiés à pleine résolution.

    Parameters
    ----------
    size : int
        Côté des fenêtres [pixels à pleine résolution].
    rng : numpy.random.Generator or int, optional
        Générateur ou graine.
    min_valid : float, default 1.0
        Fraction minimale de pixels valides.
    max_tries : int, optional
        Nombre maximal de candidats ; défaut ``50 · count``.

    Returns
    -------
    list of (row, col, size, size)

    Raises
    ------
    RuntimeError
        Moins de ``count`` fenêtres trouvées en ``max_tries`` candidats.
    """
    info = image_info(name, root)
    size = int(size)
    rng = rng if isinstance(rng, np.random.Generator) else np.random.default_rng(rng)
    rows, cols = image_shape(info)
    if size < 1 or size > min(rows, cols):
        raise ValueError(f"Fenêtre de {size} pixels pour une image {rows} × {cols}.")
    cell = max(size // 4, 1)
    coarse = valid_mask(info, (0, 0, rows // cell * cell, cols // cell * cell), factor=cell)
    max_tries = max_tries or 50 * count
    out: List[Window] = []
    for _ in range(max_tries):
        if len(out) == count:
            break
        r, c = int(rng.integers(0, rows - size + 1)), int(rng.integers(0, cols - size + 1))
        r0, r1 = r // cell, min(-(-(r + size) // cell), coarse.shape[0])
        c0, c1 = c // cell, min(-(-(c + size) // cell), coarse.shape[1])
        if r0 < r1 and c0 < c1 and coarse[r0:r1, c0:c1].mean() < min_valid:
            continue
        if valid_mask(info, (r, c, size, size)).mean() >= min_valid:
            out.append((r, c, size, size))
    if len(out) < count:
        raise RuntimeError(f"{info.name} : {len(out)} fenêtres valides de {size} pixels sur {count} demandées "
                           f"en {max_tries} essais.")
    return out
