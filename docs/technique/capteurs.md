# Caméras et réponses spectrales (`eoqual.images.sensors`)

## 1. Objet

Le champ `sensor` du catalogue nomme la caméra de prise de vue quand le
fournisseur la publie. Le module `eoqual.images.sensors` rassemble :

- `SENSORS` : la caméra de chaque source, reprise par
  `eoqual.images.download` dans les entrées qu'il écrit ;
- `CAMERAS` : pour chaque modèle de caméra, les bandes à mi-hauteur et
  leur source ;
- `spectral_response(camera)` : les courbes de réponse spectrale
  numérisées, quand un rapport d'étalonnage public les montre (Vexcel
  UltraCam Eagle Mark 3, Leica DMC III) ;
- `sensor_cameras(sensor)` : les modèles cités par un champ `sensor`.

```python
from eoqual.images import image_info
from eoqual.images.sensors import CAMERAS, sensor_cameras, spectral_response

cams = sensor_cameras(image_info("bxl_2024_rgb_atomium").sensor)   # ["vexcel_ucem3"]
wl, bands = spectral_response(cams[0])          # 350–1000 nm, bandes blue, green, red, nir, pan
CAMERAS["leica_ads100"]["bands"]["nir"]         # (808, 882) : bande à mi-hauteur seulement
```

## 2. Caméra de chaque source

| images | caméra | certitude | source |
|---|---|---|---|
| `bxl_2024_*` (Bruxelles 2024) | Vexcel UltraCam Eagle Mark 3, focale 120 mm, vols des 20 et 21 septembre 2024 | publiée | métadonnées du jeu 791c9293… (Paradigm) |
| `bxl_2020_*` (Bruxelles 2020) | Vexcel UltraCam Eagle Mark 3, focale 100 mm, vols des 13 et 14 septembre 2020 | publiée | métadonnées du jeu d98e2b91… (Paradigm) |
| `lyon_2023_*` (Métropole de Lyon 2023) | Vexcel UltraCam Osprey 4.1 et UltraCam Eagle Mark 3, focales 120 mm (oblique) et 80 mm (nadir), juillet-août 2023 ; caméra de chaque cliché non précisée ; secteur du mont Verdun : UltraCam Eagle Mark 3, focale 120 mm, septembre 2024 | publiée | description du jeu data.gouv.fr 67d8aa28… |
| `swissimage_2023` à `2025` | Leica ADS100 (capteur à barrettes), focale 120 mm | publiée | swisstopo, service de vol (ADS100 de 2017 à 2025) |
| `swissimage_2026_*` | Leica DMC-4S (deux caméras), focale 107 mm | publiée | swisstopo, service de vol et nouveau capteur |
| `bdortho_irc_67_2021_*` | Vexcel UltraCam Eagle Mark 3, probablement en focale 120 mm | probable | l'IGN emploie trois UltraCam Eagle M3 en f120 pour la BD ORTHO et le PCRS qu'il produit (Vexcel, 2021) ; métadonnées muettes |
| `oam_*` | DJI Phantom 4 Pro, DJI FC8482, Hasselblad L2D-20c | publiée | métadonnées OpenAerialMap |
| `pcrs_*` (Haute-Garonne) | inconnue | — | projet du syndicat d'énergie de la Haute-Garonne (et du SYADEN en partie) d'après le graphe PCRS ; métadonnées muettes |
| `capitole_*`, `tlse_*`, `ort_*` (Toulouse) | inconnue | — | fiches open data muettes |
| `nancy_2023_*`, `nancy_2025_*`, `metz_2022_*` | inconnue | — | fiches DataGrandEst muettes (Nancy 2024-2025 : prises de vue par l'Europe Vue du Ciel, caméra non citée) |
| `haguenau_2025_*` | inconnue | — | fiche DataGrandEst muette |
| `stras_2017_*` | inconnue | — | fiche data.strasbourg.eu muette |
| `lyon_2018_*` | inconnue (« caméra numérique », R, V, B, PIR, vols du 17 au 20 avril 2018) | — | métadonnées Grand Lyon |
| `hds_2018_*` | inconnue (vols des 4 et 6 mai 2018) | — | fiche open data des Hauts-de-Seine |
| `nl_2025_*` | inconnue (vols confiés à des prestataires) | — | fiches NGR / PDOK muettes |
| `icgc_*` | inconnue (« càmera aèria fotogramètrica ») | — | spécifications Ortofoto local v2.0 (2025) |

## 3. Bandes à mi-hauteur (`CAMERAS`)

| clé | caméra | bleu | vert | rouge | PIR | PAN | source |
|---|---|---|---|---|---|---|---|
| `leica_ads100` | Leica ADS100 | 435–495 | 525–585 | 619–651 | 808–882 | — | fiche Leica |
| `leica_dmc4` | Leica DMC-4 (dont DMC-4S) | 420–510 | 480–590 | 580–660 | 720–850 | — | fiche Leica ; mêmes valeurs chez swisstopo |
| `vexcel_osprey41` | Vexcel UltraCam Osprey 4.1 | 420–510 | 480–600 | 580–690 | 690–800 | 430–690 | fiche Vexcel |
| `vexcel_ucem3` | Vexcel UltraCam Eagle Mark 3 | 425–507 | 494–576 | 585–685 | 689–795 | 445–656 | courbe numérisée (§4) ; la brochure ne donne pas les bandes |
| `leica_dmc3` | Leica DMC III (aucune image du catalogue) | 425–487 | 503–563 | 600–662 | 707–807 | — | courbe numérisée (§4) |

Valeurs en nm. La fiche de métadonnées SITN de SWISSIMAGE 2017 (ADS100)
donne un PIR de 675 à 850 nm, en désaccord avec la fiche Leica : la
valeur du fabricant est retenue.

## 4. Courbes numérisées (`spectral_response`)

Aucun fabricant ne publie ses courbes en tableau. Deux rapports
d'étalonnage publics les montrent en figure ; elles sont numérisées et
livrées avec le paquet (`src/eoqual/images/data/spectral/`, pas de 1 nm,
350 à 1000 nm) :

- `vexcel_ucem3` : UltraCam Eagle Mark 3, rapport d'étalonnage Vexcel
  n° 397 du 2020-01-30 (exemplaire de Lantmäteriet, objectif PAN f80,
  objectifs couleur 27 mm), page 13. Sensibilité relative en %, **même
  échelle pour les quatre bandes couleur** (le rapport entre bandes est
  conservé) ; PAN sur sa propre figure.
- `leica_dmc3` : Leica DMC III, protocole d'étalonnage n° 27542
  (pages 17, 24, 31, 38), réponse de chaque tête normalisée à 1.

![Courbes spectrales numérisées](images/courbes_spectrales.png)

Méthode (`tools/spectral/digitize.py`) : le cadre des axes est détecté
(longues lignes sombres), chaque courbe est repérée par sa couleur à
l'intérieur du cadre (légende masquée, quadrillage de même couleur
retiré pour la courbe noire de la DMC III), une valeur par colonne de
pixels (médiane des lignes du tracé), puis rééchantillonnage tous les nm.

