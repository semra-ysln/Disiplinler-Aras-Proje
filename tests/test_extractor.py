import io
import time

import numpy as np
import pytest
from PIL import Image

from core.extractor import extract_palette, load_image


def _image_to_bytes(img: Image.Image, fmt: str = "PNG") -> io.BytesIO:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf


def test_tc01_single_red_color_with_k5():
    red_img = np.full((60, 80, 3), [255, 0, 0], dtype=np.uint8)
    palette = extract_palette(red_img, k=5, color_space="lab")
    assert len(palette) == 1
    assert palette[0]["hex"] == "#ff0000"
    assert abs(palette[0]["percent"] - 100.0) <= 0.5


def test_tc02_multicolor_image_descending_order():
    rng = np.random.default_rng(42)
    img = rng.integers(0, 256, size=(120, 160, 3), dtype=np.uint8)
    palette = extract_palette(img, k=5, color_space="lab")
    assert len(palette) == 5
    percents = [item["percent"] for item in palette]
    assert all(percents[i] >= percents[i + 1] for i in range(len(percents) - 1))


def test_tc03_percents_sum_to_100():
    rng = np.random.default_rng(7)
    img = rng.integers(0, 256, size=(100, 100, 3), dtype=np.uint8)
    palette = extract_palette(img, k=5, color_space="lab")
    total_percent = sum(item["percent"] for item in palette)
    assert abs(total_percent - 100.0) <= 0.5


def test_tc04_hex_format():
    rng = np.random.default_rng(123)
    img = rng.integers(0, 256, size=(80, 80, 3), dtype=np.uint8)
    palette = extract_palette(img, k=5, color_space="lab")
    for item in palette:
        assert isinstance(item["hex"], str)
        assert len(item["hex"]) == 7
        assert item["hex"].startswith("#")
        assert all(ch in "0123456789abcdef" for ch in item["hex"][1:])


def test_tc05_determinism_same_input_same_output():
    rng = np.random.default_rng(99)
    img = rng.integers(0, 256, size=(90, 90, 3), dtype=np.uint8)
    p1 = extract_palette(img, k=5, color_space="lab")
    p2 = extract_palette(img, k=5, color_space="lab")
    assert p1 == p2


def test_tc06_rgba_and_grayscale_support():
    rgba_pil = Image.new("RGBA", (120, 90), (20, 140, 220, 180))
    arr_rgba = load_image(_image_to_bytes(rgba_pil, "PNG"))
    assert arr_rgba.ndim == 3 and arr_rgba.shape[2] == 3 and arr_rgba.dtype == np.uint8

    gray_pil = Image.new("L", (120, 90), 128)
    arr_gray = load_image(_image_to_bytes(gray_pil, "PNG"))
    assert arr_gray.ndim == 3 and arr_gray.shape[2] == 3 and arr_gray.dtype == np.uint8


def test_tc07_corrupt_file_raises_value_error():
    corrupt_buf = io.BytesIO(b"bu bir gorsel dosyasi degildir - bozuk icerik")
    with pytest.raises(ValueError):
        load_image(corrupt_buf)


def test_tc08_full_hd_under_3_seconds():
    rng = np.random.default_rng(2026)
    fhd_img = rng.integers(0, 256, size=(1080, 1920, 3), dtype=np.uint8)
    start = time.perf_counter()
    palette = extract_palette(fhd_img, k=5, color_space="lab")
    elapsed = time.perf_counter() - start
    assert len(palette) == 5
    assert elapsed <= 3.0


@pytest.mark.parametrize("k", range(2, 11))
def test_tc12_palette_length_matches_k(k):
    rng = np.random.default_rng(300 + k)
    img = rng.integers(0, 256, size=(120, 120, 3), dtype=np.uint8)
    palette = extract_palette(img, k=k, color_space="lab")
    assert len(palette) == k
