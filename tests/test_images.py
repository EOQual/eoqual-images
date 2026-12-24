"""
Catalogue, lecture par fenêtres, masque des données, tirage de fenêtres et
emplacements distants, sur des GeoTIFF synthétiques (aucune image réelle
requise).
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import threading

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
from rasterio.transform import from_origin  # noqa: E402

from eoqual.images import (CATALOG_FILE, ENV_VAR, georeferenced_gsd, image_info, image_shape,  # noqa: E402
                           linear_to_srgb, load_catalog, luminance, read_image, sample_windows, srgb_to_linear,
                           valid_mask)
from eoqual.images import storage  # noqa: E402
from eoqual.images.__main__ import main as check_main  # noqa: E402

SEED = int(os.environ.get("EOQUAL_TEST_SEED", "0"))


def _geotiff(path, data, *, gsd=0.05, mask=None, tiled=True):
    """GeoTIFF RVB uint8 ``(3, H, W)`` en UTM 31N, masque interne facultatif."""
    _, h, w = data.shape
    profile = dict(driver="GTiff", width=w, height=h, count=3, dtype="uint8", crs="EPSG:32631",
                   transform=from_origin(500000.0, 4800000.0, gsd, gsd))
    if tiled:
        profile.update(tiled=True, blockxsize=64, blockysize=64)
    with rasterio.Env(GDAL_TIFF_INTERNAL_MASK=True):
        with rasterio.open(path, "w", **profile) as ds:
            ds.write(data)
            if mask is not None:
                ds.write_mask(mask.astype(np.uint8) * 255)


def _entry(name, file, **kw):
    return dict(name=name, file=file, gsd=0.05, source="test", licence="CC0", attribution="test", **kw)


@pytest.fixture
def folder(tmp_path):
    rng = np.random.default_rng(SEED)
    plain = rng.integers(0, 256, (3, 200, 300), dtype=np.uint8)
    _geotiff(tmp_path / "plain.tif", plain)
    # bord noir non masqué (catalogue : nodata = 0, 0, 0)
    border = rng.integers(1, 256, (3, 256, 256), dtype=np.uint8)
    border[:, :, :96] = 0
    _geotiff(tmp_path / "border.tif", border)
    # masque interne : moitié haute invalide
    masked = rng.integers(0, 256, (3, 256, 256), dtype=np.uint8)
    m = np.ones((256, 256), bool)
    m[:128] = False
    _geotiff(tmp_path / "masked.tif", masked, mask=m)
    catalog = {"images": [_entry("plain", "plain.tif", url="https://example.org/plain",
                                 download="https://example.org/plain.tif"),
                          _entry("border", "border.tif", nodata=[0, 0, 0]),
                          _entry("masked", "masked.tif", encoding="linear")]}
    (tmp_path / CATALOG_FILE).write_text(json.dumps(catalog), encoding="utf-8")
    return tmp_path, {"plain": plain, "border": border, "masked": masked, "mask": m}


def test_catalogue_champs_et_erreurs(folder, monkeypatch):
    root, _ = folder
    cat = load_catalog(root)
    assert list(cat) == ["plain", "border", "masked"]
    info = cat["plain"]
    assert info.gsd == 0.05 and info.encoding == "srgb" and info.nodata is None and not info.is_remote
    assert info.path == (root / "plain.tif").resolve() and info.download == "https://example.org/plain.tif"
    assert cat["border"].nodata == (0, 0, 0) and cat["masked"].encoding == "linear"
    monkeypatch.setenv(ENV_VAR, str(root))                  # dossier par la variable d'environnement
    assert image_info("plain") == info
    with pytest.raises(KeyError, match="plain"):          # le message liste les noms disponibles
        image_info("inconnue")
    monkeypatch.delenv(ENV_VAR)
    with pytest.raises(FileNotFoundError, match=ENV_VAR):
        load_catalog()
    bad = [{"images": [{"name": "x", "file": "plain.tif"}]},                                  # champs manquants
           {"images": [_entry("a", "plain.tif"), _entry("a", "plain.tif")]},                  # nom en double
           {"images": [dict(_entry("a", "plain.tif"), gsd=0)]},                               # GSD nul
           {"images": [dict(_entry("a", "plain.tif"), encoding="gamma")]}]                    # codage inconnu
    for doc in bad:
        (root / CATALOG_FILE).write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(ValueError):
            load_catalog(root)
    (root / CATALOG_FILE).write_text(json.dumps({"images": [_entry("a", "absente.tif")]}), encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="absente"):
        load_catalog(root)
    assert "a" in load_catalog(root, check_files=False)


def test_lecture_fenetre_luminance_reduction(folder):
    root, d = folder
    plain = d["plain"].astype(np.float64) / 255
    assert image_shape("plain", root) == (200, 300)
    assert georeferenced_gsd("plain", root) == pytest.approx((0.05, 0.05))
    full = read_image("plain", root=root)
    np.testing.assert_array_equal(full, np.moveaxis(plain, 0, -1))
    win = read_image("plain", (10, 20, 50, 70), root=root)
    np.testing.assert_array_equal(win, np.moveaxis(plain[:, 10:60, 20:90], 0, -1))
    gray = read_image("plain", (10, 20, 50, 70), root=root, gray=True)
    np.testing.assert_allclose(gray, srgb_to_linear(win) @ np.array([0.2126, 0.7152, 0.0722]), rtol=1e-12)
    np.testing.assert_allclose(read_image("plain", (0, 0, 8, 8), root=root, linear=True),
                               srgb_to_linear(full[:8, :8]), rtol=1e-12)
    # image linéaire : linear sans effet, luminance sans décodage
    masked = np.moveaxis(d["masked"].astype(np.float64) / 255, 0, -1)
    np.testing.assert_array_equal(read_image("masked", root=root, linear=True), masked)
    np.testing.assert_allclose(read_image("masked", root=root, gray=True), masked @ np.array([0.2126, 0.7152, 0.0722]),
                               rtol=1e-12)
    # réduction par moyenne des blocs : écart à la moyenne exacte ≤ arrondi 8 bits (1/255)
    red = read_image("plain", (0, 0, 200, 300), root=root, factor=4)
    ref = full.reshape(50, 4, 75, 4, 3).mean(axis=(1, 3))
    assert red.shape == (50, 75, 3) and np.abs(red - ref).max() <= 1 / 255 + 1e-12
    for bad in ((190, 0, 20, 10), (0, 0, 0, 5), (-1, 0, 5, 5)):
        with pytest.raises(ValueError):
            read_image("plain", bad, root=root)
    with pytest.raises(ValueError):
        read_image("plain", root=root, factor=0)


def test_masque_des_donnees(folder):
    root, d = folder
    assert valid_mask("plain", root=root).all()
    np.testing.assert_array_equal(valid_mask("border", root=root), ~np.all(d["border"] == 0, axis=0))
    np.testing.assert_array_equal(valid_mask("masked", root=root), d["mask"])
    np.testing.assert_array_equal(valid_mask("masked", (100, 0, 60, 40), root=root), d["mask"][100:160, :40])


def test_tirage_de_fenetres_valides(folder):
    root, d = folder
    rng = np.random.default_rng(SEED)
    for name, ok in (("border", ~np.all(d["border"] == 0, axis=0)), ("masked", d["mask"])):
        wins = sample_windows(name, 64, 10, rng=rng, root=root)
        assert len(wins) == 10
        for r, c, h, w in wins:
            assert (h, w) == (64, 64) and ok[r : r + h, c : c + w].all()
    a = sample_windows("plain", 32, 5, rng=SEED, root=root)
    assert a == sample_windows("plain", 32, 5, rng=SEED, root=root)          # graine : reproductible
    with pytest.raises(RuntimeError):                                        # aucune fenêtre 200 × 200 valide
        sample_windows("masked", 200, 1, rng=0, root=root, max_tries=20)
    with pytest.raises(ValueError):
        sample_windows("plain", 500, 1, root=root)


def test_couleur():
    v = np.linspace(0, 1, 1001)
    np.testing.assert_allclose(linear_to_srgb(srgb_to_linear(v)), v, atol=1e-12)
    assert float(srgb_to_linear(0.5)) == pytest.approx(((0.5 + 0.055) / 1.055) ** 2.4, rel=1e-15)
    assert float(srgb_to_linear(0.04)) == pytest.approx(0.04 / 12.92, rel=1e-15)
    assert float(luminance(np.ones(3))) == pytest.approx(1.0, rel=1e-15)
    with pytest.raises(ValueError):
        luminance(np.ones(4))


def test_emplacements():
    assert storage.is_remote("s3://b/p") and storage.is_remote("https://h/x") and not storage.is_remote("/tmp/x")
    assert storage.join("s3://b/images", "a.tif") == "s3://b/images/a.tif"
    assert storage.join("https://h/images", "sous/a.tif") == "https://h/images/sous/a.tif"
    assert storage.join("/data", "https://h/a.tif") == "https://h/a.tif"            # emplacement absolu gardé
    assert storage.normalize_root("https://h/images/") == "https://h/images"


@pytest.fixture
def http_folder(folder):
    root, d = folder
    handler = functools.partial(_QuietHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}", root, d
    server.shutdown()


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    """Serveur de fichiers avec requêtes partielles (``Range: bytes=a-b``), comme S3 ; GDAL en a besoin."""

    def log_message(self, *args):                         # pas de journal dans la sortie des tests
        pass

    def do_GET(self):                                     # noqa: N802 — nom imposé par http.server
        spec = self.headers.get("Range", "")
        path = self.translate_path(self.path)
        if not spec.startswith("bytes=") or not os.path.isfile(path):
            return super().do_GET()
        size = os.path.getsize(path)
        first, _, last = spec[len("bytes="):].partition("-")
        start, end = int(first), min(int(last) if last else size - 1, size - 1)
        with open(path, "rb") as fh:
            fh.seek(start)
            body = fh.read(end - start + 1)
        self.send_response(206)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes")
        super().end_headers()


def test_dossier_distant_http(http_folder):
    """Même catalogue servi en HTTP : mêmes descriptions, mêmes pixels, même masque (GDAL /vsicurl/)."""
    url, root, d = http_folder
    cat = load_catalog(url)
    assert cat["plain"].location == f"{url}/plain.tif" and cat["plain"].is_remote
    with pytest.raises(ValueError):
        _ = cat["plain"].path
    win = (10, 20, 50, 70)
    np.testing.assert_array_equal(read_image("plain", win, root=url), read_image("plain", win, root=root))
    np.testing.assert_array_equal(valid_mask("border", root=url), valid_mask("border", root=root))
    assert storage.exists(f"{url}/plain.tif") and not storage.exists(f"{url}/absente.tif")


class _FakeS3:
    """Client S3 factice (``get_object``, ``head_object``) servant un dossier local : compartiment/clé → fichier."""

    def __init__(self, root):
        self.root = root

    def _file(self, Bucket, Key):                         # noqa: N803 — noms de boto3
        path = self.root / Key
        if Bucket != "compartiment" or not path.is_file():
            raise FileNotFoundError(f"s3://{Bucket}/{Key}")
        return path

    def get_object(self, Bucket, Key):                    # noqa: N803
        import io

        return {"Body": io.BytesIO(self._file(Bucket, Key).read_bytes())}

    def head_object(self, Bucket, Key):                   # noqa: N803
        return {"ContentLength": self._file(Bucket, Key).stat().st_size}


def test_catalogue_sur_s3_avec_client_fourni(folder):
    """Catalogue lu sur S3 par le client donné à set_s3_client ; emplacements s3:// des images."""
    from eoqual.images import set_s3_client

    root, _ = folder
    set_s3_client(_FakeS3(root))
    try:
        cat = load_catalog("s3://compartiment")
        assert cat["plain"].location == "s3://compartiment/plain.tif" and cat["plain"].is_remote
        assert storage.exists("s3://compartiment/plain.tif") and not storage.exists("s3://compartiment/absente.tif")
        with pytest.raises(FileNotFoundError):
            load_catalog("s3://autre")
    finally:
        set_s3_client(None)


