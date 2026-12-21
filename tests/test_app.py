"""Arayüz (app.py) sistem testleri - Streamlit AppTest ile tarayıcısız çalışır."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _calistir():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    return at


def _palet_kart_sayisi(at):
    """'Baskın renkler' bölümündeki kart ızgarasında kaç renk kartı olduğunu sayar."""
    for md in at.markdown:
        if md.value.startswith("<div class='grid'>"):
            return md.value.count('class="card"')
    raise AssertionError("Palet kartları bulunamadı")


def test_varsayilan_galeri_ile_acilis():
    at = _calistir()
    assert at.sidebar.slider[0].value == 5
    assert _palet_kart_sayisi(at) == 5
    assert len(at.tabs) >= 3


@pytest.mark.parametrize("k", range(2, 11))
def test_tc12_kaydirici_k_uzunlugunda_palet(k):
    at = _calistir()
    at.sidebar.slider[0].set_value(k).run()
    assert not at.exception, at.exception
    assert _palet_kart_sayisi(at) == k


def test_rgb_uzayi_secimi_calisir():
    at = _calistir()
    at.sidebar.selectbox[1].set_value("rgb").run()
    assert not at.exception, at.exception
    assert _palet_kart_sayisi(at) == 5
