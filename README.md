<p align="center">
  <img src="resources/eoqual_rounded.png" alt="EOQual" width="280">
</p>

# eoqual-images

Images aériennes pour les exemples et l'apprentissage des modules EOQual :
un catalogue décrit chaque image (taille du pixel au sol, origine,
licence, lien de téléchargement, valeur sans données), et le paquet les
lit par fenêtres, qu'elles soient dans un dossier local, sur un serveur
HTTP(S) ou dans un compartiment S3. Voir les
**[documents techniques](docs/technique/catalogue.md)** pour le format du
catalogue, la lecture, le stockage distant et l'origine et la licence des
images de référence.

## Sommaire

1. [Installation](#installation)
2. [Démarrage rapide](#démarrage-rapide)
3. [Images de référence](#images-de-référence)
4. [Licence](#licence)

## Installation

```bash
pip install "eoqual-images @ git+https://github.com/EOQual/eoqual-images.git"
pip install "eoqual-images[s3] @ git+https://github.com/EOQual/eoqual-images.git"   # catalogue sur S3 (boto3)
```

Dépendances : numpy, rasterio (GDAL, qui lit aussi les fichiers
distants) ; boto3 en option.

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

[`examples/catalogue.json`](examples/catalogue.json) décrit 14 images RVB
8 bits, à télécharger aux liens indiqués :

| collection | producteur | GSD | licence |
|---|---|---|---|
| PCRS image (7 dalles) | IGN | 5 cm | Licence Ouverte (Etalab) |
| Orthophotoplan 2024 (3 extraits, Toulouse) | Toulouse Métropole | 5 cm | Licence Ouverte v2.0 (Etalab) |
| OpenAerialMap (4 images de drone) | Autonomous Imagery, WebODM, Jaie P | 1,3 à 4,7 cm | CC-BY 4.0 |

Origine détaillée, liens de téléchargement et conditions de réutilisation :
[§5 des documents techniques](docs/technique/catalogue.md#5-images-de-référence).

## Licence

Code sous licence MIT ([license.txt](license.txt)). Les images ne sont
pas distribuées avec le paquet et restent sous la licence de leur
producteur (§5.3 des documents techniques) : toute réutilisation en
mentionne la source.
