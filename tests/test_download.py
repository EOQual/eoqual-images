"""
Téléchargement (``eoqual.images.download``) sans réseau : réponses des
services simulées, tuile vectorielle construite ici, GeoTIFF synthétiques
servis par ``file://``.
"""
from __future__ import annotations

import json
import os
import urllib.error

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
from rasterio.transform import from_origin  # noqa: E402

from eoqual.images import download as dl  # noqa: E402
from eoqual.images import load_catalog, read_image  # noqa: E402

SEED = int(os.environ.get("EOQUAL_TEST_SEED", "0"))


# --- encodage protobuf minimal (tuile vectorielle de test) -----------------

def _vint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _ld(field, payload):
    return _vint(field << 3 | 2) + _vint(len(payload)) + payload


def _mvt(features, name="pcrs_dalle"):
    """Tuile vectorielle d'une couche : ``features`` = liste de dict de chaînes ou d'entiers."""
    keys, values, body = [], [], b""
    for props in features:
        tags = []
        for k, v in props.items():
            if k not in keys:
                keys.append(k)
            enc = _ld(1, v.encode()) if isinstance(v, str) else _vint(4 << 3) + _vint(v)
            if enc not in values:
                values.append(enc)
            tags += [keys.index(k), values.index(enc)]
        packed = b"".join(_vint(t) for t in tags)
        body += _ld(2, _ld(2, packed))
    layer = _ld(1, name.encode()) + body + b"".join(_ld(3, k.encode()) for k in keys) \
        + b"".join(_ld(4, v) for v in values) + _vint(15 << 3) + _vint(2)
    return _ld(3, layer)


def _tif(path, crs, left, top, size, gsd, rng, white=False):
    data = np.full((3, size, size), 255, np.uint8) if white else rng.integers(0, 256, (3, size, size), dtype=np.uint8)
    with rasterio.open(path, "w", driver="GTiff", width=size, height=size, count=3, dtype="uint8", crs=crs,
                       transform=from_origin(left, top, gsd, gsd)) as d:
        d.write(data)
    return data


# --- coordonnées et noms ------------------------------------------------------

def test_lambert93_aller_retour():
    for x, y in [(568700.0, 6260700.0), (130000.0, 6800000.0), (1200000.0, 6100000.0)]:
        lat, lon = dl.lambert93_to_wgs84(x, y)
        x2, y2 = dl.wgs84_to_lambert93(lat, lon)
        assert abs(x2 - x) < 1e-6 and abs(y2 - y) < 1e-6
    lat, lon = dl.lambert93_to_wgs84(700000.0, 6600000.0)   # origine de la projection : 46,5° N, 3° E
    assert abs(lat - 46.5) < 1e-9 and abs(lon - 3.0) < 1e-12


def test_noms_de_dalles():
    assert dl.pcrs_tile_name(568700, 6260700) == "PCRS_568600_6260800"
    assert dl.pcrs_tile_name(568600, 6260800) == "PCRS_568600_6261000"      # bord haut : dalle du dessus
    # dalles publiées par Toulouse Métropole (noms de l'API)
    assert dl.toulouse_tile_name(1574412.5, 2268312.5, 2024) == "ORT_2024_1574165_2269250"
    assert dl.toulouse_tile_name(1576000, 2264000, 2022) == "ORT_2022_1575915_2264250"
    assert dl.toulouse_tile_name(1567200, 2260000, 2024) == "ORT_2024_1567165_2260500"
    assert dl.toulouse_bounds("ORT_2022_1575915_2264250") == (1575915, 2263000, 1577665, 2264250)
    with pytest.raises(ValueError):
        dl.toulouse_bounds("ORT_1575915_2264250")


def test_tuile_vectorielle():
    feats = [{"name": "PCRS_1_2", "url": "https://a", "timestamp": "2020-01-01"}, {"name": "PCRS_3_4", "n": 7}]
    assert dl.mvt_features(_mvt(feats)) == feats
    import gzip
    assert dl.mvt_features(gzip.compress(_mvt(feats))) == feats


# --- PCRS --------------------------------------------------------------------

