"""RGB ve CIELAB paletlerinin ortak ölçütle karşılaştırılması (FR-06, Bölüm 3.2).

Her pikselin, paletin üretildiği uzaydaki en yakın merkeze atanması K-Means'in
atama adımıyla aynıdır. Sonra piksel ile merkez CIELAB'a çevrilir ve ortalama
algısal renk farkı (dE76, dE00) hesaplanır. Düşük değer = palet görseli daha iyi temsil eder.

Yalnızca palet sözleşmesine ({"rgb": (R, G, B), ...}) dayanır; çekirdeğin iç
yapısından bağımsızdır. `image`, (H, W, 3) uint8 RGB dizisidir.
"""
import numpy as np

from core.colors import delta_e00, delta_e76, rgb_to_lab


def mean_delta_e(image, palette, color_space):
    """Paletin görseli temsil hatası: {"de76": float, "de00": float}.

    color_space: paletin kümelendiği uzay ("lab" ya da "rgb"); piksel ataması o uzayda yapılır.
    """
    pixels = image.reshape(-1, 3)
    centers = np.array([c["rgb"] for c in palette], dtype=np.float32)
    if len(centers) == 0:
        raise ValueError("Boş palet karşılaştırılamaz.")

    pixels_lab = rgb_to_lab(pixels)
    centers_lab = rgb_to_lab(centers)
    if color_space == "lab":
        pixels_space, centers_space = pixels_lab, centers_lab
    else:
        pixels_space, centers_space = pixels.astype(np.float32), centers

    dist = ((pixels_space[:, None, :] - centers_space[None, :, :]) ** 2).sum(axis=2)
    nearest = centers_lab[dist.argmin(axis=1)]
    return {"de76": float(delta_e76(pixels_lab, nearest).mean()),
            "de00": float(delta_e00(pixels_lab, nearest).mean())}
