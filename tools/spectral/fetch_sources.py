#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Téléchargement des documents des fabricants et extraction des figures à
numériser.

Les fiches techniques et rapports d'étalonnage restent la propriété de
leurs auteurs : ils ne sont pas versionnés. Ils sont téléchargés dans un
cache local (défaut : ``tools/spectral/cache/``, ignoré par git), et les
figures des courbes en sont extraites telles quelles (pypdf, licence BSD)
dans ``cache/figures/``.

    python tools/spectral/fetch_sources.py [--cache DOSSIER]

Dépendances hors paquet : ``pip install pypdf pillow``.
"""
from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: Documents : nom local → URL. Les deux rapports d'étalonnage portent les courbes ; les fiches donnent
#: les bandes à mi-hauteur des caméras sans courbe publique (documents techniques, capteurs.md).
SOURCES = {
    "vexcel_ucem3_calibration_report_397_2020.pdf":
        "https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/produktsupport/ucem3_397_2020-01-30.pdf",
    "leica_dmc3_calibration_protocol_27542.pdf": "http://www.pasi.ca/images/CalibProtocol_DMCIII_27542.pdf",
    "leica_ads100_datasheet.pdf": "https://www.swisstopo.admin.ch/dam/de/sd-web/YrB1lMAoTxha/ADS100-datasheet-DE.pdf",
    "leica_dmc4_datasheet.pdf": "https://www.apei.fr/images/capteurs/Leica_DMC-4_DS_973558_0822_en_LR-1.pdf",
    "vexcel_osprey41_datasheet.pdf":
        "https://aerial-survey-base.com/wp-content/uploads/2020/11/UC_Osprey_4.1_DataSheet.pdf",
}

#: Figures à numériser : nom → (document, page numérotée à partir de 1, rang de l'image dans la page).
FIGURES = {
    "ucem3_rgbn.png": ("vexcel_ucem3_calibration_report_397_2020.pdf", 13, 3),
    "ucem3_pan.png": ("vexcel_ucem3_calibration_report_397_2020.pdf", 13, 2),
    "dmc3_green.png": ("leica_dmc3_calibration_protocol_27542.pdf", 17, 0),
    "dmc3_red.png": ("leica_dmc3_calibration_protocol_27542.pdf", 24, 0),
    "dmc3_blue.png": ("leica_dmc3_calibration_protocol_27542.pdf", 31, 0),
    "dmc3_nir.png": ("leica_dmc3_calibration_protocol_27542.pdf", 38, 0),
}


def fetch(cache: Path) -> None:
    """Télécharge les documents absents du cache, puis extrait les figures (images PNG)."""
    from pypdf import PdfReader

    cache.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        path = cache / name
        if not path.exists():
            req = urllib.request.Request(url, headers={"User-Agent": "eoqual-images"})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            if not data.startswith(b"%PDF"):
                raise ValueError(f"{url} : PDF attendu")
            path.write_bytes(data)
            print(f"téléchargé : {name} ({len(data) / 1e6:.1f} Mo)")
    figs = cache / "figures"
    figs.mkdir(exist_ok=True)
    for name, (doc, page, rank) in FIGURES.items():
        image = PdfReader(cache / doc).pages[page - 1].images[rank].image.convert("RGB")
        image.save(figs / name)
        print(f"figure : {name} ({doc}, page {page})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", default=str(HERE / "cache"), help="dossier des documents (défaut : tools/spectral/cache)")
    fetch(Path(ap.parse_args(argv).cache))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