def test_pcrs_index_puis_graphe(monkeypatch):
    calls = []

    def fake_get(url, timeout=120, tries=4):
        calls.append(url)
        if "IGNF_PCRS-produit" in url:
            if "graphe" in fake_get.mode:
                raise urllib.error.HTTPError(url, 404, "vide", None, None)
            return _mvt([{"name": "PCRS_568600_6260800", "url": "https://index/568600", "timestamp": "2020-01-01"}])
        props = {"licence": fake_get.licence, "diffusion_layer": "PCRS.LAMB93", "nom_acteur": "Producteur"}
        return json.dumps({"features": [{"properties": props}]}).encode()

    monkeypatch.setattr(dl, "_get", fake_get)
    monkeypatch.setattr(dl.time, "sleep", lambda s: None)
    fake_get.mode, fake_get.licence = "index", "ouvert_lo"
    rec = dl.pcrs_lookup("PCRS_568600_6260800")
    assert rec == {"name": "PCRS_568600_6260800", "url": "https://index/568600", "date": "2020-01-01",
                   "producer": "", "origin": "index"}
    fake_get.mode = "graphe"
    rec = dl.pcrs_lookup("PCRS_573200_6279000")
    assert rec["origin"] == "graphe" and rec["producer"] == "Producteur" and rec["date"] == ""
    assert "BBOX=573200,6278800,573400,6279000&WIDTH=4000&HEIGHT=4000" in rec["url"]
    assert sum("IGNF_PCRS-produit" in c for c in calls) == 4                  # 1 + 3 essais sur 404
    fake_get.licence = "restreint"
    assert dl.pcrs_lookup("PCRS_573200_6279000") is None
    e = dl.pcrs_entry(dict(rec, origin="graphe"), "PCRS/PCRS_573200_6279000.tif", split="train")
    assert e["name"] == "pcrs_573200_6279000" and e["split"] == "train" and "graphe PCRS" in e["notes"]


def test_telechargement_pcrs_verifie(monkeypatch, tmp_path):
    rng = np.random.default_rng(SEED)
    good, white, shifted = tmp_path / "bon.tif", tmp_path / "blanc.tif", tmp_path / "decale.tif"
    small = 400                                           # dalle réduite : 400 px de 0,5 m
    _tif(good, "EPSG:2154", 568600, 6260800, small, 0.5, rng)
    _tif(white, "EPSG:2154", 568600, 6260800, small, 0.5, rng, white=True)
    _tif(shifted, "EPSG:2154", 568800, 6260800, small, 0.5, rng)
    monkeypatch.setattr(dl, "PCRS_PIXELS", small)
    urls = {"PCRS_568600_6260800": good.as_uri()}
    monkeypatch.setattr(dl, "pcrs_lookup", lambda n: {"name": n, "url": urls[n], "date": "", "producer": "",
                                                       "origin": "index"} if n in urls else None)
    dest = tmp_path / "PCRS"
    recs = dl.download_pcrs(["PCRS_568600_6260800", "PCRS_1_2"], dest, log=lambda s: None)
    assert [r["name"] for r in recs] == ["PCRS_568600_6260800"] and (dest / "PCRS_568600_6260800.tif").exists()
    for bad in (white, shifted):
        urls["PCRS_568600_6260800"] = bad.as_uri()
        (dest / "PCRS_568600_6260800.tif").unlink(missing_ok=True)
        with pytest.raises(ValueError):
            dl.download_pcrs(["PCRS_568600_6260800"], dest, log=lambda s: None)
        assert not list(dest.glob("*.tif")) and not list(dest.glob("*.part"))


# --- Toulouse Métropole ------------------------------------------------------------

def test_toulouse_api(monkeypatch):
    def fake_get(url, timeout=120, tries=4):
        assert "orthophotoplan-2024/records" in url and "num_dalle" in url
        rec = {"num_dalle": "ORT_2024_1574165_2269250", "lien_image": "https://ftp/ORT_2024_1574165_2269250.jp2"}
        if fake_get.old:
            rec = {"num_dalle": "ORT_2024_1574165_2269250", "zip_file": "x.zip"}
        return json.dumps({"results": [rec] if fake_get.found else []}).encode()

    monkeypatch.setattr(dl, "_get", fake_get)
    fake_get.found, fake_get.old = True, False
    rec = dl.toulouse_lookup("ORT_2024_1574165_2269250")
    assert rec == {"name": "ORT_2024_1574165_2269250", "year": 2024, "url": "https://ftp/ORT_2024_1574165_2269250.jp2",
                   "date": "2024-08"}
    e = dl.toulouse_entry(rec, "tlse", "T/tlse.tif", place="Toulouse", source_tile=rec["name"], split="train")
    assert e["collection"] == "Orthophotoplan 2024" and e["licence"] == "Licence Ouverte v2.0 (Etalab)"
    assert "ORT_2024_1574165_2269250" in e["notes"] and e["split"] == "train"
    fake_get.old = True
    with pytest.raises(ValueError):
        dl.toulouse_lookup("ORT_2024_1574165_2269250")
    fake_get.found = False
    assert dl.toulouse_lookup("ORT_2024_1574165_2269250") is None


# --- extraits et catalogue ------------------------------------------------------

