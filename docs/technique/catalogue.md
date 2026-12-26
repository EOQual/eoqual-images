# Catalogue d'images aériennes (`eoqual.images`)

## 1. Objet

Les exemples des modules EOQual (débruitage, dématriçage, déconvolution,
réduction de résolution…) et les apprentissages ont besoin de scènes
réelles, variées et de résolution connue. `eoqual.images` donne accès à un
dossier d'images aériennes décrit par un catalogue : taille du pixel au
sol (GSD), bandes, origine, licence, lien de téléchargement, valeur sans
données. Les images sont en R, V, B, en infrarouge couleur (proche
infrarouge, rouge, vert) ou en R, V, B, proche infrarouge (§2, champ
`bands`). Les images ne sont pas dans le paquet : elles restent dans un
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
du fichier quand celui-ci est en mètres, et aucun GeoTIFF ni JPEG 2000 du
dossier local (sous-dossiers compris) n'est oublié.

## 2. Format du catalogue

Fichier `catalogue.json` à la racine du dossier des images :

```json
{"images": [
  {"name": "pcrs_564400_6264000", "file": "PCRS/PCRS_564400_6264000.tif", "gsd": 0.05,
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
| `bands` | non | bandes du fichier dans l'ordre : `["red", "green", "blue"]` (défaut), `["nir", "red", "green"]` (infrarouge couleur), `["red", "green", "blue", "nir"]` |

Les champs inconnus sont conservés (`ImageInfo.extra`) : un projet peut y
ranger ses propres réglages sans changer le format. Le catalogue de
référence (§6) en emploie six : `split` (`train` ou `test`, rôle pour
l'apprentissage), `landscape` (type de paysage), `locality` et `content`
(lieu et contenu observé), `center` (centre de l'extrait dans le système
de la source) et `pair` (extrait de même emprise dans l'autre composition,
RVB ou infrarouge).

## 3. Lecture

**Fenêtres.** Une fenêtre est `(row, col, rows, cols)` en pixels à pleine
résolution. Les images de drone dépassent 25 000 × 25 000 pixels (plus de
2 Go décompressées) : `read_image` lit une fenêtre, pas l'image entière.
Les niveaux sont rendus en flottants dans [0, 1].

**Niveaux.** `gray=True` rend la luminance relative
$Y = 0{,}2126\,R + 0{,}7152\,G + 0{,}0722\,B$ sur les niveaux linéaires
(primaires ITU-R BT.709) ; `linear=True` rend les trois bandes décodées.
Les deux sont refusés (`ValueError`) pour une image dont `bands` n'est pas
R, V, B : la luminance d'une composition infrarouge n'a pas de sens ;
`read_image` rend alors les trois premières bandes dans l'ordre du
fichier.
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

**Vérifié** (tests, §7) : le même catalogue servi en HTTP rend les mêmes
pixels et le même masque qu'en local ; catalogue lu sur S3 par un client
fourni. Lecture directe d'une image OpenAerialMap sur son compartiment
public (`https://oin-hotosm-temp.s3…`) : fenêtre 512 × 512 identique au
fichier local, 3,7 s.

## 5. Téléchargement

`eoqual.images.download` (ligne de commande `python -m
eoqual.images.download <fournisseur> …`) télécharge ou extrait des images
de onze sources ouvertes, les vérifie et les décrit au catalogue
(`--catalogue`). Un fichier n'est renommé qu'après vérification (taille,
système de coordonnées, emprise) ; un extrait est refusé si plus de 1 % de
ses pixels sont blancs ou hors du masque du fichier (zone non couverte).
Les extraits sont écrits en GeoTIFF tuilé 512 × 512, compressé sans perte
(DEFLATE), avec aperçus internes ; une quatrième bande proche infrarouge
est gardée et marquée comme telle. Les sources en COG ou en fichiers
tuilés sont lues à distance par fenêtres : seul l'extrait est transféré.

