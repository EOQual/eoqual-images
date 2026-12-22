# Catalogue d'images aériennes (`eoqual.images`)

## 1. Objet

Les exemples des modules EOQual (débruitage, dématriçage, déconvolution,
réduction de résolution…) et les apprentissages ont besoin de scènes
réelles, variées et de résolution connue. `eoqual.images` donne accès à un
dossier d'images aériennes RVB décrit par un catalogue : taille du pixel
au sol (GSD), origine, licence, lien de téléchargement, valeur sans
données. Les images ne sont pas dans le paquet : elles restent dans un
dossier local ou distant (URL HTTP(S), compartiment S3, §4), désigné par
l'argument `root` ou par la variable d'environnement `EOQUAL_IMAGES`.

```python
from eoqual.images import load_catalog, read_image, sample_windows

catalog = load_catalog()                                  # EOQUAL_IMAGES
info = catalog["pcrs_564400_6264000"]                     # GSD, licence, attribution…
win = sample_windows(info, 768, 4, rng=0)                 # 4 fenêtres 768 × 768 avec données
y = read_image(info, win[0], gray=True)                   # luminance linéaire, float64 dans [0, 1]
```

`python -m eoqual.images` contrôle le catalogue : chaque fichier existe et
s'ouvre, le GSD du catalogue concorde (à 1 % près) avec le géoréférencement
du fichier quand celui-ci est en mètres, et aucun GeoTIFF du dossier
local n'est oublié.

## 2. Format du catalogue

Fichier `catalogue.json` à la racine du dossier des images :

```json
{"images": [
  {"name": "pcrs_564400_6264000", "file": "PCRS_564400_6264000.tif", "gsd": 0.05,
   "collection": "PCRS image", "source": "IGN", "licence": "Licence Ouverte (Etalab)",
   "attribution": "IGN – PCRS image",
   "url": "https://cartes.gouv.fr/telechargement/IGNF_PCRS",
   "download": "https://cartes.gouv.fr/telechargement/IGNF_PCRS"}
]}
```

| champ | obligatoire | contenu |
|---|---|---|
| `name` | oui | nom court, unique : clé d'accès |
| `file` | oui | fichier, relatif au dossier, ou emplacement absolu (chemin, `https://…`, `s3://…`) |
| `gsd` | oui | taille du pixel au sol [m] ; prime sur le géoréférencement du fichier |
| `source` | oui | producteur des données |
| `licence` | oui | licence de réutilisation |
| `attribution` | oui | mention à reproduire avec toute réutilisation |
| `url`, `download` | non | page de la source ; lien de téléchargement (fichier, ou service de la collection) |
| `collection`, `place`, `date`, `platform`, `sensor`, `notes` | non | description |
| `encoding` | non | codage des niveaux : `"srgb"` (défaut) ou `"linear"` |
| `nodata` | non | valeur RVB des pixels sans données que le fichier ne masque pas, ex. `[0, 0, 0]` |

Les champs inconnus sont conservés (`ImageInfo.extra`) : un projet peut y
ranger ses propres réglages sans changer le format.

## 3. Lecture

**Fenêtres.** Une fenêtre est `(row, col, rows, cols)` en pixels à pleine
résolution. Les images de drone dépassent 25 000 × 25 000 pixels (plus de
2 Go décompressées) : `read_image` lit une fenêtre, pas l'image entière.
Les niveaux sont rendus en flottants dans [0, 1].

**Niveaux.** `gray=True` rend la luminance relative
$Y = 0{,}2126\,R + 0{,}7152\,G + 0{,}0722\,B$ sur les niveaux linéaires
(primaires ITU-R BT.709) ; `linear=True` rend les trois bandes décodées.
Le décodage sRGB (IEC 61966-2-1) est $v/12{,}92$ pour $v \le 0{,}04045$,
$((v + 0{,}055)/1{,}055)^{2{,}4}$ au-delà. Le codage sRGB des
orthophotographies est une hypothèse (`encoding`, §2) : les producteurs
ne décrivent pas leur courbe de rendu. Les algorithmes qui simulent une
chaîne d'acquisition (flou, bruit, échantillonnage) travaillent sur les
niveaux linéaires.