def test_extrait_et_catalogue(tmp_path):
    rng = np.random.default_rng(SEED)
    src = tmp_path / "dalle.tif"
    data = _tif(src, "EPSG:3943", 1574165.0, 2269250.0, 1200, 0.05, rng)
    out = dl.extract(src, (1574165.0 + 0.05 * 600, 2269250.0 - 0.05 * 500), 512, tmp_path / "sous" / "ext.tif")
    with rasterio.open(out) as d:
        assert (d.width, d.height) == (512, 512) and d.crs.to_epsg() == 3943
        assert np.array_equal(d.read(), data[:, 244:756, 344:856])
        assert d.overviews(1) == [2] and d.block_shapes[0] == (512, 512) and d.compression.name == "deflate"
        assert abs(d.bounds.left - (1574165.0 + 0.05 * 344)) < 1e-6
    with pytest.raises(ValueError):
        dl.extract(src, (1574165.0, 2269250.0), 512, tmp_path / "hors.tif")
    e = {"name": "ext", "file": "sous/ext.tif", "gsd": 0.05, "source": "s", "licence": "l", "attribution": "a"}
    dl.add_to_catalog([e], tmp_path)
    dl.add_to_catalog([dict(e, place="lieu")], tmp_path)                       # mise à jour, pas de doublon
    cat = load_catalog(tmp_path)
    assert list(cat) == ["ext"] and cat["ext"].place == "lieu"
    assert np.array_equal(np.rint(read_image("ext", root=tmp_path) * 255).astype(np.uint8),
                          data[:, 244:756, 344:856].transpose(1, 2, 0))


# --- DataGrandEst ----------------------------------------------------------------

def test_sources_datagrandest():
    s = dl.dge_source("nancy_2023")
    assert s["url"] == dl.DGE_FTP + "metropole-nancy/Nancy_2023_5cm_L93.cog" and s["gsd"] == 0.05
    assert s["bands"] == ["red", "green", "blue"] and "sans perte" in s["compression"]
    s = dl.dge_source("bdortho_irc_d67_2021")
    assert s["url"] == dl.DGE_FTP + "ign/bd-ortho/67/ortho_irc_d67_2021.cog.tif" and s["gsd"] == 0.2
    assert s["bands"] == ["nir", "red", "green"]                 # ordre IRC de la BD ORTHO (IGN)
    assert s["record"] == "FR-200052264-IGNF_ORTHOHR_IRC_LAMB93_D67_2021"
    with pytest.raises(ValueError):
        dl.dge_source("bdortho_pir_d67_2021")
    # dalle 67-2021-0988-6877-LA93-0M20-IRC : coin haut gauche (988 km, 6877 km)
    assert dl.dge_bdortho_bounds(988, 6877) == (988000, 6876000, 989000, 6877000)
    e = dl.dge_entry("bdortho_irc_d67_2021", "irc", "D/irc.tif")
    assert e["collection"] == "BD ORTHO IRC 2021" and e["source"] == "IGN, diffusion DataGrandEst"
    e = dl.dge_entry("metz_2022", "metz", "D/metz.tif", split="train")
    assert e["source"] == "Eurométropole de Metz" and e["split"] == "train" and "JPEG" in e["notes"]


def test_extraits_datagrandest_et_bandes_irc(monkeypatch, tmp_path):
    """Mosaïque BD ORTHO IRC simulée à 2 m (dalle de 1 km = 500 pixels), quart sud-est blanc (hors zone)."""
    rng = np.random.default_rng(SEED)
    mosaic = tmp_path / "ftp" / "ign/bd-ortho/67/ortho_irc_d67_2021.cog.tif"
    mosaic.parent.mkdir(parents=True)
    data = rng.integers(0, 252, (3, 1000, 1000), dtype=np.uint8)
    data[:, 500:, 500:] = 255
    with rasterio.open(mosaic, "w", driver="GTiff", width=1000, height=1000, count=3, dtype="uint8",
                       crs="EPSG:2154", transform=from_origin(988000, 6877000, 2.0, 2.0)) as d:
        d.write(data)
    monkeypatch.setattr(dl, "DGE_FTP", str(tmp_path / "ftp") + "/")
    root = tmp_path / "images"
    root.mkdir()
    out = dl.dge_extract("bdortho_irc_d67_2021", root / "a.tif", tile_km=(989, 6877))
    with rasterio.open(out) as d:
        assert d.bounds == (989000, 6876000, 990000, 6877000) and np.array_equal(d.read(), data[:, :500, 500:])
    with pytest.raises(ValueError):                                # plus de 1 % de blanc
        dl.dge_extract("bdortho_irc_d67_2021", root / "b.tif", tile_km=(989, 6876))
    with pytest.raises(ValueError):
        dl.dge_extract("bdortho_irc_d67_2021", root / "c.tif")
    # ligne de commande : une dalle valide, une refusée, une fenêtre centrée
    code = dl.main(["--root", str(root), "--catalogue", "datagrandest", "bdortho_irc_d67_2021",
                    "--tile", "988", "6876", "--tile", "989", "6876", "--extract", "centre", "988500", "6876500", "100"])
    assert code == 1
    cat = load_catalog(root)
    assert set(cat) == {"bdortho_irc_d67_2021_988_6876", "centre"}
    tile = cat["bdortho_irc_d67_2021_988_6876"]
    assert tile.path == root / "Data_Grand_Est/2021/bdortho_irc_d67_2021_988_6876.tif" and tile.gsd == 0.2
    assert tile.extra["bands"] == ["nir", "red", "green"]
    expected = data[:, 500:, :500].transpose(1, 2, 0)
    assert np.array_equal(np.rint(read_image(tile.name, root=root) * 255).astype(np.uint8), expected)
    for kw in ({"gray": True}, {"linear": True}):                  # luminance d'IRC : sans objet
        with pytest.raises(ValueError):
            read_image(tile.name, root=root, **kw)
    assert np.array_equal(np.rint(read_image("centre", root=root) * 255).astype(np.uint8),
                          data[:, 200:300, 200:300].transpose(1, 2, 0))