| fournisseur (commande) | GSD | bandes | accès | compression de la source | licence |
|---|---|---|---|---|---|
| PCRS image, IGN (`pcrs`) | 5 cm | R, V, B | dalle 200 m (GetMap WMS) : index de téléchargement, sinon graphe PCRS de l'ANCT ; certaines servies par leur producteur (CA de Haguenau 2025) | aucune | Licence Ouverte (Etalab) ; Haguenau : Licence Ouverte v2.0 |
| Orthophotoplan, Toulouse Métropole (`toulouse`) | 5 cm | R, V, B | dalle 1 750 × 1 250 m (API du portail), extraits locaux | JPEG 2000 | Licence Ouverte v2.0 |
| DataGrandEst (`datagrandest`) | 5 cm (Nancy 2022, 2023, 2025, Metz 2022) ; 20 cm (BD ORTHO IGN) | R, V, B ; BD ORTHO : R, V, B ou PIR, R, V | COG lus à distance | Nancy 2023 sans perte ; autres JPEG q. 90 (Nancy 2025 : COG tiré d'un ECW) | Licence Ouverte v2.0 ; BD ORTHO : Licence Ouverte |
| Métropole de Lyon (`lyon`) | 5 cm (2023, CRAIG) ; 8 cm (2018) | R, V, B et PIR, R, V aux mêmes emprises | dalles 200 m (2023) ou 1 km (2018) lues à distance | 2023 sans perte ; 2018 RVB sans compression, IRC JPEG | Licence Ouverte v2.0 |
| Hauts-de-Seine (`hautsdeseine`) | 8 cm (2018) | R, V, B | dalle 1 km zippée (JPEG + .jgw), extraits gardés | JPEG (≈ q. 80) | Licence Ouverte |
| swisstopo, SWISSIMAGE 10 cm (`swisstopo`) | 10 cm (plaine) | R, V, B ; dès 2026 R, V, B, PIR (ortho vraie) | COG 1 km (API STAC) | JPEG q. 95 ; 2026 sans perte | conditions OGD swisstopo, mention « ©swisstopo » |
| Pays-Bas, Beeldmateriaal.nl (`paysbas`) | 5 ou 8 cm (2025) ; 8 cm (2024, 2026) | R, V, B ; PIR, R, V | dalles 1 km (index du portail) lues à distance | JPEG | CC-BY 4.0 |
| Catalogne, ICGC orthophoto locale (`icgc`) | 10 cm | R, V, B ; PIR, R, V | COG par commune et par année | JPEG, masque hors commune | CC-BY 4.0 |
| Bruxelles-Capitale, Paradigm (`bruxelles`) | 5 cm (2020, 2023, 2024) | R, V, B ; PIR, R, V | dalles 1 km (flux Atom), TIFF zippé lu à distance ; 2020 : dalle ECW téléchargée, extrait décodé par ecw2tiff (extra `[ecw]`) | aucune (zip deflate) ; 2020 : ECW avec perte (≈ 15:1) | CC0 1.0 ; 2020 : CC-BY 4.0 |
| Eurométropole de Strasbourg, OrthoImage PSMV 2017 (`strasbourg`) | 2,5 cm | R, V, B | ECW de 1 Go zippé, téléchargé une fois, extraits décodés par ecw2tiff (extra `[ecw]`) | ECW avec perte (≈ 27:1) | Licence Ouverte v2.0 |
| OpenAerialMap (`oam`) | 1 à 5 cm | R, V, B | fichier d'origine par identifiant | variable (souvent JPEG) | CC-BY 4.0 |

Particularités vérifiées :

- **Ordre des bandes infrarouge couleur.** Toutes les compositions
  « IRC », « CIR » ou « NIR » de ces sources sont dans l'ordre proche
  infrarouge, rouge, vert : documenté par l'IGN pour la BD ORTHO
  (descriptif de contenu DC_BDORTHO_2-0), vérifié pour les autres sur une
  zone commune avec la composition RVB (canal 2 corrélé au rouge et canal 3
  au vert à plus de 0,99 ; canal 1 fort sur la végétation). SWISSIMAGE 2026
  porte R, V, B, PIR dans un même fichier (quatrième bande marquée NIR).
- **Conventions des noms de dalles.** Coin haut gauche (PCRS, Toulouse,
  Lyon 2023 en hm, Hauts-de-Seine en km, Pays-Bas 2024) ou bas gauche
  (Lyon 2018, SWISSIMAGE, Pays-Bas 2025, Bruxelles, en km) : les outils
  cherchent la dalle par son emprise, pas par son nom, quand l'index la
  donne.
- **Pays-Bas.** Prises de vue de printemps (arbres sans feuilles). En 2025,
  5 cm sur les blocs volés avec le lidar AHN, 8 cm ailleurs : le GSD est lu
  dans la dalle. L'index (20 à 40 Mo) est gardé dans
  `Beeldmateriaal_NL/.index/`.
- **Hauts-de-Seine.** Le JPEG ne porte pas de système de coordonnées ;
  l'extrait reçoit EPSG:3949 (RGF93 CC49).
- **Caméra (`sensor`).** Remplie d'après les métadonnées publiées par
  chaque fournisseur (table `SENSORS` d'`eoqual.images.sensors`),
  absente quand la caméra n'est pas publiée ; caméra de chaque source,
  bandes à mi-hauteur et courbes de réponse spectrale :
  [Caméras et réponses spectrales](capteurs.md).
- **Bruxelles 2020 (ECW).** Le 5 cm n'est diffusé qu'en ECW, que GDAL ne
  lit qu'avec le pilote propriétaire du SDK ERDAS. La dalle (≈ 70 Mo
  zippée) est téléchargée dans un dossier temporaire, l'extrait est décodé
  par [ecw2tiff](https://github.com/itamarwe/ecw2tiff) (décodeur libre en
  Rust, licence MIT, extra `[ecw]`) puis écrit comme les autres extraits ;
  la dalle est effacée. Les en-têtes sont en ECW v2 : ecw2tiff n'en déduit
  pas le code EPSG, la projection (« EPSG:31370 »), l'origine, le pas et la
  taille sont contrôlés avant décodage et EPSG:31370 est écrit dans
  l'extrait. Le décodeur a été vérifié sur la dalle 148176 de 2023,
  diffusée en ECW et en TIFF de la même prise de vue (extrait de 2048²) :
  alignement exact, biais inférieur à 0,15 niveau, PSNR de 36,0 à
  37,2 dB selon la bande, sans structure sur la grille des blocs de 64
  pixels de l'ECW, 71 % de l'énergie de l'écart au-delà de la moitié de la
  fréquence de Nyquist : l'écart est la perte de compression (≈ 15:1),
  pas un défaut de décodage. Il n'a pas été comparé au SDK ERDAS. Les
  fichiers .ers nomment les bandes « Red, Green, Blue » dans les deux
  compositions ; l'ordre proche infrarouge, rouge, vert de la composition
  « NIR » a été vérifié comme pour les autres sources. L'orthophoto 2020
  est publiée sous CC-BY 4.0 (fiche de métadonnées), 2023 et 2024 sous
  CC0 1.0. Quand une dalle est diffusée en TIFF et en ECW (2021 à 2024),
  le TIFF, sans perte, est seul utilisé.
- **OpenAerialMap.** Images de drone de qualité inégale (géométrie, flou
  de bougé) et de couverture ponctuelle : à choisir une par une ; l'outil
  ne télécharge que les identifiants demandés.

- **Strasbourg, OrthoImage PSMV 2017.** Ortho vraie calculée sur le
  photomaillage 3D des vols du 18 octobre 2017 (pas de dévers des
  bâtiments ; artefacts possibles : textures étirées, ombres mélangées,
  éléments mobiles partiels), limitée au périmètre sauvegardé. Le pas est
  de 2,5 cm (les fiches annoncent 3 cm). L'en-tête ECW ne porte pas de
  projection (« LOCAL ») : CC48 (EPSG:3948) vient du nom du fichier,
  vérifié par la position de la cathédrale. Un extrait dont plus de 1 % des
  pixels sont noirs (hors du périmètre) est refusé.
- **Nancy 2025.** Ortho 2024 (25 juin) actualisée le 28 avril 2025 sur un
  tiers de la zone urbanisée ; un extrait n'est accepté que s'il tient
  entièrement dans les emprises publiées de la mise à jour (shapefile de
  DataGrandEst, `dge_zones`), pour ne garder que des pixels de 2025. Le
  COG (JPEG q. 90) est tiré de l'ECW du producteur (étiquette
  `COMPRESSION_RATE_TARGET`).
