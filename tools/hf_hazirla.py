"""Hugging Face Spaces için yayın klasörünü hazırlar.

Kullanım (proje klasöründe):
    python tools/hf_hazirla.py

`hf_space/` klasörü oluşur. İçindeki dosyaları Hugging Face sitesinden
(Files > Add file > Upload files) yükleyin. Kodun tek kaynağı bu depodur;
`hf_space/` klasörü her seferinde sıfırdan üretilir ve git'e eklenmez.

Rapor PDF'i, testler, deney çıktıları ve belgeler bilerek DAHİL EDİLMEZ
(gizlilik ve boyut).
"""
import argparse
import shutil
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
GALERI_UZANTILARI = {".jpg", ".jpeg", ".png", ".webp"}

# Uygulamanın gerçekten ihtiyaç duyduğu paketler (scipy/matplotlib/pytest gerekmez).
GEREKSINIMLER = """streamlit>=1.50
scikit-learn>=1.3
opencv-python-headless>=4.8
Pillow>=10.0
numpy>=1.24
"""

# Hugging Face bu başlığı (---'ler arası) okuyarak Space'i yapılandırır.
SPACE_README = """---
title: Renk Paleti Çıkarıcı
emoji: 🎨
colorFrom: purple
colorTo: blue
sdk: streamlit
python_version: "3.12"
app_file: app.py
pinned: false
---

# Renk Paleti Çıkarıcı

K-Means ve CIELAB ile görsellerin baskın renklerini çıkaran web uygulaması.
Pamukkale Üniversitesi, Elektrik-Elektronik Mühendisliği, Disiplinler Arası Proje.
Yüklenen görseller diske kaydedilmez, yalnızca bellekte işlenir.
"""


def kopyala(kaynak: Path, hedef: Path) -> None:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(kaynak, hedef)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=KOK / "hf_space", help="çıktı klasörü")
    cikis = ap.parse_args().out

    if cikis.exists():
        shutil.rmtree(cikis)
    cikis.mkdir(parents=True)

    kopyala(KOK / "app.py", cikis / "app.py")
    for dosya in sorted((KOK / "core").glob("*.py")):
        kopyala(dosya, cikis / "core" / dosya.name)
    for dosya in sorted((KOK / "assets" / "gallery").iterdir()):
        if dosya.suffix.lower() in GALERI_UZANTILARI:
            kopyala(dosya, cikis / "assets" / "gallery" / dosya.name)
    tema = KOK / ".streamlit" / "config.toml"
    if tema.exists():
        kopyala(tema, cikis / ".streamlit" / "config.toml")

    (cikis / "requirements.txt").write_text(GEREKSINIMLER, encoding="utf-8")
    (cikis / "README.md").write_text(SPACE_README, encoding="utf-8")

    dosyalar = sorted(p for p in cikis.rglob("*") if p.is_file())
    toplam = sum(p.stat().st_size for p in dosyalar) / 1_048_576
    print(f"Hazır: {cikis}  ({len(dosyalar)} dosya, {toplam:.1f} MB)")
    for p in dosyalar:
        print("  ", p.relative_to(cikis).as_posix())
    print("\nSıradaki adım: bu klasörün İÇİNDEKİ dosya ve klasörleri Hugging Face'e yükleyin.")


if __name__ == "__main__":
    main()
