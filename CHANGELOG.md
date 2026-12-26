# Change Log

Versions publiées et contenu de chacune.

## Version History

0.4.1 (2026-12-26)

:   -   `examples/context_sheets.py` : une planche de situation par
        fournisseur. Chaque image y est encadrée en rouge sur une
        orthophoto de son voisinage. L'emprise vient du géoréférencement
        du fichier, et le fond du WMS national (France, Suisse, Pays-Bas,
        Catalogne, Belgique, États-Unis), choisi par le code EPSG de
        l'image ou par la position de son centre. Les fonds sont gardés
        dans un cache.

0.4.0 (2026-12-26)

:   -   `sensors` : nouveau module. `SENSORS` et `swissimage_sensor`
        (déplacés de `download`, qui les réexporte), `CAMERAS` (bandes à
        mi-hauteur de cinq modèles de caméra et leur source),
        `spectral_response` (courbes numérisées de la Vexcel UltraCam
        Eagle Mark 3 et de la Leica DMC III, livrées avec le paquet),
        `sensor_cameras` (modèles cités par un champ `sensor`).
    -   `tools/spectral/` : téléchargement des documents des fabricants
        dans un cache non versionné et extraction des figures
        (`fetch_sources.py`, pypdf), numérisation (`digitize.py`,
        `make_curves.py`) ; CSV reproduits à l'octet près.
    -   Documents techniques : « Caméras et réponses spectrales »
        (`capteurs.md`) ; le catalogue y renvoie pour les caméras.

0.3.0 (2026-12-25)

:   -   `download` : orthophotos de Bruxelles 2020 (flux `2020`),
        diffusées en ECW seulement : dalle téléchargée, extrait décodé
        par ecw2tiff (`ecw_extract`, extra `[ecw]`), géométrie contrôlée
        et EPSG:31370 écrit ; licence CC-BY 4.0 et caméra (UltraCam
        Eagle Mark 3, 100 mm) de la fiche de métadonnées. `bxl_tiles`
        rend le format de chaque dalle (TIFF préféré quand les deux
        existent), `bxl_find` cherche la dalle d'un point.
    -   `download` : le TIFF d'une dalle de Bruxelles est cherché par
        son nom réel dans le zip (`zip_members`, répertoire central lu
        par une requête partielle) ; le flux `2023`, dont le TIFF ne
        porte pas le nom du zip, échouait.
    -   Catalogue d'exemple : 10 extraits de Bruxelles 2020
        (5 paires R, V, B / PIR, R, V sur des sites absents de 2024 :
        quartier européen, Tour & Taxis, gare du Midi, Bois de la
        Cambre, Neerpede), planche refaite.
    -   `download` : OrthoImage PSMV 2017 de Strasbourg (`strasbourg`,
        2,5 cm, ECW décodé par ecw2tiff) ; `ecw_extracts` tire
        plusieurs extraits d'un seul téléchargement, accepte un en-tête
        sans projection et écarte les extraits noirs.
    -   `download` : Grand Nancy 2025 (`nancy_2025`), extraits limités
        aux emprises de la mise à jour (`dge_zones`, `shp_polygons`,
        `square_in_polygons`).
    -   `download` : dalles PCRS servies par leur producteur
        (`PCRS_PRODUCERS`) : CA de Haguenau 2025, décrite d'après sa
        fiche (Licence Ouverte v2.0, vol des 8 et 9 août 2025).
    -   Catalogue d'exemple : 174 images de onze sources ; 10 extraits
        de Strasbourg PSMV 2017, 10 de Nancy 2025, 10 dalles de
        Haguenau 2025 ; planches refaites.
    -   Documents techniques : Hexagon retiré ; Strasbourg 2018 et 2022
        écartés (fichiers uniques de 40 et 147 Go ; WMS et WCS à 10 cm
        seulement).
    -   README : lien vers la documentation en ligne, section
        Documentation.

0.2.2 (2026-12-25)

:   -   `download` : champ `sensor` rempli par les entrées de Bruxelles
        2024, Lyon 2023, SWISSIMAGE (selon l'année) et BD ORTHO IGN
        (2021 et après, « probable »), d'après les métadonnées publiées
        (table `SENSORS`, `swissimage_sensor`) ; catalogue d'exemple
        aligné (PCRS sans caméra : non publiée).

0.2.1 (2026-12-24)

:   -   Tests : le JPEG de test des Hauts-de-Seine est écrit par
        rasterio ; Pillow n'est plus requis pour les tests (échec de
        l'intégration continue en 0.2.0, paquet inchangé).
    -   `examples/contact_sheets.py` : Pillow requis, indiqué dans la
        documentation du script.

0.2.0 (2026-12-24)

:   -   `download` : téléchargement vérifié et description au catalogue
        (`python -m eoqual.images.download`) pour dix sources : PCRS
        image (index de téléchargement, graphe PCRS de l'ANCT),
        orthophotoplan de Toulouse Métropole, DataGrandEst, Métropole de
        Lyon, Hauts-de-Seine, SWISSIMAGE (swisstopo), Beeldmateriaal.nl,
        orthophoto locale de l'ICGC, orthophotos de Bruxelles,
        OpenAerialMap ; extraits lus à distance par fenêtres, contrôle
        des pixels blancs et du masque, quatrième bande PIR gardée.
    -   Champ `bands` du catalogue ; `read_image` refuse `gray` et
        `linear` pour une image qui n'est pas R, V, B.
    -   `python -m eoqual.images` : sous-dossiers et fichiers JPEG 2000
        contrôlés.
    -   `examples/contact_sheets.py` : planches d'aperçus par
        fournisseur.
    -   Catalogue d'exemple : 134 images de dix sources, rangées par
        fournisseur (documents techniques §5 et §6).

0.1.0 (2026-12-22)

:   -   Création du dépôt : images aériennes pour les exemples et
        l'apprentissage des modules EOQual.
    -   `catalog` : catalogue `catalogue.json` d'un dossier d'images
        (`load_catalog`, `image_info`, `ImageInfo` : GSD, source,
        licence, attribution, lien de téléchargement, valeur sans
        données), dossier par `root` ou `EOQUAL_IMAGES`.
    -   `reader` : lecture par fenêtres (`read_image`, luminance ou
        bandes linéaires, réduction d'aperçu), masque des données
        (`valid_mask`), tirage de fenêtres valides (`sample_windows`),
        GSD du géoréférencement (`georeferenced_gsd`).
    -   `storage` : dossiers et fichiers locaux, HTTP(S) ou S3 (GDAL ;
        catalogue S3 par `boto3`, extra `s3`, client configurable par
        `set_s3_client`).
    -   `color` : décodage et codage sRGB, luminance.
    -   `python -m eoqual.images` : contrôle du catalogue.
    -   Catalogue d'exemple `examples/catalogue.json` : 14 images (PCRS
        de l'IGN, orthophotoplan 2024 de Toulouse Métropole, quatre
        images de drone OpenAerialMap), origine, licence et
        téléchargement dans `docs/technique/catalogue.md` §5.
