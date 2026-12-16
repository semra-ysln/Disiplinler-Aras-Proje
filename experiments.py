"""Bolum 3.4 deneyleri: Hiz, Renk Uzayi (Lab vs RGB) ve Elbow (WCSS)."""
from pathlib import Path
import time

import cv2
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import ttest_rel, wilcoxon
from sklearn.cluster import KMeans

from core.colors import delta_e00, delta_e76, rgb_to_lab
from core.extractor import MAX_SIDE, _resize_max_side, extract_palette

OUTPUT_DIR = Path("outputs")
GALLERY_DIR = Path("assets/gallery")

RESOLUTIONS = [
    (640, 480),
    (1280, 720),
    (1920, 1080),
    (3840, 2160),
]


def _make_synthetic_image(width: int, height: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    nx = xx / max(1, width - 1)
    ny = yy / max(1, height - 1)

    r = 127.5 + 127.5 * np.sin(2.0 * np.pi * nx + seed * 0.3)
    g = 127.5 + 127.5 * np.cos(2.0 * np.pi * ny + seed * 0.7)
    b = 127.5 + 127.5 * np.sin(2.0 * np.pi * (0.5 * nx + 0.5 * ny) + seed)
    noise = rng.normal(0.0, 12.0, size=(height, width, 3))

    arr = np.stack([r, g, b], axis=-1) + noise
    return np.clip(arr, 0, 255).astype(np.uint8)


def _collect_images(min_count: int = 20) -> list[tuple[str, np.ndarray]]:
    images: list[tuple[str, np.ndarray]] = []
    exts = {".jpg", ".jpeg", ".png", ".webp"}

    if GALLERY_DIR.exists():
        for p in sorted(GALLERY_DIR.iterdir()):
            if p.is_file() and p.suffix.lower() in exts:
                raw = cv2.imread(str(p), cv2.IMREAD_COLOR)
                if raw is not None:
                    rgb = cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)
                    images.append((p.name, rgb))

    idx = 0
    while len(images) < min_count:
        idx += 1
        images.append((f"synthetic_{idx:02d}.png", _make_synthetic_image(640, 480, 1000 + idx)))

    return images


def run_speed_experiment(repeats: int = 5) -> None:
    print("\n=== 1. HIZ DENEYI (K=5, LAB, n_init=10) ===")
    rows = []

    for w, h in RESOLUTIONS:
        base_img = _make_synthetic_image(w, h, seed=w * 10 + h)
        resized_times = []
        full_times = []

        for _ in range(repeats):
            t0 = time.perf_counter()
            _ = extract_palette(base_img, k=5, color_space="lab", resize=True)
            resized_times.append(time.perf_counter() - t0)

            t1 = time.perf_counter()
            _ = extract_palette(base_img, k=5, color_space="lab", resize=False)
            full_times.append(time.perf_counter() - t1)

        t_stat, p_val = ttest_rel(full_times, resized_times)
        res_label = f"{w}x{h}"
        r_mean, r_std = float(np.mean(resized_times)), float(np.std(resized_times, ddof=1))
        f_mean, f_std = float(np.mean(full_times)), float(np.std(full_times, ddof=1))

        rows.append((res_label, r_mean, r_std, f_mean, f_std, float(t_stat), float(p_val)))
        print(
            f"{res_label:10s} | <=300px: {r_mean:.4f}s (+/-{r_std:.4f}) | "
            f"Tam boyut: {f_mean:.4f}s (+/-{f_std:.4f}) | t={t_stat:.3f}, p={p_val:.4g}"
        )

    csv_path = OUTPUT_DIR / "speed_experiment.csv"
    with csv_path.open("w", encoding="utf-8") as f:
        f.write("resolution,resized_mean_s,resized_std_s,full_mean_s,full_std_s,t_stat,p_value\n")
        for row in rows:
            f.write(f"{row[0]},{row[1]:.6f},{row[2]:.6f},{row[3]:.6f},{row[4]:.6f},{row[5]:.6f},{row[6]:.6g}\n")

    labels = [r[0] for r in rows]
    r_means = [r[1] for r in rows]
    r_stds = [r[2] for r in rows]
    f_means = [r[3] for r in rows]
    f_stds = [r[4] for r in rows]

    x = np.arange(len(labels))
    width = 0.36

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.bar(x - width / 2, r_means, width, yerr=r_stds, capsize=4, label=f"On Boyutlandirmali (<={MAX_SIDE}px)")
    ax.bar(x + width / 2, f_means, width, yerr=f_stds, capsize=4, label="Boyutlandirmasiz")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Ortalama Sure (sn)")
    ax.set_title("Cozunurluge Gore Islem Suresi Karsilastirmasi")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "speed_comparison.png", dpi=150)
    plt.close(fig)


