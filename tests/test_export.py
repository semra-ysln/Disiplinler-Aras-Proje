import io
import json
import re

import pytest
from PIL import Image

from core.export import to_css, to_json, to_png

PALETTE = [
    {"hex": "#ff0000", "rgb": (255, 0, 0), "percent": 60.0},
    {"hex": "#00ff00", "rgb": (0, 255, 0), "percent": 40.0},
]


def test_tc11_json_gecerli_ve_ayristirilabilir():
    data = json.loads(to_json(PALETTE))
    assert data["count"] == 2
    assert data["colors"][0] == {"hex": "#ff0000", "rgb": [255, 0, 0], "percent": 60.0}


def test_tc11_css_soz_dizimi():
    css = to_css(PALETTE)
    assert css.startswith(":root {") and css.rstrip().endswith("}")
    assert re.findall(r"--color-\d+: #[0-9a-f]{6};", css) == [
        "--color-1: #ff0000;", "--color-2: #00ff00;"]


def test_png_gecerli_goruntu_ve_boyut():
    img = Image.open(io.BytesIO(to_png(PALETTE, width=800, height=400)))
    assert img.format == "PNG" and img.size == (800, 400)
    assert img.getpixel((5, 5)) == (255, 0, 0)       # ilk şerit kırmızı
    assert img.getpixel((795, 5)) == (0, 255, 0)     # son şerit yeşil


def test_bos_palet_hata_verir():
    with pytest.raises(ValueError):
        to_png([])
