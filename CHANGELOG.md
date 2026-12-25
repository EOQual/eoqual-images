# Change Log

Versions publiées et contenu de chacune.

## Version History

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
