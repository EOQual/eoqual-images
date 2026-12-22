#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Niveaux des images : décodage sRGB et luminance.

Les orthophotographies 8 bits sont en général codées en sRGB : leurs
niveaux ne sont pas proportionnels à la luminance de la scène. Les
algorithmes qui simulent une chaîne d'acquisition (flou, bruit,
échantillonnage) doivent travailler sur des niveaux linéaires.
"""
from __future__ import annotations

import numpy as np

#: Poids de la luminance relative Y à partir de R, G, B linéaires (primaires
#: ITU-R BT.709, celles du sRGB).
LUMINANCE_WEIGHTS = (0.2126, 0.7152, 0.0722)


def srgb_to_linear(values):
    """
    Décodage sRGB (IEC 61966-2-1) : niveaux codés dans [0, 1] → niveaux
    linéaires dans [0, 1].

    ``v / 12.92`` pour ``v ≤ 0.04045``, ``((v + 0.055) / 1.055)^2.4``
    au-delà.
    """
    v = np.asarray(values, dtype=np.float64)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(values):
    """Codage sRGB, réciproque de :func:`srgb_to_linear` (pour l'affichage)."""
    v = np.asarray(values, dtype=np.float64)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.clip(v, 0.0, None) ** (1 / 2.4) - 0.055)


def luminance(rgb, *, encoding: str = "srgb"):
    """
    Luminance relative ``Y`` d'une image RVB ``(…, 3)`` dans [0, 1].

    Parameters
    ----------
    rgb : array_like
        Niveaux dans [0, 1], dernier axe R, G, B.
    encoding : {"srgb", "linear"}
        Codage des niveaux : ``"srgb"`` les décode d'abord
        (:func:`srgb_to_linear`), ``"linear"`` les prend tels quels.

    Returns
    -------
    np.ndarray
        ``0.2126 R + 0.7152 G + 0.0722 B`` sur les niveaux linéaires.
    """
    rgb = np.asarray(rgb, dtype=np.float64)
    if rgb.shape[-1] != 3:
        raise ValueError(f"Image RVB attendue (dernier axe de taille 3) : {rgb.shape}.")
    if encoding == "srgb":
        rgb = srgb_to_linear(rgb)
    elif encoding != "linear":
        raise ValueError("encoding vaut 'srgb' ou 'linear'.")
    return rgb @ np.asarray(LUMINANCE_WEIGHTS)
