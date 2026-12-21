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
sdk: docker
app_port: 8501
pinned: false
---

# Renk Paleti Çıkarıcı

K-Means ve CIELAB ile görsellerin baskın renklerini çıkaran web uygulaması.
Pamukkale Üniversitesi, Elektrik-Elektronik Mühendisliği, Disiplinler Arası Proje.
Yüklenen görseller diske kaydedilmez, yalnızca bellekte işlenir.
"""

# Docker kullanılır: Streamlit seçeneği formda olmasa da çalışır.
# XSRF/CORS kapatması, Hugging Face'in iframe'i içinde dosya yüklemenin çalışması içindir.
DOCKERFILE = """FROM python:3.12-slim
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /home/user/app
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=user . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--server.enableXsrfProtection=false", "--server.enableCORS=false"]
"""


def kopyala(kaynak: Path, hedef: Path) -> None:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(kaynak, hedef)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zip", type=Path, help="paketi bu yola .zip olarak da yaz")
    ap.add_argument("--out", type=Path, default=KOK / "hf_space", help="çıktı klasörü")
    args = ap.parse_args()
    cikis = args.out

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
    (cikis / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")

    dosyalar = sorted(p for p in cikis.rglob("*") if p.is_file())
    toplam = sum(p.stat().st_size for p in dosyalar) / 1_048_576
    print(f"Hazır: {cikis}  ({len(dosyalar)} dosya, {toplam:.1f} MB)")
    for p in dosyalar:
        print("  ", p.relative_to(cikis).as_posix())
    if args.zip:
        args.zip.parent.mkdir(parents=True, exist_ok=True)
        yol = shutil.make_archive(str(args.zip.with_suffix("")), "zip", root_dir=cikis)
        print(f"ZIP yazıldı: {yol}")
    print("\nSıradaki adım: bu klasörün İÇİNDEKİ dosya ve klasörleri Hugging Face'e yükleyin.")


if __name__ == "__main__":
    main()
