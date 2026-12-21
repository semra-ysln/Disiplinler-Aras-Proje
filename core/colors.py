"""Renk yardımcıları: dönüşümler, algısal renk farkı, tamamlayıcı renk, WCAG kontrastı.

Bu modül yalnızca saf fonksiyonlar içerir (arayüzden bağımsızdır), böylece
kolayca test edilebilir. Tüm RGB değerleri 0-255 aralığındadır.
"""
import colorsys
import math
import re

import cv2
import numpy as np

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


# ---------------------------------------------------------------- HEX <-> RGB
def rgb_to_hex(rgb):
    """(R, G, B) -> '#rrggbb' (küçük harf). Değerler 0-255'e kırpılır."""
    r, g, b = (int(round(min(255, max(0, c)))) for c in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_to_rgb(hex_code):
    """'#rrggbb' -> (R, G, B). Geçersiz biçimde ValueError verir."""
    if not isinstance(hex_code, str) or not _HEX_RE.match(hex_code):
        raise ValueError(f"Geçersiz HEX kodu: {hex_code!r}")
    return tuple(int(hex_code[i:i + 2], 16) for i in (1, 3, 5))


# ---------------------------------------------------------------- RGB <-> Lab
def rgb_to_lab(rgb):
    """RGB (0-255) -> gerçek CIELAB (L* 0-100). Tek renk ya da (N, 3) dizisi alır."""
    arr = np.asarray(rgb, dtype=np.float32).reshape(-1, 1, 3) / 255.0
    lab = cv2.cvtColor(arr, cv2.COLOR_RGB2LAB).reshape(-1, 3)
    return lab[0] if np.ndim(rgb) == 1 else lab


def lab_to_rgb(lab):
    """CIELAB -> RGB (0-255, tam sayı). sRGB gamı dışı değerler kırpılır."""
    arr = np.asarray(lab, dtype=np.float32).reshape(-1, 1, 3)
    rgb = cv2.cvtColor(arr, cv2.COLOR_LAB2RGB).reshape(-1, 3)
    rgb = np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8)
    return rgb[0] if np.ndim(lab) == 1 else rgb


# ---------------------------------------------------------------- Renk farkı
def delta_e76(lab1, lab2):
    """CIE76: CIELAB uzayında Öklid uzaklığı (2.1 bağıntısı)."""
    d = np.asarray(lab1, dtype=np.float64) - np.asarray(lab2, dtype=np.float64)
    return np.sqrt(np.sum(d * d, axis=-1))


def delta_e00(lab1, lab2):
    """CIEDE2000 (Sharma, Wu, Dalal 2005 uygulama notlarına göre).

    Tek renk çifti ya da (N, 3) dizileri alır; N sonuç döndürür.
    """
    l1, a1, b1 = np.moveaxis(np.asarray(lab1, dtype=np.float64), -1, 0)
    l2, a2, b2 = np.moveaxis(np.asarray(lab2, dtype=np.float64), -1, 0)

    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    c_bar7 = ((c1 + c2) / 2.0) ** 7
    g = 0.5 * (1.0 - np.sqrt(c_bar7 / (c_bar7 + 25.0 ** 7)))
    a1p, a2p = (1.0 + g) * a1, (1.0 + g) * a2
    c1p, c2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0

    dlp, dcp = l2 - l1, c2p - c1p
    dh = h2p - h1p
    dh = np.where(dh > 180.0, dh - 360.0, np.where(dh < -180.0, dh + 360.0, dh))
    dh = np.where(c1p * c2p == 0.0, 0.0, dh)
    dhp = 2.0 * np.sqrt(c1p * c2p) * np.sin(np.radians(dh) / 2.0)

    lbp, cbp = (l1 + l2) / 2.0, (c1p + c2p) / 2.0
    hsum, hdiff = h1p + h2p, np.abs(h1p - h2p)
    hbp = np.where(
        c1p * c2p == 0.0, hsum,
        np.where(hdiff <= 180.0, hsum / 2.0,
                 np.where(hsum < 360.0, (hsum + 360.0) / 2.0, (hsum - 360.0) / 2.0)))
    t = (1.0 - 0.17 * np.cos(np.radians(hbp - 30.0)) + 0.24 * np.cos(np.radians(2.0 * hbp))
         + 0.32 * np.cos(np.radians(3.0 * hbp + 6.0)) - 0.20 * np.cos(np.radians(4.0 * hbp - 63.0)))
    d_theta = 30.0 * np.exp(-(((hbp - 275.0) / 25.0) ** 2))
    rc = 2.0 * np.sqrt(cbp ** 7 / (cbp ** 7 + 25.0 ** 7))
    sl = 1.0 + 0.015 * (lbp - 50.0) ** 2 / np.sqrt(20.0 + (lbp - 50.0) ** 2)
    sc = 1.0 + 0.045 * cbp
    sh = 1.0 + 0.015 * cbp * t
    rt = -np.sin(np.radians(2.0 * d_theta)) * rc

    return np.sqrt((dlp / sl) ** 2 + (dcp / sc) ** 2 + (dhp / sh) ** 2
                   + rt * (dcp / sc) * (dhp / sh))


# ------------------------------------------------------------- Tamamlayıcı renk
def complementary_color(rgb):
    """HSV'de Hue'yu 180° kaydırır; S ve V korunur (Bölüm 3.3)."""
    r, g, b = (c / 255.0 for c in rgb)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    r2, g2, b2 = colorsys.hsv_to_rgb((h + 0.5) % 1.0, s, v)
    return tuple(int(round(c * 255)) for c in (r2, g2, b2))


# ---------------------------------------------------------------- WCAG 2.1
def relative_luminance(rgb):
    """WCAG 2.1 göreceli parlaklık (3.1 bağıntısı)."""
    def lin(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(rgb1, rgb2):
    """İki renk arası kontrast oranı, 1.0 ile 21.0 arası (3.2 bağıntısı)."""
    l1, l2 = relative_luminance(rgb1), relative_luminance(rgb2)
    light, dark = max(l1, l2), min(l1, l2)
    return (light + 0.05) / (dark + 0.05)


def pairwise_contrast(colors):
    """Palet renklerinin kendi aralarındaki kontrast oranları (Bölüm 3.3).

    colors: (R, G, B) listesi. N×N simetrik matris (liste listesi) döndürür; köşegen 1.0'dır.
    """
    return [[contrast_ratio(a, b) for b in colors] for a in colors]


def wcag_level(ratio):
    """Normal metin için uygunluk: 'AAA' (>=7), 'AA' (>=4.5) ya da 'Başarısız'."""
    if ratio >= 7.0:
        return "AAA"
    if ratio >= 4.5:
        return "AA"
    return "Başarısız"