**Données valides.** `valid_mask` combine le masque du fichier (masque
interne, transparence ou valeur `nodata` déclarée, lus par GDAL) et la
valeur `nodata` du catalogue. `sample_windows` tire des fenêtres dont une
fraction `min_valid` (défaut : toutes) des pixels a des données : filtre
sur un masque réduit (cellules d'un quart de fenêtre), puis vérification
à pleine résolution.

**Réduction.** `factor` réduit par moyenne des blocs, faite par GDAL sur
les niveaux codés (aperçus du fichier s'il en a) : pour un aperçu. Une
réduction à un GSD visé, sans repliement, se fait à pleine résolution
avec eoqual-resampling.

## 4. Stockage distant

Le dossier des images et chaque fichier peuvent être :

| emplacement | exemple | catalogue lu par | images lues par |
|---|---|---|---|
| dossier local | `/données/images` | fichier | GDAL |
| HTTP(S) | `https://exemple.org/images` | `urllib` | GDAL `/vsicurl/` |
| S3 (AWS ou compatible) | `s3://compartiment/images` | `boto3` (`eoqual-images[s3]`) | GDAL `/vsis3/` |

GDAL ne transfère que les parties lues, par requêtes partielles HTTP
(`Range`). À l'ouverture d'un fichier distant, `eoqual.images` désactive
le listage du dossier (`GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR`, sauf si
l'environnement fixe déjà cette option) : sans cela GDAL cherche des
fichiers annexes, ce qui est lent sur S3 et bloque sur certains serveurs.

**Format des fichiers.** Une fenêtre ne coûte que les tuiles qu'elle
touche si le fichier est tuilé, idéalement un COG (*Cloud Optimized
GeoTIFF* : tuiles et aperçus internes). Les images OpenAerialMap sont
déjà tuilées, avec aperçus internes ; une dalle en bandes non compressée
(cas des dalles PCRS téléchargées) se convertit avant dépôt :

```bash
gdal_translate -of COG -co COMPRESS=DEFLATE PCRS_564400_6264000.tif PCRS_564400_6264000_cog.tif
```

**Identifiants S3.** GDAL et `boto3` lisent les variables habituelles
(`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`,
`AWS_PROFILE`, `AWS_REGION`). Compartiment public :
`AWS_NO_SIGN_REQUEST=YES` (client `boto3` anonyme,
`Config(signature_version=UNSIGNED)`), ou l'URL HTTPS du compartiment.
Stockage compatible S3 hors AWS : `AWS_ENDPOINT_URL` (URL complète, pour
`boto3`) et `AWS_S3_ENDPOINT` (hôte, pour GDAL), avec `AWS_HTTPS=NO` pour
un point d'accès en HTTP et `AWS_VIRTUAL_HOSTING=FALSE` pour un adressage
`hôte/compartiment/clé`. Un client déjà configuré se donne par
`set_s3_client` :

```python
import boto3
from botocore.client import Config
from eoqual.images import set_s3_client

set_s3_client(boto3.client("s3", endpoint_url="https://s3.exemple.org",
                           config=Config(signature_version="s3v4")))
```

**Vérifié** (tests, §6) : le même catalogue servi en HTTP rend les mêmes
pixels et le même masque qu'en local ; catalogue lu sur S3 par un client
fourni. Lecture directe d'une image OpenAerialMap sur son compartiment
public (`https://oin-hotosm-temp.s3…`) : fenêtre 512 × 512 identique au
fichier local, 3,7 s.

## 5. Images de référence

Catalogue d'exemple : [`examples/catalogue.json`](../../examples/catalogue.json),
14 images RVB 8 bits de trois origines. Les images se téléchargent aux
liens ci-dessous ; placées dans un même dossier avec ce fichier, elles
forment un dossier `EOQUAL_IMAGES` complet.

### 5.1 Origine, licence et téléchargement

| collection | producteur | images | GSD | licence | téléchargement |
|---|---|---|---|---|---|
| PCRS image (Plan Corps de Rue Simplifié) | IGN, avec les autorités locales | 7 dalles 4000 × 4000 | 5 cm | [Licence Ouverte (Etalab)](https://www.etalab.gouv.fr/licence-ouverte-open-licence/) | [cartes.gouv.fr, IGNF_PCRS](https://cartes.gouv.fr/telechargement/IGNF_PCRS) |
| Orthophotoplan 2024 | Toulouse Métropole | 3 extraits (2048², 4096², 10240²) | 5 cm | [Licence Ouverte v2.0 (Etalab)](https://www.etalab.gouv.fr/wp-content/uploads/2017/04/ETALAB-Licence-Ouverte-v2.0.pdf) | [data.toulouse-metropole.fr, orthophotoplan-2024](https://data.toulouse-metropole.fr/explore/dataset/orthophotoplan-2024/) |
| OpenAerialMap | contributeurs (§5.2) | 4 mosaïques de drone | 1,3 à 4,7 cm | [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) | fichiers ci-dessous |

- **PCRS image** : fiche de métadonnées de la Géoplateforme (identifiant
  `IGNF_PCRS`) : licence « Licence Ouverte / Open License (compatible
  ODC-BY, CC-BY 2.0) », Lambert-93 (EPSG:2154). Le nom de chaque dalle
  donne les coordonnées Lambert-93 de son coin, en mètres.
- **Orthophotoplan 2024** : prise de vue aérienne de début août 2024,
  5 cm, RGF93 CC43 (EPSG:3943) ; licence et éditeur d'après le portail
  open data de Toulouse Métropole. Les trois fichiers sont des extraits
  autour du Capitole.
- **OpenAerialMap** : licence de chaque image d'après sa fiche
  (`https://api.openaerialmap.org/meta/<identifiant>`).

### 5.2 Images

| nom | lieu | date | GSD (cm) | taille (pixels) | producteur | fiche, fichier |
|---|---|---|---|---|---|---|
| `pcrs_564400_6264000` … `pcrs_577000_6274400` (7) | France | — | 5,00 | 4000 × 4000 | IGN | service PCRS |
| `capitole_2048`, `capitole_4096`, `capitole_10240` | Toulouse | 2024-08 | 5,00 | 2048², 4096², 10240² | Toulouse Métropole | portail open data |
| `oam_astoria_2017` | New York, Queens, Astoria | 2017-08-20 | 2,76 | 29 203 × 28 295 | Autonomous Imagery | [fiche](https://imagery.hotosm.org/browse?lat=40.7636&lon=-73.9284&zoom=15.8&selected_id=59e62b9b3d6412ef7220a5b7), [fichier](https://oin-hotosm-temp.s3.amazonaws.com/599d84b9a260c700113db299/0/e695c46d-89f3-4211-b991-7138bc0350eb.tif) |
| `oam_kingston_2017` | Kingston (New York), Stockade | 2017-08-14 | 2,95 | 31 384 × 41 561 | Autonomous Imagery | [fiche](https://imagery.hotosm.org/browse?lat=41.9333&lon=-74.0228&zoom=20.7&resolution=lt05&selected_id=59e62b9a3d6412ef7220a51f), [fichier](https://oin-hotosm-temp.s3.amazonaws.com/59942b7aa260c700113db262/0/f95c25a0-7457-4e8e-87d0-de694db41dd8.tif) |
| `oam_west10th_2026` | New York, West 10th Street | 2026-02-21 | 4,75 | 5 858 × 7 058 | WebODM (fournisseur déclaré) | [fiche](https://imagery.hotosm.org/browse?lat=40.6009&lon=-73.9805&zoom=17.0&resolution=lt05&selected_id=699a6d14e9b1102d5358f0b3), [fichier](https://oin-hotosm-temp.s3.us-east-1.amazonaws.com/699a6b40e9b1102d5358f03c/0/699a6b40e9b1102d5358f03d.tif) |
| `oam_belleville_2024` | Belleville (New Jersey) | 2024-07-05 | 1,30 | 29 738 × 20 346 | Jaie P | [fiche](https://imagery.hotosm.org/browse?lat=40.7962&lon=-74.1717&zoom=19.4&resolution=lt05&selected_id=669471001684770001c33981), [fichier](https://oin-hotosm-temp.s3.us-east-1.amazonaws.com/66946e471684770001c3397f/0/66946e471684770001c33980.tif) |

Particularités :

- `oam_astoria_2017` et `oam_kingston_2017` ont des bords noirs que le
  fichier ne masque pas (36 % et 31 % des pixels ; leur valeur `nodata`
  déclarée, −10000, est invalide pour des entiers 8 bits) : le catalogue
  les déclare (`"nodata": [0, 0, 0]`).
- `oam_belleville_2024` est géoréférencée en degrés (EPSG:4326) : son GSD
  vient de la fiche OpenAerialMap.
- Les quatre images OpenAerialMap sont compressées en JPEG (artefacts de
  blocs possibles à pleine résolution) ; les dalles PCRS et les extraits
  de Toulouse ne le sont pas, ou sans perte (DEFLATE).

### 5.3 Réutilisation

Toute réutilisation (figure, jeu dérivé, poids appris publiés) mentionne
la source : le champ `attribution` du catalogue. La Licence Ouverte
demande la mention de la source et de la date de dernière mise à jour des
données ; CC-BY 4.0 demande le crédit de l'auteur, un lien vers la
licence et l'indication des modifications.

## 6. Tests

`pytest` (GeoTIFF synthétiques ; aucun échec sur 30 graines
`EOQUAL_TEST_SEED`) :

- catalogue : champs, valeurs par défaut, variable `EOQUAL_IMAGES`, erreurs
  (champ manquant, nom en double, GSD nul, codage inconnu, fichier absent,
  nom inconnu) ;
- lecture : image entière et fenêtre égales aux données écrites, luminance
  et décodage sRGB, image linéaire, réduction par blocs (écart à la
  moyenne exacte ≤ 1/255), fenêtres hors image refusées ;
- masque : masque interne, bord noir déclaré dans le catalogue ;
- tirage : fenêtres toutes valides, reproductibles avec une graine, échec
  signalé quand aucune n'existe ;
- couleur : aller-retour sRGB à 1e-12, valeurs de la norme ;
- distant : même catalogue servi par un serveur HTTP local à requêtes
  partielles (mêmes pixels, même masque) ; catalogue sur S3 par un client
  fourni ;
- contrôle du catalogue : écart de GSD, fichier non catalogué ;
- avec `EOQUAL_IMAGES` défini : chaque image du dossier réel s'ouvre, une
  fenêtre valide se lit, GSD cohérent.

## 7. Limites

- Images RVB seulement (trois premières bandes).
- La réduction `factor` est un aperçu (moyenne GDAL sur niveaux codés).
- Le codage sRGB est supposé, pas mesuré.
- La lecture distante dépend du réseau ; une image en bandes non tuilée
  (dalles PCRS d'origine) se lit à distance bien plus lentement qu'un COG.