def _pixel_to_center_lab_errors(work_img: np.ndarray, palette: list[dict], color_space: str):
    pixels = work_img.reshape(-1, 3).astype(np.float32)
    centers_rgb = np.array([item["rgb"] for item in palette], dtype=np.float32)

    if color_space == "lab":
        px_feat = rgb_to_lab(pixels)
        ct_feat = rgb_to_lab(centers_rgb)
    else:
        px_feat = pixels
        ct_feat = centers_rgb

    dists = np.linalg.norm(px_feat[:, None, :] - ct_feat[None, :, :], axis=2)
    labels = np.argmin(dists, axis=1)

    px_lab = rgb_to_lab(pixels)
    assigned_centers_lab = rgb_to_lab(centers_rgb[labels])

    e76 = delta_e76(px_lab, assigned_centers_lab)
    e00 = delta_e00(px_lab, assigned_centers_lab)
    return float(np.mean(e76)), float(np.mean(e00))


def run_color_space_experiment(min_images: int = 20) -> None:
    print(f"\n=== 2. RENK UZAYI DENEYI (N>={min_images}, K=5) ===")
    dataset = _collect_images(min_count=min_images)
    records = []

    for name, img in dataset:
        work = _resize_max_side(img, MAX_SIDE)
        pal_lab = extract_palette(work, k=5, color_space="lab", resize=False)
        pal_rgb = extract_palette(work, k=5, color_space="rgb", resize=False)

        lab_76, lab_00 = _pixel_to_center_lab_errors(work, pal_lab, "lab")
        rgb_76, rgb_00 = _pixel_to_center_lab_errors(work, pal_rgb, "rgb")
        records.append((name, lab_76, rgb_76, lab_00, rgb_00))

    lab_76_arr = np.array([r[1] for r in records])
    rgb_76_arr = np.array([r[2] for r in records])
    lab_00_arr = np.array([r[3] for r in records])
    rgb_00_arr = np.array([r[4] for r in records])

    w76_stat, w76_p = wilcoxon(lab_76_arr, rgb_76_arr)
    w00_stat, w00_p = wilcoxon(lab_00_arr, rgb_00_arr)

    print(f"Gorsel sayisi: {len(records)}")
    print(f"Ortalama dE76 -> Lab: {lab_76_arr.mean():.3f}, RGB: {rgb_76_arr.mean():.3f} | Wilcoxon W={w76_stat:.2f}, p={w76_p:.4g}")
    print(f"Ortalama dE00 -> Lab: {lab_00_arr.mean():.3f}, RGB: {rgb_00_arr.mean():.3f} | Wilcoxon W={w00_stat:.2f}, p={w00_p:.4g}")

    csv_path = OUTPUT_DIR / "color_space_experiment.csv"
    with csv_path.open("w", encoding="utf-8") as f:
        f.write("image,lab_de76,rgb_de76,lab_de00,rgb_de00\n")
        for r in records:
            f.write(f"{r[0]},{r[1]:.6f},{r[2]:.6f},{r[3]:.6f},{r[4]:.6f}\n")

    fig, ax = plt.subplots(figsize=(8.0, 4.6))
    means = [lab_76_arr.mean(), rgb_76_arr.mean(), lab_00_arr.mean(), rgb_00_arr.mean()]
    ax.bar(["Lab dE76", "RGB dE76", "Lab dE00", "RGB dE00"], means)
    ax.set_ylabel("Ortalama Algisal Renk Farki (dE)")
    ax.set_title("CIELAB ve RGB K-Means Paletlerinin Ortalama dE Karsilastirmasi")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "delta_e_comparison.png", dpi=150)
    plt.close(fig)


def run_elbow_experiment() -> None:
    print("\n=== 3. ELBOW (DIRSEK) ANALIZI (K=1..10, 3 TABLO) ===")
    gallery_files = [
        p for p in sorted(GALLERY_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    ][:3]

    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    for p in gallery_files:
        raw = cv2.imread(str(p), cv2.IMREAD_COLOR)
        rgb = cv2.cvtColor(raw, cv2.COLOR_BGR2RGB)
        work = _resize_max_side(rgb, MAX_SIDE)
        lab_pixels = rgb_to_lab(work.reshape(-1, 3))

        ks = list(range(1, 11))
        inertias = []
        for k in ks:
            km = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=42).fit(lab_pixels)
            inertias.append(float(km.inertia_))

        ax.plot(ks, inertias, marker="o", label=p.name)
        print(f"{p.name}: K=1 WCSS={inertias[0]:.1f} -> K=5 WCSS={inertias[4]:.1f} -> K=10 WCSS={inertias[-1]:.1f}")

    ax.set_xticks(range(1, 11))
    ax.set_xlabel("Kume Sayisi (K)")
    ax.set_ylabel("WCSS (Inertia)")
    ax.set_title("K=1..10 Icin Dirsek (Elbow) Analizi")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "elbow_curve.png", dpi=150)
    plt.close(fig)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    run_speed_experiment(repeats=5)
    run_color_space_experiment(min_images=20)
    run_elbow_experiment()
    print("\nTum deneyler tamamlandi. Ciktilar 'outputs/' klasorune kaydedildi.")


if __name__ == "__main__":
    main()