- **CA de Haguenau, PCRS 2025.** L'index de téléchargement PCRS de l'IGN
  renvoie vers le WMS de la CA (vols des 8 et 9 août 2025) ; les dalles
  sont décrites d'après la fiche DataGrandEst (producteur, Licence
  Ouverte v2.0, date de vol) et nommées `haguenau_2025_<x>_<y>`
  (table `PCRS_PRODUCERS`). La forêt au nord du territoire vient de la
  BD ORTHO (20 cm rééchantillonnés) : à éviter comme image à 5 cm.

Sources non retenues : Strasbourg 2018 et 2022 à 5 cm (chacune un
fichier unique, ECW de 40 Go ou JPEG 2000 de 147 Go, dans un zip deflate,
sans lecture par fenêtres ; le WMS et le WCS de DataGrandEst, couches
`EMS_Ortho_2018` et `EMS_Ortho_2022`, servent une version à 10 cm : un
GetMap à 5 cm n'est qu'un suréchantillonnage, sans énergie au-delà de la
moitié de la fréquence de Nyquist), Flandre (récent à 25 cm).

## 6. Images de référence

Catalogue d'exemple : [`examples/catalogue.json`](../../examples/catalogue.json),
174 images 8 bits de onze sources, rangées par fournisseur dans des
sous-dossiers. Les extraits se recréent avec les commandes du §5 (champ
`center` de chaque entrée) ; les planches ci-dessous se refont avec
`examples/contact_sheets.py`.

