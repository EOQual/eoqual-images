"""Caméras, bandes à mi-hauteur et courbes numérisées (``eoqual.images.sensors``)."""
from __future__ import annotations

import numpy as np
import pytest

from eoqual.images import sensors


@pytest.mark.parametrize("camera", ["vexcel_ucem3", "leica_dmc3"])
def test_courbes_et_bandes(camera):
    """Courbes livrées avec le paquet : grille 350–1000 nm, valeurs ≥ 0, largeur à mi-hauteur = CAMERAS."""
    wl, bands = sensors.spectral_response(camera)
    assert wl[0] == 350 and wl[-1] == 1000 and np.all(np.diff(wl) == 1)
    assert set(bands) == set(sensors.CAMERAS[camera]["bands"])
    for name, r in bands.items():
        assert r.shape == wl.shape and r.min() >= 0 and r.max() > 0
        above = wl[r >= r.max() / 2]
        assert (above.min(), above.max()) == sensors.CAMERAS[camera]["bands"][name]


def test_cameras_sans_courbe():
    with pytest.raises(ValueError, match="aucune courbe"):
        sensors.spectral_response("leica_ads100")
    with pytest.raises(KeyError):
        sensors.spectral_response("inconnue")
    for c in sensors.CAMERAS.values():
        assert all(lo < hi for lo, hi in c["bands"].values()) and c["source"]


def test_cameras_d_un_champ_sensor():
    assert sensors.sensor_cameras(sensors.SENSORS["bxl_2024"]) == ["vexcel_ucem3"]
    assert sensors.sensor_cameras(sensors.SENSORS["lyon_2023"]) == ["vexcel_osprey41", "vexcel_ucem3"]
    assert sensors.sensor_cameras(sensors.swissimage_sensor(2020)) == ["leica_ads100"]
    assert sensors.sensor_cameras(sensors.swissimage_sensor(2026)) == ["leica_dmc4"]
    assert sensors.sensor_cameras("DJI FC8482") == []