# --- Lyon, Hauts-de-Seine, swisstopo, Pays-Bas, ICGC, OpenAerialMap ------------------

def test_noms_de_dalles_autres_fournisseurs():
    # Lyon 2023 (CRAIG) : coin haut gauche en hm ; 2018 : coin bas gauche en km (CC46)
    url, b = dl.lyon_tile("lyon_2023_irc", 843850.0, 6521250.0)
    assert url.endswith("IRC/8438-65214_IRC.tif") and b == (843800, 6521200, 844000, 6521400)
    url, b = dl.lyon_tile("lyon_2018_rvb", 1842500.0, 5175500.0)
    assert url.endswith("1km_8cm_CC46/1842_5175_08_CC46.tif") and b == (1842000, 5175000, 1843000, 5176000)
    assert dl.hds_tile_name(1645500, 8182500) == "1645_8183"              # ORT_2018_1645_8183 : Xmin_Ymax
    assert dl.swissimage_tile(2485500, 1109500, 2026) == "swissimage-dop10_2026_2485-1109"
    assert dl.icgc_local_url("irc", "vilaverd", 2023).endswith("orto-local-irc-10cm-vilaverd-2023.tif")
    with pytest.raises(ValueError):
        dl.icgc_local_url("pir", "vilaverd", 2023)
    with pytest.raises(ValueError):
        dl.oam_lookup("pas-un-identifiant")


def test_index_pays_bas(monkeypatch, tmp_path):
    feats = [{"type": "Feature", "properties": {"file": f"https://x/{n}", "size": 1, "sha256": "0"},
              "geometry": {"type": "Polygon", "coordinates": [[[x + 1000, y], [x + 1000, y + 1000], [x, y + 1000],
                                                                [x, y], [x + 1000, y]]]}}
             for n, x, y in [("a.tif", 137000, 455000), ("a.tif.aux.xml", 137000, 455000), ("b.tif", 138000, 455000)]]
    calls = []
    monkeypatch.setattr(dl, "_get", lambda url, timeout=120, tries=4: calls.append(url) or json.dumps(
        {"type": "FeatureCollection", "features": feats}).encode())
    tiles = dl.nl_index("nl_2025_cir", cache=tmp_path)
    assert [t["url"] for t in tiles] == ["https://x/a.tif", "https://x/b.tif"]          # .aux.xml écartés
    assert dl.nl_index("nl_2025_cir", cache=tmp_path) == tiles and len(calls) == 1     # index gardé
    assert dl.nl_find(tiles, 137650, 455650)["url"] == "https://x/a.tif"
    assert dl.nl_find(tiles, 138000, 455999)["url"] == "https://x/b.tif" and dl.nl_find(tiles, 0, 0) is None
    e = dl.nl_entry("nl_2025_cir", "n", "N/n.tif", 0.05)
    assert e["bands"] == ["nir", "red", "green"] and e["licence"] == "CC-BY 4.0" and e["gsd"] == 0.05


def test_extrait_quatre_bandes_et_masque(tmp_path):
    """R, V, B, PIR gardés avec nir=True ; système de coordonnées ajouté ; masque du fichier contrôlé."""
    from rasterio.enums import ColorInterp
    rng = np.random.default_rng(SEED)
    src = tmp_path / "rvbi.tif"
    data = rng.integers(0, 252, (4, 600, 600), dtype=np.uint8)
    with rasterio.open(src, "w", driver="GTiff", width=600, height=600, count=4, dtype="uint8", crs="EPSG:2056",
                       transform=from_origin(2485000, 1110000, 0.1, 0.1)) as d:
        d.write(data)
    out = dl.extract(src, (2485030.0, 1109970.0), 512, tmp_path / "e.tif", max_white=0.01, nir=True)
    with rasterio.open(out) as d:
        assert d.count == 4 and d.colorinterp[3] == ColorInterp.nir
        assert np.array_equal(d.read(), data[:, 44:556, 44:556])
    nocrs = tmp_path / "sans.tif"
    with rasterio.open(nocrs, "w", driver="GTiff", width=600, height=600, count=3, dtype="uint8",
                       transform=from_origin(1645000, 8183000, 0.08, 0.08)) as d:
        d.write(data[:3])
    out = dl.extract(nocrs, (1645024.0, 8182976.0), 256, tmp_path / "c.tif", crs="EPSG:3949")
    with rasterio.open(out) as d:
        assert d.crs.to_epsg() == 3949
    masked = tmp_path / "masque.tif"                         # moitié droite hors du masque, valeurs non blanches
    with rasterio.open(masked, "w", driver="GTiff", width=600, height=600, count=3, dtype="uint8", crs="EPSG:25831",
                       transform=from_origin(0, 600, 1, 1)) as d:
        d.write(data[:3])
        m = np.full((600, 600), 255, np.uint8)
        m[:, 300:] = 0
        d.write_mask(m)
    dl.extract(masked, (150.0, 300.0), 256, tmp_path / "ok.tif", max_white=0.01)
    with pytest.raises(ValueError, match="sans données"):
        dl.extract(masked, (300.0, 300.0), 256, tmp_path / "ko.tif", max_white=0.01)