def test_controle_du_catalogue(folder, capsys):
    root, d = folder
    assert check_main(["--root", str(root)]) == 0
    _geotiff(root / "orpheline.tif", d["plain"], gsd=0.1)
    doc = json.loads((root / CATALOG_FILE).read_text(encoding="utf-8"))
    doc["images"].append(dict(_entry("faux_gsd", "orpheline.tif"), gsd=0.05))
    (root / CATALOG_FILE).write_text(json.dumps(doc), encoding="utf-8")
    assert check_main(["--root", str(root)]) == 0
    out = capsys.readouterr().out
    assert "faux_gsd : GSD du catalogue 5.00 cm, du fichier 10.00 cm" in out
    (root / "seule.tif").write_bytes((root / "plain.tif").read_bytes())
    check_main(["--root", str(root)])
    assert "seule.tif : absent du catalogue" in capsys.readouterr().out
    (root / "PCRS").mkdir()
    (root / "PCRS" / "rangee.tif").write_bytes((root / "plain.tif").read_bytes())
    doc["images"].append(_entry("rangee_cataloguee", "PCRS/rangee.tif"))
    (root / CATALOG_FILE).write_text(json.dumps(doc), encoding="utf-8")
    (root / "PCRS" / "oubliee.tif").write_bytes((root / "plain.tif").read_bytes())
    check_main(["--root", str(root)])
    out = capsys.readouterr().out
    assert "rangee_cataloguee |" in out and "rangee.tif : absent" not in out
    assert "PCRS/oubliee.tif : absent du catalogue" in out


@pytest.mark.skipif(not os.environ.get(ENV_VAR), reason=f"{ENV_VAR} non défini : pas de dossier d'images réel")
def test_dossier_reel():
    """Dossier réel (EOQUAL_IMAGES) : chaque image s'ouvre, une fenêtre valide se lit, GSD cohérent."""
    for name, info in load_catalog().items():
        geo = georeferenced_gsd(info)
        assert geo is None or abs(geo[0] - info.gsd) <= 0.01 * info.gsd, name
        r, c, h, w = sample_windows(info, 256, 1, rng=SEED)[0]
        rgb = info.extra.get("bands", ["red", "green", "blue"])[:3] == ["red", "green", "blue"]
        img = read_image(info, (r, c, h, w), gray=rgb)               # luminance des images RVB seulement
        assert img.shape == ((256, 256) if rgb else (256, 256, 3)) and 0.0 <= img.min() and img.max() <= 1.0
