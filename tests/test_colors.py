import numpy as np
import pytest

from core.colors import (complementary_color, contrast_ratio, delta_e00, delta_e76,
                         hex_to_rgb, lab_to_rgb, rgb_to_hex, rgb_to_lab, wcag_level)


def test_tc09_siyah_beyaz_kontrast():
    ratio = contrast_ratio((0, 0, 0), (255, 255, 255))
    assert ratio == pytest.approx(21.0)
    assert wcag_level(ratio) == "AAA"


def test_tc10_kirmizinin_tamamlayicisi_camgobegi():
    assert rgb_to_hex(complementary_color((255, 0, 0))) == "#00ffff"


def test_tc13_delta_e_ayni_renk_sifir_ve_sonlu():
    lab = rgb_to_lab((120, 30, 200))
    assert delta_e76(lab, lab) == 0
    assert delta_e00(lab, lab) == 0
    other = rgb_to_lab((10, 200, 60))
    for d in (delta_e76(lab, other), delta_e00(lab, other)):
        assert np.isfinite(d) and d > 0


def test_delta_e00_sharma_referans_degerleri():
    assert delta_e00([50, 2.6772, -79.7751], [50, 0, -82.7485]) == pytest.approx(2.0425, abs=1e-4)
    assert delta_e00([50, 2.5, 0], [73, 25, -18]) == pytest.approx(27.1492, abs=1e-4)


def test_rgb_lab_gidis_donus():
    rgb = np.array([[255, 0, 0], [12, 99, 200], [0, 0, 0], [255, 255, 255]], dtype=np.uint8)
    assert np.abs(lab_to_rgb(rgb_to_lab(rgb)).astype(int) - rgb.astype(int)).max() <= 1


def test_lab_acik_renk_L_100():
    assert rgb_to_lab((255, 255, 255))[0] == pytest.approx(100, abs=0.5)


def test_hex_donusumleri_ve_hata():
    assert hex_to_rgb("#ff0000") == (255, 0, 0)
    assert rgb_to_hex((255, 0, 0)) == "#ff0000"
    for bad in ("ff0000", "#ff00", "#gg0000", None):
        with pytest.raises(ValueError):
            hex_to_rgb(bad)


def test_wcag_seviyeleri():
    assert wcag_level(4.5) == "AA" and wcag_level(7.0) == "AAA" and wcag_level(3.0) == "Başarısız"