`examples/context_sheets.py` fait, par fournisseur, une planche de
situation (`<racine>/<fournisseur>/situation.png`) : chaque image y est
encadrée en rouge sur une orthophoto de son voisinage, quatre fois plus
large par défaut (`--factor`). L'emprise vient du géoréférencement du
fichier, reprojeté en EPSG:3857. La planche vérifie donc aussi ce
géoréférencement, et montre où se trouve chaque extrait dans la dalle ou
la ville d'origine. Le fond vient du WMS national, choisi par le code
EPSG de l'image ou, à défaut, par la position de son centre :

| pays | service | couche |
|---|---|---|
| France | Géoplateforme de l'IGN | `ORTHOIMAGERY.ORTHOPHOTOS` (BD ORTHO) |
| Suisse | swisstopo | `ch.swisstopo.swissimage` |
| Pays-Bas | PDOK | `Actueel_orthoHR` |
| Catalogne | ICGC | `ortofoto_color_vigent` |
| Belgique | IGN Belgique | `orthoimage_coverage` |
| États-Unis | USGS | NAIP, `USGSNAIPImagery:NaturalColor` |

Les fonds téléchargés sont gardés dans `<racine>/.situation/`. Ces
planches ne sont pas reproduites ici, car les fonds relèvent des
conditions de chaque service.

### 6.1 Contenu

| sous-dossier | images | GSD | bandes | rôle |
|---|---|---|---|---|
| `PCRS/` | 47 dalles | 5 cm | R, V, B | 33 apprentissage, 14 test |
| `Orthophotoplan_Toulouse_Metropole/` | 2 dalles, 9 extraits | 5 cm | R, V, B | 6 extraits d'apprentissage |
| `Data_Grand_Est/` | 19 extraits (dont 10 de Nancy 2025), 1 dalle | 5 cm ; 20 cm | R, V, B ; PIR, R, V | 19 apprentissage |
| `CA_Haguenau/` | 10 dalles PCRS 2025 | 5 cm | R, V, B | apprentissage |
| `Strasbourg/` | 10 extraits (PSMV 2017) | 2,5 cm | R, V, B | apprentissage |
| `Metropole_de_Lyon/` | 16 extraits (8 paires) | 5 et 8 cm | R, V, B / PIR, R, V | apprentissage |
| `Hauts_de_Seine/` | 5 extraits | 8 cm | R, V, B | apprentissage |
| `swisstopo/` | 9 extraits | 10 cm | 5 × R, V, B, PIR ; 4 × R, V, B | apprentissage |
| `Beeldmateriaal_NL/` | 14 extraits (7 paires) | 5 et 8 cm | R, V, B / PIR, R, V | apprentissage |
| `ICGC_Catalunya/` | 8 extraits (4 paires) | 10 cm | R, V, B / PIR, R, V | apprentissage |
| `Bruxelles/` | 20 extraits (10 paires) : 2024 et 2020, sites distincts | 5 cm | R, V, B / PIR, R, V | apprentissage |
| `OpenAerialMap/` | 4 mosaïques de drone | 1,3 à 4,7 cm | R, V, B | — |

