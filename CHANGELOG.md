# Change Log

Versions publiées et contenu de chacune.

## Version History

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
