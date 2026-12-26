<p align="center">
  <img src="resources/eoqual_rounded.png" alt="EOQual" width="280">
</p>

# eoqual-images

📖 **Documentation en ligne : <https://eoqual.github.io/eoqual-images/>** — documents techniques, notes de version et référence de l'API.

Images aériennes pour les exemples et l'apprentissage des modules EOQual :
un catalogue décrit chaque image (taille du pixel au sol, origine,
licence, lien de téléchargement, valeur sans données), et le paquet les
lit par fenêtres, qu'elles soient dans un dossier local, sur un serveur
HTTP(S) ou dans un compartiment S3. Voir les
**[documents techniques](docs/technique/catalogue.md)** pour le format du
catalogue, la lecture, le stockage distant et l'origine et la licence des
images de référence, et **[caméras et réponses spectrales](docs/technique/capteurs.md)**
pour la caméra de chaque source, ses bandes à mi-hauteur et les courbes
de réponse spectrale numérisées (`eoqual.images.sensors`).

## Sommaire

1. [Installation](#installation)
2. [Démarrage rapide](#démarrage-rapide)
3. [Images de référence](#images-de-référence)
4. [Documentation](#documentation)
5. [Licence](#licence)

## Installation

```bash
pip install "eoqual-images @ git+https://github.com/EOQual/eoqual-images.git"
pip install "eoqual-images[s3] @ git+https://github.com/EOQual/eoqual-images.git"   # catalogue sur S3 (boto3)
pip install "eoqual-images[ecw] @ git+https://github.com/EOQual/eoqual-images.git"  # téléchargement ECW (ecw2tiff)
```

Dépendances : numpy, rasterio (GDAL, qui lit aussi les fichiers
distants) ; en option boto3, et ecw2tiff (décodeur ECW libre) pour
télécharger les orthophotos de Bruxelles 2020, diffusées en ECW
seulement.

## Démarrage rapide

Le dossier des images (avec son `catalogue.json`) est désigné par la
variable d'environnement `EOQUAL_IMAGES`, ou par l'argument `root` :

```bash
export EOQUAL_IMAGES=/données/images              # ou https://…, s3://compartiment/images
python -m eoqual.images                           # contrôle du catalogue
```

```python
from eoqual.images import load_catalog, read_image, sample_windows

catalog = load_catalog()
for name, info in catalog.items():
    print(name, info.gsd, info.licence, info.attribution)

windows = sample_windows("oam_astoria_2017", 1024, 8, rng=0)   # fenêtres sans bord noir
y = read_image("oam_astoria_2017", windows[0], gray=True)      # luminance linéaire dans [0, 1]
```

## Images de référence

[`examples/catalogue.json`](examples/catalogue.json) décrit 174 images
8 bits de onze sources ouvertes, rangées par fournisseur :

| fournisseur | GSD | bandes | licence |
|---|---|---|---|
| PCRS image, IGN (47 dalles) | 5 cm | R, V, B | Licence Ouverte (Etalab) |
| Orthophotoplan, Toulouse Métropole | 5 cm | R, V, B | Licence Ouverte v2.0 |
| DataGrandEst (Nancy 2022-2025, Metz, BD ORTHO) | 5 cm ; 20 cm | R, V, B ; PIR, R, V | Licence Ouverte |
| CA de Haguenau (PCRS 2025, 10 dalles) | 5 cm | R, V, B | Licence Ouverte v2.0 |
| Eurométropole de Strasbourg (PSMV 2017) | 2,5 cm | R, V, B | Licence Ouverte v2.0 |
| Métropole de Lyon | 5 et 8 cm | R, V, B ; PIR, R, V | Licence Ouverte v2.0 |
| Hauts-de-Seine | 8 cm | R, V, B | Licence Ouverte |
| swisstopo, SWISSIMAGE | 10 cm | R, V, B ; R, V, B, PIR (2026) | conditions OGD, « ©swisstopo » |
| Pays-Bas, Beeldmateriaal.nl | 5 et 8 cm | R, V, B ; PIR, R, V | CC-BY 4.0 |
| Catalogne, ICGC | 10 cm | R, V, B ; PIR, R, V | CC-BY 4.0 |
| Bruxelles-Capitale, Paradigm (2020, 2024) | 5 cm | R, V, B ; PIR, R, V | CC0 1.0 ; 2020 : CC-BY 4.0 |
| OpenAerialMap (4 images de drone) | 1,3 à 4,7 cm | R, V, B | CC-BY 4.0 |

Téléchargement vérifié et description au catalogue :

```bash
python -m eoqual.images.download pcrs PCRS_568600_6260800 --catalogue
python -m eoqual.images.download swisstopo 2026 --extract swissimage_2026_geneve 2500380 1117437 4096 --catalogue
python -m eoqual.images.download --help                      # onze fournisseurs
```

Méthodes, ordre des bandes, licences et planches d'aperçus :
[§5 et §6 des documents techniques](docs/technique/catalogue.md#5-téléchargement).
`examples/contact_sheets.py` fait les planches d'aperçus, et
`examples/context_sheets.py` les planches de situation : chaque image y
est encadrée sur une orthophoto de son voisinage, tirée du WMS national.

## Documentation

```
docs/
├── conf.py, Makefile    moteur Sphinx (MyST) : `make html` → docs/_build/html
├── index.md             page d'accueil du site
├── technique/           documents techniques (catalogue, sources, licences ; caméras et réponses spectrales)
│   └── images/          planches d'aperçus par fournisseur, courbes spectrales
├── changelog.md         inclut CHANGELOG.md
└── api/                 référence de l'API, générée (non versionnée)
```

Les courbes spectrales se refont avec `tools/spectral/` (documents des
fabricants téléchargés dans un cache non versionné, puis numérisés :
[capteurs.md, §5](docs/technique/capteurs.md)).

Les documents se lisent tels quels sur GitHub ; le site (documents,
notes de version, API) est publié sur GitHub Pages à chaque push sur
`main` (`.github/workflows/docs.yml`).

## Licence

Code sous licence MIT ([license.txt](license.txt)). Les images ne sont
pas distribuées avec le paquet et restent sous la licence de leur
producteur (§6.4 des documents techniques) : toute réutilisation en
mentionne la source.