Les extraits d'apprentissage évitent les zones des dalles de test PCRS
(Toulouse) ; leur type de paysage (`landscape`) vient de l'examen des
planches.

### 6.2 Planches

PCRS image (IGN) :

![PCRS](images/planche_PCRS.jpg)

Orthophotoplan de Toulouse Métropole :

![Toulouse Métropole](images/planche_Orthophotoplan_Toulouse_Metropole.jpg)

DataGrandEst (Grand Nancy, Metz, BD ORTHO IRC) :

![DataGrandEst](images/planche_Data_Grand_Est.jpg)

Métropole de Lyon :

![Métropole de Lyon](images/planche_Metropole_de_Lyon.jpg)

Hauts-de-Seine :

![Hauts-de-Seine](images/planche_Hauts_de_Seine.jpg)

SWISSIMAGE (vignettes en couleurs vraies ; la bande PIR n'est pas montrée) :

![swisstopo](images/planche_swisstopo.jpg)

Beeldmateriaal.nl :

![Pays-Bas](images/planche_Beeldmateriaal_NL.jpg)

ICGC, orthophoto locale :

![Catalogne](images/planche_ICGC_Catalunya.jpg)

Bruxelles-Capitale :

![Bruxelles](images/planche_Bruxelles.jpg)

CA de Haguenau (PCRS 2025) :

![Haguenau](images/planche_CA_Haguenau.jpg)

Strasbourg, OrthoImage PSMV 2017 :

![Strasbourg](images/planche_Strasbourg.jpg)

OpenAerialMap :

![OpenAerialMap](images/planche_OpenAerialMap.jpg)

### 6.3 Images OpenAerialMap

| nom | lieu | date | GSD (cm) | taille (pixels) | producteur | fiche, fichier |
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
  blocs possibles à pleine résolution).

### 6.4 Réutilisation

Toute réutilisation (figure, jeu dérivé, poids appris publiés) mentionne
la source : le champ `attribution` du catalogue. La Licence Ouverte
demande la mention de la source et de la date de dernière mise à jour des
données ; CC-BY 4.0 demande le crédit de l'auteur, un lien vers la
licence et l'indication des modifications ; les conditions de swisstopo
demandent la mention « ©swisstopo » ; CC0 n'impose rien.

## 7. Tests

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
- téléchargement, sans réseau (réponses simulées) : coordonnées
  Lambert-93, noms de dalles de chaque fournisseur, tuile vectorielle,
  index PCRS puis graphe, dalle refusée si blanche ou décalée, API de
  Toulouse, sources DataGrandEst, index des Pays-Bas (fichiers annexes
  écartés, index gardé), flux Atom de Bruxelles (TIFF préféré à l'ECW,
  flux ECW seul, licence de 2020), zip des Hauts-de-Seine (calage .jgw,
  EPSG ajouté), extrait ECW (décodeur simulé : pixels, géoréférencement,
  géométrie refusée, dossier temporaire effacé, ecw2tiff absent ;
  Strasbourg : plusieurs extraits pour un téléchargement, en-tête sans
  projection, extrait noir écarté), polygones de shapefile (trous,
  carré contenu), emprises de Nancy 2025, dalles PCRS de Haguenau,
  extraits (pixels, tuiles, aperçus), quatre
  bandes avec PIR, masque du fichier, ligne de commande DataGrandEst,
  refus de la luminance d'une image infrarouge couleur ;
- avec `EOQUAL_IMAGES` défini : chaque image du dossier réel s'ouvre, une
  fenêtre valide se lit (luminance des images R, V, B), GSD cohérent.

## 8. Limites

- `read_image` rend trois bandes : la quatrième (PIR des images R, V, B,
  PIR) se lit avec rasterio.
- La réduction `factor` est un aperçu (moyenne GDAL sur niveaux codés).
- Le codage sRGB est supposé, pas mesuré.
- Un extrait ECW (Bruxelles 2020) demande le téléchargement de la dalle
  entière, et son décodage n'est validé que par comparaison au TIFF
  d'une autre année (2023), pas au SDK ERDAS.
- La lecture distante dépend du réseau ; une image en bandes non tuilée
  (dalles PCRS d'origine) se lit à distance bien plus lentement qu'un COG.
