"""K-Means ile baskin renk cikarimi."""
import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError
from sklearn.cluster import KMeans

from core.colors import lab_to_rgb, rgb_to_hex, rgb_to_lab

MAX_SIDE = 300


def _resize_max_side(arr: np.ndarray, max_side: int = MAX_SIDE) -> np.ndarray:
    h, w = arr.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1.0:
        new_w = max(1, round(w * scale))
        new_h = max(1, round(h * scale))
        return cv2.resize(arr, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return arr


def load_image(file_like) -> np.ndarray:
    """Dosyayi (H, W, 3) uint8 RGB dizisine cevirir; bozuksa ValueError verir."""
    try:
        img = Image.open(file_like)
        img.load()
    except (UnidentifiedImageError, OSError, AttributeError, TypeError) as exc:
        raise ValueError("Dosya gecerli bir gorsel degil.") from exc

    arr = np.asarray(img.convert("RGB"), dtype=np.uint8)
    return _resize_max_side(arr, MAX_SIDE)


def extract_palette(
    image: np.ndarray,
    k: int = 5,
    color_space: str = "lab",
    resize: bool = True,
) -> list[dict]:
    """Baskin renkleri kaplama yuzdesine gore azalan sirada dondurur."""
    if not isinstance(image, np.ndarray) or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Gorsel (H, W, 3) boyutunda bir dizi olmalidir.")

    space = color_space.lower()
    if space not in ("lab", "rgb"):
        raise ValueError(f"Desteklenmeyen renk uzayi: {color_space!r}")

    work_img = _resize_max_side(image, MAX_SIDE) if resize else image
    pixels = work_img.reshape(-1, 3)
    unique_count = len(np.unique(pixels, axis=0))
    effective_k = max(1, min(int(k), unique_count))

    data = rgb_to_lab(pixels) if space == "lab" else pixels.astype(np.float32)
    km = KMeans(
        n_clusters=effective_k,
        init="k-means++",
        n_init=10,
        random_state=42,
    ).fit(data)

    counts = np.bincount(km.labels_, minlength=effective_k)
    centers = (
        lab_to_rgb(km.cluster_centers_)
        if space == "lab"
        else np.clip(np.rint(km.cluster_centers_), 0, 255).astype(np.uint8)
    )

    order = np.argsort(-counts)
    total_pixels = float(counts.sum())
    return [
        {
            "hex": rgb_to_hex(centers[i]),
            "rgb": tuple(int(v) for v in centers[i]),
            "percent": float(counts[i] * 100.0 / total_pixels),
        }
        for i in order
    ]
