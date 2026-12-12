"""Renk Paleti Çıkarıcı - Streamlit arayüzü (Sunum Katmanı).

Çalıştırma:  streamlit run app.py
Görseller diske yazılmaz, yalnızca bellekte işlenir (NFR-05).
"""
from pathlib import Path

import streamlit as st

from core.colors import (complementary_color, contrast_ratio, rgb_to_hex, wcag_level)
from core.export import to_css, to_json, to_png
from core.extractor import extract_palette, load_image

MAX_UPLOAD_MB = 10                                   # FR-01
GALLERY_DIR = Path(__file__).parent / "assets" / "gallery"
GALLERY_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

st.set_page_config(page_title="Renk Paleti Çıkarıcı", page_icon="🎨", layout="wide")


@st.cache_data(show_spinner="Renkler çıkarılıyor...")
def compute_palette(image_bytes: bytes, k: int, color_space: str):
    """Aynı girdi ve K için sonucu önbellekten verir (hız + tekrarlanabilirlik)."""
    import io
    return extract_palette(load_image(io.BytesIO(image_bytes)), k=k, color_space=color_space)


def gallery_files():
    return sorted(p for p in GALLERY_DIR.glob("*") if p.suffix.lower() in GALLERY_EXTS)


def get_image_bytes():
    """Yükleme ya da galeriden seçimle görsel baytlarını döndürür (yoksa None)."""
    source = st.sidebar.radio("Görsel kaynağı", ["Görsel yükle", "Hazır galeri"])
    if source == "Görsel yükle":
        up = st.sidebar.file_uploader("JPG, PNG veya WEBP (en fazla 10 MB)",
                                      type=["jpg", "jpeg", "png", "webp"])
        if up is None:
            return None
        if up.size > MAX_UPLOAD_MB * 1024 * 1024:
            st.error(f"Dosya {MAX_UPLOAD_MB} MB sınırını aşıyor.")
            return None
        return up.getvalue()
    files = gallery_files()
    if not files:
        st.sidebar.info("Galeri boş. `assets/gallery/` klasörüne görsel ekleyin.")
        return None
    choice = st.sidebar.selectbox("Tablo seçin", files, format_func=lambda p: p.stem)
    return choice.read_bytes()


def show_palette(palette):
    st.subheader("Baskın renkler")
    cols = st.columns(len(palette))
    for col, c in zip(cols, palette):
        col.markdown(
            f"<div style='background:{c['hex']};height:90px;border-radius:8px;"
            f"border:1px solid #8884'></div>", unsafe_allow_html=True)
        col.markdown(f"**{c['hex'].upper()}**  \nRGB {c['rgb']}  \n%{c['percent']:.1f}")


def show_designer_tools(palette):
    """FR-10: tamamlayıcı renk ve WCAG 2.1 kontrast denetimi."""
    st.subheader("Tasarımcı araçları")
    rows = []
    for c in palette:
        white = contrast_ratio(c["rgb"], (255, 255, 255))
        black = contrast_ratio(c["rgb"], (0, 0, 0))
        rows.append({
            "Renk": c["hex"].upper(),
            "Tamamlayıcı": rgb_to_hex(complementary_color(c["rgb"])).upper(),
            "Beyaz metin": f"{white:.2f}:1 ({wcag_level(white)})",
            "Siyah metin": f"{black:.2f}:1 ({wcag_level(black)})",
        })
    st.dataframe(rows, width="stretch", hide_index=True)


def show_downloads(palette):
    st.subheader("Dışa aktar")
    c1, c2, c3 = st.columns(3)
    c1.download_button("PNG palet kartı", to_png(palette), "palet.png", "image/png")
    c2.download_button("CSS değişkenleri", to_css(palette), "palet.css", "text/css")
    c3.download_button("JSON", to_json(palette), "palet.json", "application/json")
    with st.expander("CSS önizleme (kopyalamak için)"):
        st.code(to_css(palette), language="css")


def main():
    st.title("🎨 Renk Paleti Çıkarıcı")
    st.caption("K-Means ve CIELAB ile görselin baskın renklerini bulur.")

    image_bytes = get_image_bytes()
    k = st.sidebar.slider("Renk sayısı (K)", 2, 10, 5)                     # FR-05
    space = st.sidebar.selectbox("Renk uzayı", ["lab", "rgb"],
                                 format_func=lambda s: "CIELAB (önerilen)" if s == "lab" else "RGB")
    if image_bytes is None:
        st.info("Başlamak için soldan bir görsel yükleyin ya da galeriden seçin.")
        return

    try:
        palette = compute_palette(image_bytes, k, space)
    except ValueError as exc:                                              # NFR-03
        st.error(f"Görsel işlenemedi: {exc}")
        return

    left, right = st.columns([1, 2])
    left.image(image_bytes, caption="Seçilen görsel", width="stretch")
    with right:
        show_palette(palette)
    if len(palette) < k:
        st.warning(f"Görselde yalnızca {len(palette)} farklı renk var; K buna düşürüldü.")
    show_designer_tools(palette)
    show_downloads(palette)


main()