def test_hauts_de_seine_zip(monkeypatch, tmp_path):
    """Dalle JPEG + .jgw dans un zip (réduite à 500 px de 2 m), extrait géoréférencé en CC49."""
    import io
    import zipfile
    from rasterio.shutil import copy as rio_copy
    rng = np.random.default_rng(SEED)
    tif, jpg = tmp_path / "src.tif", tmp_path / "src.jpg"
    with rasterio.open(tif, "w", driver="GTiff", width=500, height=500, count=3, dtype="uint8",
                       transform=from_origin(0, 500, 1, 1)) as d:
        d.write(rng.integers(0, 252, (3, 500, 500), dtype=np.uint8))
    rio_copy(tif, jpg, driver="JPEG", QUALITY=100, WORLDFILE="NO")     # JPEG sans géoréférencement
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("ORT_2018_1645_8183.jpg", jpg.read_bytes())
        z.writestr("ORT_2018_1645_8183.jgw", "2.0\n0\n0\n-2.0\n1645001.0\n8182999.0\n")   # centre du 1er pixel
    monkeypatch.setitem(dl.HDS_SOURCES, 2018, dict(dl.HDS_SOURCES[2018], pixels=500))
    monkeypatch.setattr(dl, "hds_lookup", lambda tile, year=2018: "https://zip" if tile == "1645_8183" else None)
    monkeypatch.setattr(dl, "_get", lambda url, timeout=120, tries=4: buf.getvalue())
    dest = tmp_path / "out"
    out = dl.hds_extract("1645_8183", [("e", (1645500.0, 8182500.0), 128)], dest, log=lambda s: None)
    with rasterio.open(out[0]) as d:
        assert d.crs.to_epsg() == 3949 and (d.width, d.height) == (128, 128)
        assert abs(d.bounds.left - (1645500 - 128)) < 1e-6
    assert not list(dest.glob(".hds_*"))                                         # dalle effacée
    with pytest.raises(ValueError):
        dl.hds_extract("1_2", [("x", (1500.0, 1500.0), 64)], dest)


def test_flux_atom_bruxelles(monkeypatch):
    base = "https://urbisdownload.datastore.brussels/UrbIS/Grid/Ortho/Ortho2024NS"
    xml = "".join(f'<link href="{base}/{f}/Ortho_31370_{f}_148170_20240920_5_{k}.zip"/>'
                  for f in ("ECW", "TIFF") for k in ("RGB", "NIR"))
    xml += f'<link href="{base}/TIFF/Ortho_31370_TIFF_04000_20240920_40_RGB.zip"/>'      # mosaïque à 40 cm : écartée
    monkeypatch.setattr(dl, "_get", lambda url, timeout=120, tries=4: xml.encode())
    tiles = dl.bxl_tiles("2024_ns")
    assert [(t["x_km"], t["y_km"], t["kind"], t["date"]) for t in tiles] == [(148, 170, "rgb", "20240920"),
                                                                            (148, 170, "nir", "20240920")]
    assert all("/TIFF/" in t["url"] for t in tiles)
    with pytest.raises(ValueError):                                     # déborde de la dalle
        dl.bxl_extract("2024_ns", "nir", "x.tif", (148010.0, 170500.0), 4096, tiles=tiles)
    with pytest.raises(ValueError):                                     # pas de dalle
        dl.bxl_extract("2024_ns", "nir", "x.tif", (150500.0, 170500.0), 512, tiles=tiles)
    e = dl.bxl_entry("2024_ns", "nir", "n", "B/n.tif", "2024-09-20")
    assert e["bands"] == ["nir", "red", "green"] and e["licence"] == "CC0 1.0" and "nord-sud" in e["collection"]
    assert "sans perte" in e["notes"] and e["attribution"] == "Paradigm – Orthophoto Bruxelles (CC0)"


