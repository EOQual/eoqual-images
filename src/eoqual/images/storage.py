#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Emplacements des images : dossier local, URL HTTP(S) ou compartiment S3.

Un emplacement est une chaîne : chemin local (``/données/images``),
URL (``https://exemple.org/images``) ou adresse S3
(``s3://compartiment/préfixe``). Les images sont lues par rasterio, qui
passe par GDAL (``/vsicurl/``, ``/vsis3/``) pour les emplacements distants
et n'en télécharge que les parties lues ; le catalogue, petit fichier
JSON, est lu en entier.

S3 (AWS ou stockage compatible) : les images sont lues par GDAL, le
catalogue par ``boto3`` (dépendance optionnelle, ``eoqual-images[s3]``).
Les deux lisent les identifiants habituels (``AWS_ACCESS_KEY_ID``,
``AWS_SECRET_ACCESS_KEY``, ``AWS_SESSION_TOKEN``, profil ``AWS_PROFILE``,
région ``AWS_REGION``). Réglages communs, par variables d'environnement :

- compartiment public : ``AWS_NO_SIGN_REQUEST=YES`` (GDAL ; pour
  ``boto3``, client anonyme, ``Config(signature_version=UNSIGNED)``) ;
- stockage compatible S3 hors AWS : point d'accès ``AWS_ENDPOINT_URL``
  (URL complète, pour ``boto3``) et ``AWS_S3_ENDPOINT`` (hôte sans
  schéma, pour GDAL), avec ``AWS_HTTPS=NO`` pour un point d'accès en HTTP
  et ``AWS_VIRTUAL_HOSTING=FALSE`` pour des adresses de la forme
  ``hôte/compartiment/clé``.

Un client ``boto3`` déjà configuré (``botocore.client.Config`` : version
de signature, adressage, délais…) se donne par :func:`set_s3_client`.
"""
from __future__ import annotations

import os
from pathlib import Path

REMOTE_SCHEMES = ("http://", "https://", "s3://")


def is_remote(location: str) -> bool:
    """``True`` pour une URL HTTP(S) ou une adresse S3."""
    return str(location).startswith(REMOTE_SCHEMES)


def normalize_root(location) -> str:
    """Racine sans barre finale ; chemin local rendu absolu."""
    text = str(location)
    if is_remote(text):
        return text.rstrip("/")
    return str(Path(text).expanduser().resolve())


def join(root: str, relative: str) -> str:
    """
    Emplacement d'un fichier du catalogue : ``relative`` s'il est déjà
    absolu (URL, adresse S3, chemin absolu), sinon relatif à ``root``.
    """
    rel = str(relative)
    if is_remote(rel) or Path(rel).is_absolute():
        return rel
    if is_remote(root):
        return f"{root.rstrip('/')}/{rel.lstrip('/')}"
    return str((Path(root) / rel).resolve())


def _s3_split(location: str):
    bucket, _, key = location[len("s3://"):].partition("/")
    return bucket, key


_S3_CLIENT = None


def set_s3_client(client) -> None:
    """
    Client ``boto3`` S3 à utiliser pour le catalogue (``None`` : client
    construit à partir des variables d'environnement). Exemple, stockage
    compatible S3 avec signature v4 ::

        import boto3
        from botocore.client import Config
        set_s3_client(boto3.client("s3", endpoint_url="https://s3.exemple.org",
                                   config=Config(signature_version="s3v4")))

    Les images, lues par GDAL, suivent les variables d'environnement
    (en-tête du module).
    """
    global _S3_CLIENT
    _S3_CLIENT = client


def _s3_client():
    if _S3_CLIENT is not None:
        return _S3_CLIENT
    try:
        import boto3
        from botocore.client import Config
    except ImportError as exc:                           # pragma: no cover — dépend de l'environnement
        raise ImportError("Lire un catalogue sur S3 demande boto3 (pip install 'eoqual-images[s3]'), ou passer "
                          "l'URL HTTPS d'un compartiment public.") from exc
    kwargs = {}
    if os.environ.get("AWS_ENDPOINT_URL"):
        kwargs["endpoint_url"] = os.environ["AWS_ENDPOINT_URL"]
    if os.environ.get("AWS_NO_SIGN_REQUEST", "").upper() in ("YES", "TRUE", "1"):
        from botocore import UNSIGNED

        kwargs["config"] = Config(signature_version=UNSIGNED)
    return boto3.client("s3", **kwargs)


def read_text(location: str, timeout: float = 30.0) -> str:
    """Contenu texte (UTF-8) d'un fichier local, HTTP(S) ou S3."""
    if location.startswith(("http://", "https://")):
        from urllib.request import urlopen

        with urlopen(location, timeout=timeout) as resp:   # noqa: S310 — schéma vérifié ci-dessus
            return resp.read().decode("utf-8")
    if location.startswith("s3://"):
        bucket, key = _s3_split(location)
        client = _s3_client()
        try:
            body = client.get_object(Bucket=bucket, Key=key)["Body"].read()
        except Exception as exc:                           # noqa: BLE001 — botocore.ClientError, réseau…
            raise FileNotFoundError(f"{location} : {exc}") from exc
        return body.decode("utf-8")
    return Path(location).read_text(encoding="utf-8")


def exists(location: str, timeout: float = 30.0) -> bool:
    """Le fichier existe-t-il ? (requête ``HEAD`` pour HTTP(S), ``head_object`` pour S3)."""
    if location.startswith(("http://", "https://")):
        from urllib.error import URLError
        from urllib.request import Request, urlopen

        try:
            with urlopen(Request(location, method="HEAD"), timeout=timeout) as resp:   # noqa: S310
                return 200 <= resp.status < 300
        except (URLError, OSError):
            return False
    if location.startswith("s3://"):
        bucket, key = _s3_split(location)
        try:
            _s3_client().head_object(Bucket=bucket, Key=key)
            return True
        except Exception:                                  # noqa: BLE001 — absent ou inaccessible
            return False
    return Path(location).is_file()


def is_directory(location: str) -> bool:
    """Racine valide : dossier local existant ; un emplacement distant est vérifié à la lecture du catalogue."""
    return is_remote(location) or Path(location).is_dir()
