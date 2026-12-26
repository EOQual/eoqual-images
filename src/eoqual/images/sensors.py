#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Caméras des images du catalogue : nom (champ ``sensor``), bandes à
mi-hauteur et, quand un rapport d'étalonnage public les montre, courbes de
réponse spectrale numérisées.

- :data:`SENSORS` : caméra de chaque source, d'après les métadonnées
  publiées par le fournisseur (champ ``sensor`` des entrées écrites par
  :mod:`eoqual.images.download`) ;
- :data:`CAMERAS` : bandes à mi-hauteur de chaque modèle de caméra (fiche
  du fabricant, ou courbe numérisée) et source ;
- :func:`spectral_response` : courbes numérisées (Vexcel UltraCam Eagle
  Mark 3, Leica DMC III), au pas de 1 nm de 350 à 1000 nm ;
- :func:`sensor_cameras` : modèles cités par un champ ``sensor``.

Méthode de numérisation, limites et sources : documents techniques,
``docs/technique/capteurs.md`` ; outils : ``tools/spectral/``.

>>> from eoqual.images.sensors import spectral_response
>>> wl, bands = spectral_response("vexcel_ucem3")
>>> sorted(bands)
['blue', 'green', 'nir', 'pan', 'red']
"""
from __future__ import annotations

import csv
from importlib import resources
from typing import Dict, List, Tuple

import numpy as np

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

#: Modèles de caméra : nom tel qu'il apparaît dans ``sensor``, bandes à mi-hauteur (nm) et leur source,
#: fichier de courbes numérisées (``None`` : aucune courbe publique). Bandes des caméras à courbe :
#: largeur à mi-hauteur de la courbe numérisée.
CAMERAS: Dict[str, dict] = {
    "leica_ads100": {
        "name": "Leica ADS100",
        "bands": {"blue": (435, 495), "green": (525, 585), "red": (619, 651), "nir": (808, 882)},
        "source": "fiche technique Leica ADS100", "curves": None},
    "leica_dmc4": {
        "name": "Leica DMC-4",
        "bands": {"blue": (420, 510), "green": (480, 590), "red": (580, 660), "nir": (720, 850)},
        "source": "fiche technique Leica DMC-4 (valeurs reprises par swisstopo pour la DMC-4S)", "curves": None},
    "vexcel_osprey41": {
        "name": "UltraCam Osprey 4.1",
        "bands": {"blue": (420, 510), "green": (480, 600), "red": (580, 690), "nir": (690, 800), "pan": (430, 690)},
        "source": "fiche technique Vexcel UltraCam Osprey 4.1", "curves": None},
    "vexcel_ucem3": {
        "name": "UltraCam Eagle Mark 3",
        "bands": {"blue": (425, 507), "green": (494, 576), "red": (585, 685), "nir": (689, 795), "pan": (445, 656)},
        "source": "rapport d'étalonnage Vexcel n° 397 (2020-01-30), page 13, numérisé",
        "curves": "vexcel_ultracam_eagle_m3.csv", "unit": "pct"},
    "leica_dmc3": {
        "name": "Leica DMC III",
        "bands": {"blue": (425, 487), "green": (503, 563), "red": (600, 662), "nir": (707, 807)},
        "source": "protocole d'étalonnage Leica n° 27542, pages 17, 24, 31 et 38, numérisé",
        "curves": "leica_dmc3.csv", "unit": "rel"},
}


def swissimage_sensor(year: int) -> str:
    """Caméra de SWISSIMAGE pour une année de vol (swisstopo : ADS80 jusqu'en 2016, ADS100 de 2017 à 2025, DMC-4S ensuite)."""
    if year >= 2026:
        return SENSORS["swissimage_dmc4s"]
    return SENSORS["swissimage_ads100"] if year >= 2017 else SENSORS["swissimage_ads80"]


def sensor_cameras(sensor: str) -> List[str]:
    """
    Clés de :data:`CAMERAS` des modèles cités par un champ ``sensor``, dans
    l'ordre du texte (plusieurs pour un vol à deux caméras, aucune pour un
    modèle non décrit).
    """
    hits = [(sensor.find(c["name"]), k) for k, c in CAMERAS.items() if c["name"] in sensor]
    return [k for _, k in sorted(hits)]


def spectral_response(camera: str) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
    """
    Courbes de réponse spectrale numérisées d'une caméra (clé de
    :data:`CAMERAS` dont ``curves`` n'est pas ``None``).

    Returns
    -------
    wavelength_nm : ndarray
        Longueurs d'onde, de 350 à 1000 nm par pas de 1 nm.
    bands : dict of ndarray
        Réponse de chaque bande (``blue``, ``green``, ``red``, ``nir``,
        ``pan`` si publiée) : UltraCam Eagle Mark 3, sensibilité relative
        en %, même échelle pour les quatre bandes couleur (PAN sur sa
        propre figure) ; Leica DMC III, réponse de chaque tête normalisée
        à 1. Valeurs proches de 0 non lues, mises à 0.
    """
    if camera not in CAMERAS:
        raise KeyError(f"{camera!r} : caméra inconnue ({', '.join(CAMERAS)})")
    name = CAMERAS[camera]["curves"]
    if name is None:
        raise ValueError(f"{camera} : aucune courbe publique ; bandes à mi-hauteur dans CAMERAS")
    text = resources.files("eoqual.images").joinpath("data", "spectral", name).read_text(encoding="utf-8")
    rows = list(csv.reader(text.splitlines()))
    data = np.array(rows[1:], dtype=float)
    bands = {h.rsplit("_", 1)[0]: data[:, k] for k, h in enumerate(rows[0][1:], 1)}
    return data[:, 0], bands