def test_membres_zip_et_tiff_bruxelles(monkeypatch, tmp_path):
    """Membres d'un zip lus dans son répertoire central ; TIFF du zip pris par son nom réel (2023 ≠ nom du zip)."""
    import zipfile
    zpath = tmp_path / "Ortho_31370_TIFF_148176_20230906_5_RGB.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("UrbOrthoY23_148176_RBC_05cm_RGB_8bit_LB72_U.tif",
                   np.random.default_rng(SEED).integers(0, 256, 200_000, dtype=np.uint8).tobytes())
        z.writestr("UrbOrthoY23_148176_RBC_05cm_RGB_8bit_LB72_U.tfw", "0.05\n0\n0\n-0.05\n148000.025\n176999.975\n")
        z.comment = b"commentaire"
    assert dl.zip_members(zpath.as_uri(), tail=4096) == ["UrbOrthoY23_148176_RBC_05cm_RGB_8bit_LB72_U.tif",
                                                         "UrbOrthoY23_148176_RBC_05cm_RGB_8bit_LB72_U.tfw"]
    tiles = [{"url": "https://x/TIFF/" + zpath.name, "x_km": 148, "y_km": 176, "kind": "rgb", "date": "20230906",
              "format": "tiff"}]

    class _D:
        crs, res = rasterio.crs.CRS.from_epsg(31370), (0.05, 0.05)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    opened = []
    monkeypatch.setattr(dl, "_open", lambda p: opened.append(p) or _D())
    monkeypatch.setattr(dl, "extract", lambda p, c, s, d, max_white=None: d)
    names = dl.zip_members(zpath.as_uri())
    monkeypatch.setattr(dl, "zip_members", lambda url: names)
    out, date = dl.bxl_extract("2023", "rgb", "e.tif", (148500.0, 176500.0), 512, tiles=tiles)
    assert opened == [f"/vsizip//vsicurl/{tiles[0]['url']}/UrbOrthoY23_148176_RBC_05cm_RGB_8bit_LB72_U.tif"]
    assert out == "e.tif" and date == "2023-09-06"
    names = ["a.tfw"]
    with pytest.raises(ValueError, match="un seul TIFF"):
        dl.bxl_extract("2023", "rgb", "e.tif", (148500.0, 176500.0), 512, tiles=tiles)


def test_flux_atom_bruxelles_ecw(monkeypatch):
    """Flux diffusé en ECW seulement (2020, extension .ZIP) : dalles ECW gardées ; licence CC-BY 4.0."""
    base = "https://urbisdownload.datastore.brussels/UrbIS/Grid/Ortho/Ortho2020"
    xml = "".join(f'<link href="{base}/ECW/Ortho_31370_ECW_148176_20200913_5_{k}.ZIP"/>' for k in ("RGB", "NIR"))
    monkeypatch.setattr(dl, "_get", lambda url, timeout=120, tries=4: xml.encode())
    tiles = dl.bxl_tiles("2020")
    assert [(t["x_km"], t["y_km"], t["kind"], t["format"]) for t in tiles] == [(148, 176, "rgb", "ecw"),
                                                                              (148, 176, "nir", "ecw")]
    assert dl.bxl_find(tiles, "nir", (148500.0, 176500.0))["url"].endswith("_NIR.ZIP")
    assert dl.bxl_find(tiles, "rgb", (149500.0, 176500.0)) is None
    e = dl.bxl_entry("2020", "rgb", "b", "B/b.tif", "2020-09-13", fmt="ecw")
    assert e["licence"] == "CC-BY 4.0" and "2020" in e["attribution"] and "CC-BY 4.0" in e["attribution"]
    assert "ECW" in e["notes"] and "avec perte" in e["notes"] and "focale 100 mm" in e["sensor"]


class _FakeEcwReader:
    """Lecteur ecw2tiff simulé : image 3 bandes de 400 × 300 pixels à 5 cm en EPSG:31370 (en-tête ECW v2)."""
    data = None

    def __init__(self, path):
        assert path.endswith(".ecw")
        self.info = {"width": 400, "height": 300, "bands": 3, "cell_size": (0.05, -0.05), "epsg": None,
                     "projection": "EPSG:31370", "datum": "EPSG:31370", "origin": (148000.0, 177000.0), "version": 2}

    def tile(self, x, y, w, h):
        a = self.data[:, y:y + h, x:x + w]
        return a.transpose(1, 2, 0).tobytes(), w, h, 3


