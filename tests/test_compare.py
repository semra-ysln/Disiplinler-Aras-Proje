import numpy as np
import pytest

from core.compare import mean_delta_e

PALETTE = [{"hex": "#ff0000", "rgb": (255, 0, 0), "percent": 50.0},
           {"hex": "#0000ff", "rgb": (0, 0, 255), "percent": 50.0}]


def _image(colors):
    return np.array([[c for c in colors]], dtype=np.uint8)      # (1, N, 3)


@pytest.mark.parametrize("space", ["lab", "rgb"])
def test_palet_pikselleri_birebir_temsil_ederse_fark_sifir(space):
    result = mean_delta_e(_image([(255, 0, 0), (0, 0, 255), (255, 0, 0)]), PALETTE, space)
    assert result["de76"] == pytest.approx(0, abs=1e-3)
    assert result["de00"] == pytest.approx(0, abs=1e-3)


@pytest.mark.parametrize("space", ["lab", "rgb"])
def test_fark_sonlu_ve_negatif_degil(space):
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, (20, 20, 3), dtype=np.uint8)
    result = mean_delta_e(img, PALETTE, space)
    for value in result.values():
        assert np.isfinite(value) and value > 0


def test_daha_cok_renk_hatayi_azaltir():
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, (30, 30, 3), dtype=np.uint8)
    many = [{"hex": "#000000", "rgb": tuple(int(v) for v in c), "percent": 1.0}
            for c in rng.integers(0, 256, (12, 3))]
    assert mean_delta_e(img, many, "lab")["de76"] < mean_delta_e(img, PALETTE, "lab")["de76"]


def test_bos_palet_hata_verir():
    with pytest.raises(ValueError):
        mean_delta_e(_image([(1, 2, 3)]), [], "lab")
