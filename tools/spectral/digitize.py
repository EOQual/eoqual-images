#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Numérisation de courbes de réponse spectrale publiées en image (rapports d'étalonnage).

Le cadre des axes est détecté (longues lignes sombres) ; chaque courbe est repérée par
sa couleur dans l'intérieur du cadre (légende masquée) ; une valeur par colonne de pixels
(médiane des lignes du tracé), puis rééchantillonnage tous les nm.
"""
import json
import sys

import numpy as np
from PIL import Image


def frame(rgb, dark=90, frac=0.5):
    """Cadre des axes (colonnes et lignes extrêmes des longues lignes sombres), en pixels."""
    g = rgb.max(axis=2)
    d = g < dark
    cols = np.where(d.sum(0) > frac * d.shape[0] * 0.6)[0]
    rows = np.where(d.sum(1) > frac * d.shape[1] * 0.6)[0]
    return cols.min(), cols.max(), rows.min(), rows.max()


def color_mask(rgb, target, tol):
    """Pixels dont chaque canal est à moins de ``tol`` de la couleur ``target``."""
    diff = np.abs(rgb.astype(int) - np.array(target)[None, None, :]).max(axis=2)
    return diff <= tol


def digitize(path, curves, xr, yr, legend=None, frame_box=None, inset=3, step=1.0, grid=False, xlim=None, max_gap=5.0):
    """
    Courbes d'une figure : ``curves`` = {nom: (couleur RVB, tolérance)},
    ``xr``/``yr`` : valeurs des bords du cadre, ``legend`` : coin bas gauche
    de la légende (masquée), ``inset`` : marge des graduations (pixels),
    ``grid`` : retirer un quadrillage de la couleur du tracé, ``xlim`` :
    plage utile, ``max_gap`` : trou maximal interpolé (nm). Rend, par
    courbe, longueurs d'onde (pas ``step``) et réponse.
    """
    rgb = np.asarray(Image.open(path).convert("RGB"))
    c0, c1, r0, r1 = frame_box or frame(rgb)
    out = {"image": path, "frame_px": [int(c0), int(c1), int(r0), int(r1)], "x_range": xr, "y_range": yr}
    xs = lambda c: xr[0] + (c - c0) / (c1 - c0) * (xr[1] - xr[0])
    ys = lambda r: yr[0] + (r1 - r) / (r1 - r0) * (yr[1] - yr[0])
    wl = np.arange(np.ceil(xr[0]), np.floor(xr[1]) + 1, step)
    for name, (target, tol) in curves.items():
        m = color_mask(rgb, target, tol)
        m[: r0 + inset] = False
        m[r1 - inset + 1 :] = False                      # ligne de base sur le cadre : valeur 0 par défaut
        m[:, : c0 + inset] = False
        m[:, c1 - inset + 1 :] = False
        if grid:                                         # quadrillage pointillé de même couleur : lignes et colonnes presque pleines
            inner = m[r0 + inset : r1 - inset + 1, c0 + inset : c1 - inset + 1]
            bad_r = np.where(inner.mean(1) > 0.15)[0] + r0 + inset
            bad_c = np.where(inner.mean(0) > 0.15)[0] + c0 + inset
            for r in bad_r:
                m[r - 1 : r + 2] = False
            for c in bad_c:
                m[:, c - 1 : c + 2] = False
        if xlim is not None:
            ca = int(round(c0 + (xlim[0] - xr[0]) / (xr[1] - xr[0]) * (c1 - c0)))
            cb = int(round(c0 + (xlim[1] - xr[0]) / (xr[1] - xr[0]) * (c1 - c0)))
            m[:, :ca] = False
            m[:, cb + 1 :] = False
        if legend is not None:                           # (x_min, y_min) en unités : coin bas-gauche de la légende
            lc = int(round(c0 + (legend[0] - xr[0]) / (xr[1] - xr[0]) * (c1 - c0)))
            lr = int(round(r1 - (legend[1] - yr[0]) / (yr[1] - yr[0]) * (r1 - r0)))
            m[:lr, lc:] = False
        px, py = [], []
        for c in range(c0 + inset, c1 - inset + 1):
            rows = np.where(m[:, c])[0]
            if rows.size:
                px.append(xs(c))
                py.append(ys(np.median(rows)))
        px, py = np.array(px), np.array(py)
        if px.size == 0:
            raise SystemExit(f"{path} {name} : aucun pixel de la couleur {target}")
        val = np.interp(wl, px, py, left=0.0, right=0.0)
        # pas d'interpolation à travers un trou de plus de max_gap nm (tracé caché sous la marge des
        # graduations, près de 0) : valeur 0 dans le trou
        k = np.searchsorted(px, wl)
        left = px[np.clip(k - 1, 0, px.size - 1)]
        right = px[np.clip(k, 0, px.size - 1)]
        covered = (wl >= px.min()) & (wl <= px.max()) & ((right - left) <= max_gap)
        val[~covered] = 0.0
        val = np.clip(val, 0.0, None)
        out[name] = {"wavelength_nm": wl.tolist(), "response": np.round(val, 5).tolist(),
                     "pixels": int(px.size), "x_px_min": float(px.min()), "x_px_max": float(px.max())}
    return out


if __name__ == "__main__":
    spec = json.loads(sys.argv[1])
    res = digitize(**spec)
    json.dump(res, sys.stdout)