def test_extrait_ecw(monkeypatch, tmp_path):
    """Zip téléchargé, membre .ecw décodé (ecw2tiff simulé), extrait géoréférencé en EPSG:31370, dossier effacé."""
    import io
    import sys
    import types
    import zipfile
    rng = np.random.default_rng(SEED)
    _FakeEcwReader.data = rng.integers(0, 252, (3, 300, 400), dtype=np.uint8)
    monkeypatch.setitem(sys.modules, "ecw2tiff", types.SimpleNamespace(EcwReader=_FakeEcwReader))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("UrbOrthoY20_148176_RBC_05cm_RGB.ecw", b"ecw")
        z.writestr("UrbOrthoY20_148176_RBC_05cm_RGB.ers", b"ers")

    def fetch(url, dest, verify, chunk=1 << 22):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(buf.getvalue())
        verify(dest)
        return dest
    monkeypatch.setattr(dl, "_fetch", fetch)
    geo = {"epsg": 31370, "gsd": 0.05, "origin": (148000, 177000), "pixels": (400, 300)}
    dest = tmp_path / "B" / "e.tif"
    out = dl.ecw_extract("https://zip", (148010.0, 176992.5), 128, dest, geo, max_white=0.01)
    with rasterio.open(out) as d:
        assert d.crs.to_epsg() == 31370 and (d.width, d.height) == (128, 128)
        assert abs(d.bounds.left - (148010 - 3.2)) < 1e-6 and abs(d.bounds.top - (176992.5 + 3.2)) < 1e-6
        assert np.array_equal(d.read(), _FakeEcwReader.data[:, 86:214, 136:264])
    assert not list(dest.parent.glob(".ecw_*"))                                    # dalle effacée
    with pytest.raises(ValueError, match="hors de l'image"):
        dl.ecw_extract("https://zip", (148001.0, 176992.5), 128, tmp_path / "x.tif", geo)
    with pytest.raises(ValueError, match="attendu"):                                # origine décalée
        dl.ecw_extract("https://zip", (148010.0, 176992.5), 128, tmp_path / "x.tif", dict(geo, origin=(148001, 177000)))
    monkeypatch.setitem(sys.modules, "ecw2tiff", None)                              # ecw2tiff absent
    with pytest.raises(ImportError, match=r"\[ecw\]"):
        dl.ecw_extract("https://zip", (148010.0, 176992.5), 128, tmp_path / "x.tif", geo)


def test_camera_des_entrees():
    """Champ sensor : rempli d'après les métadonnées publiées, absent quand la caméra n'est pas publiée."""
    assert "UltraCam Eagle Mark 3" in dl.bxl_entry("2024_ns", "rgb", "b", "B/b.tif", "2024-09-20")["sensor"]
    assert "sensor" not in dl.bxl_entry("2023", "rgb", "b", "B/b.tif", "2023-06-01")
    assert dl.swissimage_sensor(2016).startswith("Leica ADS80")
    assert dl.swissimage_sensor(2017).startswith("Leica ADS100") and dl.swissimage_sensor(2025).startswith("Leica ADS100")
    assert dl.swissimage_sensor(2026).startswith("Leica DMC-4S")
    assert dl.swissimage_entry(2024, "s", "S/s.tif", ["red", "green", "blue"])["sensor"].startswith("Leica ADS100")
    assert "Osprey 4.1" in dl.lyon_entry("lyon_2023_irc", "l", "L/l.tif")["sensor"]
    assert "sensor" not in dl.lyon_entry("lyon_2018_rvb", "l", "L/l.tif")
    assert "probable" in dl.dge_entry("bdortho_irc_d67_2021", "i", "D/i.tif")["sensor"]
    assert "sensor" not in dl.dge_entry("metz_2022", "m", "D/m.tif")
    assert "sensor" not in dl.pcrs_entry({"name": "PCRS_573200_6279000", "url": "u"}, "P/p.tif")
    assert dl.bxl_entry("2024_ns", "rgb", "b", "B/b.tif", "2024-09-20", sensor="x")["sensor"] == "x"   # surchargeable


