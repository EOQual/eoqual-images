#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Courbes de réponse spectrale numérisées depuis les figures des rapports
d'étalonnage (extraites par ``fetch_sources.py`` dans ``cache/figures/``),
écrites en CSV tous les nm dans les données du paquet
(``src/eoqual/images/data/spectral/``, lues par
``eoqual.images.sensors.spectral_response``) et tracées dans
``docs/technique/images/courbes_spectrales.png``.

    python tools/spectral/fetch_sources.py
    python tools/spectral/make_curves.py [--cache DOSSIER]

Dépendances hors paquet : pillow, matplotlib. Réglages de chaque figure (axes,
couleur du tracé, légende, marge des graduations) ci-dessous ; méthode dans
numeriser_courbes.py.
"""
import argparse
import csv
from pathlib import Path

import numpy as np

from digitize import digitize

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DATA = REPO / "src" / "eoqual" / "images" / "data" / "spectral"
FIGURE = REPO / "docs" / "technique" / "images" / "courbes_spectrales.png"
FIG = HERE / "cache" / "figures"

#: Vexcel UltraCam Eagle Mark 3, rapport d'étalonnage n° 397 (2020-01-30, objectif PAN f80, couleur 27 mm),
#: page 13 : « relative intensity [%] », même échelle pour les quatre bandes couleur.
UCEM3 = [
    dict(path=FIG / "ucem3_rgbn.png", xr=[0, 1000], yr=[0, 40], legend=[860, 34], inset=13, xlim=[370, 1000],
         curves={"red": [[190, 20, 20], 60], "green": [[40, 210, 40], 80], "blue": [[0, 0, 170], 60],
                 "nir": [[190, 30, 150], 55]}),
    dict(path=FIG / "ucem3_pan.png", xr=[0, 1000], yr=[0, 40], legend=[860, 34], inset=13, xlim=[370, 960],
         curves={"pan": [[0, 0, 0], 80]}),
]
#: Leica DMC III, protocole d'étalonnage n° 27542, têtes multispectrales (pages 17, 24, 31, 38) :
#: réponse relative normalisée à 1 pour chaque tête. Quadrillage pointillé noir : retiré seulement pour
#: la courbe noire (PIR) ; ses colonnes portent aussi les graduations du cadre.
DMC3 = [
    dict(path=FIG / f"dmc3_{b}.png", xr=[300, 1000], yr=[0, 1], legend=[755, 0.92], inset=4,
         grid=(b == "nir"), xlim=lim, curves={b: [col, tol]})
    for b, col, tol, lim in (("green", [0, 255, 0], 90, [380, 740]), ("red", [255, 0, 0], 90, [380, 800]),
                             ("blue", [0, 0, 255], 90, [370, 740]), ("nir", [0, 0, 0], 70, [380, 1000]))
]


def collect(specs, figs: Path):
    """Courbes numérisées d'un jeu de figures : longueurs d'onde et réponse par bande."""
    wl, cols = None, {}
    for s in specs:
        res = digitize(**{**s, "path": str(figs / Path(s["path"]).name)})
        for k, v in res.items():
            if isinstance(v, dict):
                w = np.array(v["wavelength_nm"])
                cols[k] = np.array(v["response"])
                wl = w
    return wl, cols


def write(name, wl, cols, order, unit):
    """CSV de 350 à 1000 nm, une colonne par bande (``<bande>_<unité>``)."""
    path = DATA / f"{name}.csv"
    lo, hi = 350, 1000
    keep = (wl >= lo) & (wl <= hi)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["longueur_onde_nm"] + [f"{k}_{unit}" for k in order])
        for i in np.where(keep)[0]:
            w.writerow([int(wl[i])] + [f"{cols[k][i]:.4g}" for k in order])
    return path


def fwhm(wl, r):
    """Largeur à mi-hauteur (bornes) et longueur d'onde du maximum."""
    m = r.max()
    above = wl[r >= m / 2]
    return above.min(), above.max(), wl[r.argmax()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", default=str(HERE / "cache"), help="dossier de fetch_sources.py (défaut : tools/spectral/cache)")
    figs = Path(ap.parse_args(argv).cache) / "figures"
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"blue": "tab:blue", "green": "tab:green", "red": "tab:red", "nir": "tab:purple", "pan": "black"}
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    rows = []
    for ax, (name, specs, order, unit, title) in zip(axes, (
            ("vexcel_ultracam_eagle_m3", UCEM3, ["blue", "green", "red", "nir", "pan"], "pct",
             "Vexcel UltraCam Eagle Mark 3 (rapport d'étalonnage n° 397, 2020)"),
            ("leica_dmc3", DMC3, ["blue", "green", "red", "nir"], "rel",
             "Leica DMC III (protocole d'étalonnage n° 27542)"))):
        wl, cols = collect(specs, figs)
        write(name, wl, cols, order, unit)
        for k in order:
            ax.plot(wl, cols[k], color=colors[k], label=k.upper() if k in ("nir", "pan") else k)
            a, b, p = fwhm(wl, cols[k])
            rows.append((name, k, a, b, p))
        ax.set_title(title, fontsize=10)
        ax.set_ylabel("sensibilité relative [%]" if unit == "pct" else "réponse relative")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    axes[-1].set_xlabel("longueur d'onde [nm]")
    axes[-1].set_xlim(350, 1000)
    fig.text(0.01, 0.005, "Courbes numérisées depuis les figures des rapports (précision : quelques nm, "
             "valeurs proches de 0 non lues).", fontsize=7)
    fig.tight_layout()
    fig.savefig(FIGURE, dpi=150)
    for r in rows:
        print(f"{r[0]:26s} {r[1]:5s} largeur à mi-hauteur {r[2]:.0f}–{r[3]:.0f} nm, maximum {r[4]:.0f} nm")


if __name__ == "__main__":
    main()
