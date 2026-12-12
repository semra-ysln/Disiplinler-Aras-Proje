"""K-Means ile baskın renk çıkarımı.

NOT: Bu dosya, Atakan'ın yazacağı gerçek `extractor.py` gelene kadar arayüzün
çalışabilmesi için yazılmış YER TUTUCUDUR. Sözleşme aynı kalmalıdır:
    extract_palette(image, k=5, color_space="lab") -> [{"hex", "rgb", "percent"}, ...]
(kaplama yüzdesine göre azalan sırada).
"""
import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError
from sklearn.cluster import KMeans

from core.colors import lab_to_rgb, rgb_to_hex, rgb_to_lab

MAX_SIDE = 300


def load_image(file_like):
    """Dosyayı (H, W, 3) uint8 RGB dizisine çevirir; bozuksa ValueError verir."""
    try:
        img = Image.open(file_like)
        img.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Dosya geçerli bir görsel değil.") from exc
    arr = np.asarray(img.convert("RGB"), dtype=np.uint8)
    h, w = arr.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        arr = cv2.resize(arr, (max(1, round(w * scale)), max(1, round(h * scale))),
                         interpolation=cv2.INTER_AREA)
    return arr


def extract_palette(image, k=5, color_space="lab"):
    pixels = image.reshape(-1, 3)
    k = max(1, min(k, len(np.unique(pixels, axis=0))))
    data = rgb_to_lab(pixels) if color_space == "lab" else pixels.astype(np.float32)
    km = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=42).fit(data)
    counts = np.bincount(km.labels_, minlength=k)
    centers = lab_to_rgb(km.cluster_centers_) if color_space == "lab" else \
        np.clip(np.rint(km.cluster_centers_), 0, 255).astype(np.uint8)
    order = np.argsort(-counts)
    return [{"hex": rgb_to_hex(centers[i]), "rgb": tuple(int(v) for v in centers[i]),
             "percent": float(counts[i] * 100.0 / counts.sum())} for i in order]