def _shp(polygons):
    """Fichier .shp minimal de polygones (type 5) : liste de polygones, chacun liste d'anneaux de points."""
    import struct
    recs = b""
    for k, poly in enumerate(polygons, 1):
        pts = [p for ring in poly for p in ring]
        parts, n = [], 0
        for ring in poly:
            parts.append(n)
            n += len(ring)
        body = struct.pack("<i4d2i", 5, 0, 0, 0, 0, len(poly), len(pts)) + struct.pack(f"<{len(parts)}i", *parts) \
            + struct.pack(f"<{2 * len(pts)}d", *[c for p in pts for c in p])
        recs += struct.pack(">2i", k, len(body) // 2) + body
    head = struct.pack(">7i", 9994, 0, 0, 0, 0, 0, (100 + len(recs)) // 2) + struct.pack("<2i8d", 1000, 5, *[0] * 8)
    return head + recs


def test_polygones_shapefile():
    """Lecture .shp (anneau extérieur, trou), point dans un polygone, carré entièrement contenu."""
    outer = [(0, 0), (0, 100), (100, 100), (100, 0), (0, 0)]
    hole = [(40, 40), (60, 40), (60, 60), (40, 60), (40, 40)]
    polys = dl.shp_polygons(_shp([[outer, hole], [[(200, 0), (200, 50), (250, 50), (250, 0), (200, 0)]]]))
    assert len(polys) == 2 and len(polys[0]) == 2 and polys[1][0][2] == (250.0, 50.0)
    assert dl.in_polygon(polys[0], 10, 10) and not dl.in_polygon(polys[0], 50, 50) and not dl.in_polygon(polys[0], 150, 10)
    assert dl.square_in_polygons(polys, (20, 20), 10)
    assert not dl.square_in_polygons(polys, (35, 50), 10)                 # empiète sur le trou
    assert not dl.square_in_polygons(polys, (150, 25), 60)                # à cheval sur deux polygones
    assert dl.square_in_polygons(polys, (225, 25), 20)
    with pytest.raises(ValueError):
        dl.shp_polygons(b"\0" * 100)


def test_nancy_2025_emprises(monkeypatch):
    """Nancy 2025 : extrait refusé hors des emprises de la mise à jour ; date et note de l'entrée."""
    zone = [[[(930000, 6840000), (930000, 6841000), (931000, 6841000), (931000, 6840000), (930000, 6840000)]]]
    monkeypatch.setattr(dl, "dge_zones", lambda source: zone)
    monkeypatch.setattr(dl, "extract", lambda src, c, s, d, max_white=None: d)
    assert dl.dge_extract("nancy_2025", "n.tif", center=(930500.0, 6840500.0), size=4096) == "n.tif"
    with pytest.raises(ValueError, match="emprises"):
        dl.dge_extract("nancy_2025", "n.tif", center=(930950.0, 6840500.0), size=4096)
    e = dl.dge_entry("nancy_2025", "n", "D/n.tif")
    assert e["date"] == "2025-04-28" and "emprises" in e["notes"] and e["licence"] == "Licence Ouverte v2.0 (Etalab)"
    assert dl.dge_entry("nancy_2023", "n", "D/n.tif")["date"] == "2023"


def test_pcrs_haguenau():
    """Dalle PCRS servie par la CA de Haguenau : producteur, licence, date de vol et nom propres."""
    url = ("https://websig.agglo-haguenau.fr/mapserver/public/FLUX_WMS_ORTHO_CAH.map?SERVICE=WMS&REQUEST=GetMap"
           "&LAYERS=CAH-ORTHO_PCRS_AOUT_2025")
    e = dl.pcrs_entry({"name": "PCRS_1051400_6868000", "url": url, "date": "2025-12-09", "origin": "index"}, "H/h.tif")
    assert e["name"] == "haguenau_2025_1051400_6868000" and e["date"] == "2025-08-08"
    assert e["licence"] == "Licence Ouverte v2.0 (Etalab)" and "Haguenau" in e["attribution"] and "BD ORTHO" in e["notes"]
    ign = dl.pcrs_entry({"name": "PCRS_564400_6264000", "url": "https://data.geopf.fr/wms-r?x", "date": "2020-01-01"},
                        "P/p.tif")
    assert ign["name"] == "pcrs_564400_6264000" and ign["source"] == "IGN" and "bands" not in ign
    assert dl.pcrs_producer("https://websig.agglo-haguenau.fr.example.com/x") is None


def test_strasbourg_plusieurs_extraits(monkeypatch, tmp_path):
    """Un seul téléchargement pour plusieurs extraits ; en-tête « LOCAL » accepté ; extrait noir refusé."""
    import io
    import sys
    import types
    import zipfile

    class Reader(_FakeEcwReader):
        def __init__(self, path):
            super().__init__(path)
            self.info = dict(self.info, projection="LOCAL", datum="RGF93", cell_size=(0.025, -0.025),
                             origin=(2049100.0, 7276800.0))
    rng = np.random.default_rng(SEED)
    Reader.data = rng.integers(10, 240, (3, 300, 400), dtype=np.uint8)
    Reader.data[:, :, 350:] = 0                                                     # hors du périmètre
    monkeypatch.setitem(sys.modules, "ecw2tiff", types.SimpleNamespace(EcwReader=Reader))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("ORTHOIMAGE_PSMV2017_CC48.ecw", b"ecw")
    calls = []

    def fetch(url, dest, verify, chunk=1 << 22):
        calls.append(url)
        dest.write_bytes(buf.getvalue())
        verify(dest)
        return dest
    monkeypatch.setattr(dl, "_fetch", fetch)
    monkeypatch.setitem(dl.STRAS_PSMV, "geo", dict(dl.STRAS_PSMV["geo"], pixels=(400, 300)))
    paths = dl.strasbourg_extract([("a", (2049102.0, 7276797.0), 64), ("b", (2049104.0, 7276796.0), 64)],
                                  tmp_path / "S", log=lambda s: None)
    assert len(calls) == 1 and [p.name for p in paths] == ["a.tif", "b.tif"]
    with rasterio.open(paths[1]) as d:
        assert d.crs.to_epsg() == 3948 and abs(d.res[0] - 0.025) < 1e-9
        assert np.array_equal(d.read(), Reader.data[:, 128:192, 128:192])
    msgs = []
    assert dl.strasbourg_extract([("c", (2049108.0, 7276796.0), 64)], tmp_path / "S", log=msgs.append) == [None]
    assert "noirs" in msgs[0] and not (tmp_path / "S" / "c.tif").exists()
    e = dl.strasbourg_entry("a", "S/a.tif")
    assert e["gsd"] == 0.025 and e["date"] == "2017-10-18" and "LOCAL" not in e["licence"]
