"""
eoqual.images — Images aériennes pour les exemples et l'apprentissage des modules EOQual.

Les images restent dans un dossier, local ou distant (URL HTTP(S),
compartiment S3), désigné par l'argument ``root`` ou la variable
d'environnement ``EOQUAL_IMAGES`` et décrit par un ``catalogue.json`` :
GSD, origine, licence, attribution, valeur sans données.

- :mod:`eoqual.images.catalog` : lecture et contrôle du catalogue
  (``load_catalog``, ``image_info``, ``ImageInfo``) ;
- :mod:`eoqual.images.reader`  : lecture par fenêtres, masque des
  données, tirage de fenêtres valides (``read_image``, ``valid_mask``,
  ``sample_windows``) ;
- :mod:`eoqual.images.color`   : décodage sRGB et luminance ;
- :mod:`eoqual.images.storage` : emplacements locaux, HTTP(S) et S3 ;
- :mod:`eoqual.images.download` : téléchargement vérifié et description
  au catalogue (PCRS image de l'IGN, orthophotoplan de Toulouse
  Métropole, DataGrandEst ; ``python -m eoqual.images.download``) ;
- :mod:`eoqual.images.sensors` : caméras des sources, bandes à
  mi-hauteur, courbes de réponse spectrale numérisées
  (``spectral_response``).

>>> from eoqual.images import load_catalog, read_image, sample_windows
>>> catalog = load_catalog()                       # EOQUAL_IMAGES
>>> win = sample_windows("pcrs_564400_6264000", 768, 1, rng=0)[0]
>>> y = read_image("pcrs_564400_6264000", win, gray=True)
"""

from .catalog import CATALOG_FILE, ENV_VAR, ImageInfo, image_info, images_root, load_catalog
from .color import linear_to_srgb, luminance, srgb_to_linear
from .storage import set_s3_client
from .reader import georeferenced_gsd, image_shape, read_image, sample_windows, valid_mask

__version__ = "0.4.1"
__title__ = "eoqual.images"
__description__ = "Aerial images (catalogue, windowed reading, local or remote) for EOQual examples and training"
__url__ = "https://github.com/EOQual/eoqual-images"
__author__ = "Olivier Amram"

__all__ = ["CATALOG_FILE", "ENV_VAR", "ImageInfo", "image_info", "images_root", "load_catalog", "linear_to_srgb",
           "luminance", "srgb_to_linear", "georeferenced_gsd", "image_shape", "read_image", "sample_windows",
           "valid_mask", "set_s3_client"]