Limites :

- **Exemplaire et objectif.** Une courbe vaut pour l'exemplaire et
  l'objectif mesurés. Bruxelles 2024 a volé avec une Eagle M3 en focale
  120 mm (objectifs couleur de 40 mm) : filtres et capteur identiques,
  transmission de l'objectif et exemplaire différents.
- **Précision de lecture.** Environ 1 nm par pixel en abscisse ; en
  ordonnée, 0,08 % (Eagle M3) ou 0,0014 (DMC III) par pixel. Les figures
  de l'Eagle M3 sont en JPEG.
- **Valeurs proches de 0.** Cachées par les graduations, elles sont
  mises à 0 : moins de 1,1 % pour l'Eagle M3, ce qui coupe la queue du
  bleu vers 560 nm et celle du PIR vers 955 nm ; moins de 0,005 pour la
  DMC III.
- **Pas d'interpolation sur un trou.** Aucune valeur n'est interpolée
  au-delà de 5 nm sans pixel lu.

Pas de courbe publique trouvée pour les Leica ADS100 et DMC-4S, ni pour
l'UltraCam Osprey 4.1 : seules leurs bandes à mi-hauteur (§3) sont
disponibles.

## 5. Reproduire les courbes

Les documents des fabricants restent la propriété de leurs auteurs : ils
ne sont pas versionnés. Deux scripts hors paquet (dépendances : pypdf,
pillow, matplotlib) :

```bash
python tools/spectral/fetch_sources.py   # documents dans tools/spectral/cache/, figures extraites (pypdf)
python tools/spectral/make_curves.py     # CSV du paquet et figure de ce document
```

Les figures sont extraites telles qu'elles sont stockées dans les PDF
(page et rang de l'image : table `FIGURES` de `fetch_sources.py`) ; les
réglages de chaque figure (axes, couleur du tracé, légende, marge des
graduations) sont dans `make_curves.py`. Depuis les documents
téléchargés, les CSV produits sont identiques octet par octet à ceux du
paquet.

## 6. Sources

- [Rapport d'étalonnage UltraCam Eagle M3 n° 397](https://www.lantmateriet.se/globalassets/geodata/geodataprodukter/produktsupport/ucem3_397_2020-01-30.pdf)
- [Protocole d'étalonnage DMC III n° 27542](http://www.pasi.ca/images/CalibProtocol_DMCIII_27542.pdf)
- [Fiche Leica ADS100](https://www.swisstopo.admin.ch/dam/de/sd-web/YrB1lMAoTxha/ADS100-datasheet-DE.pdf)
- [Fiche Leica DMC-4](https://www.apei.fr/images/capteurs/Leica_DMC-4_DS_973558_0822_en_LR-1.pdf)
- [Fiche UltraCam Osprey 4.1](https://aerial-survey-base.com/wp-content/uploads/2020/11/UC_Osprey_4.1_DataSheet.pdf)
- swisstopo : [service de vol](https://www.swisstopo.admin.ch/en/flight-service-swisstopo), [nouveau capteur](https://www.swisstopo.admin.ch/en/new-aerial-imaging-sensor)
- Bruxelles : [métadonnées 2024](https://geobru.irisnet.be/geonetwork/srv/api/records/791c9293-e20e-4189-8bdc-e73f8b2fa54c/formatters/xml), [métadonnées 2020](https://metadata.datastore.brussels/geonetwork/srv/api/records/d98e2b91-cea0-4e2b-a188-cb3c1cd7fe83/formatters/xml)
- Lyon 2023 : [jeu data.gouv.fr](https://www.data.gouv.fr/fr/datasets/67d8aa28d745b0c50db6b321/)
- IGN : [Vexcel, IGN et UCE M3](https://www.vexcel-imaging.com/news/ign-uses-three-uce-m3-for-regular-french-state-aerial-survey-production/), [présentation IGN au CRIGE PACA](https://www.crige-paca.org/wp-content/uploads/2021/11/10_ign_ortho.pdf)
- ICGC : [spécifications Ortofoto local v2.0](https://datacloud.ide.cat/especificacions/orto-local-v2r0-20250710.pdf)
