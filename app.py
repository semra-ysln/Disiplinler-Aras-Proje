"""Renk Paleti Çıkarıcı - Streamlit arayüzü (Sunum Katmanı).

Çalıştırma:  streamlit run app.py
Görseller diske yazılmaz, yalnızca bellekte işlenir (NFR-05).
"""
import io
from pathlib import Path

import streamlit as st

from core.colors import (complementary_color, contrast_ratio, pairwise_contrast, rgb_to_hex,
                         wcag_level)
from core.compare import mean_delta_e
from core.export import to_css, to_json, to_png
from core.extractor import extract_palette, load_image

MAX_UPLOAD_MB = 10                                   # FR-01
GALLERY_DIR = Path(__file__).parent / "assets" / "gallery"
GALLERY_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
DEFAULT_GRADIENT = ("#7c3aed", "#2563eb", "#06b6d4")
BADGE_CLASS = {"AAA": "AAA", "AA": "AA", "Başarısız": "Basarisiz"}

st.set_page_config(page_title="Renk Paleti Çıkarıcı", page_icon="🎨", layout="wide")

CSS = """
<style>
.block-container { padding-top: 2rem; max-width: 1200px; }
.hero { border-radius: 22px; padding: 2.4rem 2.2rem; margin-bottom: 1.6rem; color: #fff;
        box-shadow: 0 18px 50px rgba(0,0,0,.35); }
.hero h1 { font-size: 2.5rem; font-weight: 800; margin: 0 0 .3rem 0; letter-spacing: -.02em;
           text-shadow: 0 2px 12px rgba(0,0,0,.35); }
.hero p { font-size: 1.05rem; margin: 0; opacity: .95; text-shadow: 0 1px 8px rgba(0,0,0,.4); }
.chips { margin-top: 1rem; }
.chip { display: inline-block; padding: .28rem .8rem; margin: 0 .4rem .4rem 0; border-radius: 999px;
        background: rgba(255,255,255,.18); backdrop-filter: blur(6px); font-size: .82rem;
        border: 1px solid rgba(255,255,255,.25); }
.bar { display: flex; height: 64px; border-radius: 16px; overflow: hidden; margin: .4rem 0 1.4rem 0;
       box-shadow: 0 8px 28px rgba(0,0,0,.4); }
.bar div { transition: flex .3s; }
.grid { display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); }
.card { background: #171a24; border: 1px solid #262a38; border-radius: 16px; overflow: hidden;
        transition: transform .15s, box-shadow .15s; }
.card:hover { transform: translateY(-4px); box-shadow: 0 14px 30px rgba(0,0,0,.45); }
.card .sw { height: 120px; display: flex; align-items: flex-end; padding: .6rem .8rem;
            font-weight: 800; font-size: 1.35rem; }
.card .meta { padding: .75rem .9rem .9rem; font-size: .85rem; color: #aab0c4; line-height: 1.5; }
.card .meta b { color: #e8eaf2; font-size: 1.05rem; }
.pct { height: 5px; border-radius: 3px; background: #262a38; margin-top: .5rem; overflow: hidden; }
.pct i { display: block; height: 100%; }
.trow { display: grid; grid-template-columns: 1.1fr 1fr 1.6fr 1.6fr; gap: 12px; align-items: center;
        background: #171a24; border: 1px solid #262a38; border-radius: 14px; padding: .7rem .9rem;
        margin-bottom: 10px; }
.dot { width: 100%; height: 46px; border-radius: 10px; display: flex; align-items: center;
       justify-content: center; font-weight: 700; font-size: .85rem; }
.ct { border-radius: 10px; padding: .45rem .7rem; font-size: .85rem; display: flex;
      justify-content: space-between; align-items: center; }
.ct strong { font-size: 1.15rem; }
.badge { padding: .12rem .55rem; border-radius: 999px; font-size: .72rem; font-weight: 800; }
.AAA { background: #16a34a; color: #fff; } .AA { background: #ca8a04; color: #fff; }
.Basarisiz { background: #dc2626; color: #fff; }
.th { color: #8a90a6; font-size: .78rem; text-transform: uppercase; letter-spacing: .06em;
      margin: 0 .9rem .4rem; display: grid; grid-template-columns: 1.1fr 1fr 1.6fr 1.6fr; gap: 12px; }
.mx { display: grid; gap: 6px; margin-top: .4rem; }
.mx .h { border-radius: 8px; height: 38px; display: flex; align-items: center; justify-content: center;
         font-size: .72rem; font-weight: 700; }
.mx .c { border-radius: 8px; height: 38px; display: flex; align-items: center; justify-content: center;
         gap: 6px; font-size: .8rem; border: 1px solid #262a38; }
.mx .x { background: #11131b; color: #4b5068; }
.empty { text-align: center; padding: 3.5rem 1rem; border: 2px dashed #2f3447; border-radius: 20px;
         color: #aab0c4; }
.empty .big { font-size: 3rem; }
section[data-testid="stSidebar"] { border-right: 1px solid #262a38; }
.stDownloadButton button { width: 100%; border-radius: 12px; font-weight: 600; }
</style>
"""


@st.cache_data(show_spinner="Renkler çıkarılıyor...")
def compute_palette(image_bytes: bytes, k: int, color_space: str):
    """Aynı girdi ve K için sonucu önbellekten verir (hız + tekrarlanabilirlik)."""
    return extract_palette(load_image(io.BytesIO(image_bytes)), k=k, color_space=color_space)


@st.cache_data(show_spinner="RGB ve CIELAB paletleri karşılaştırılıyor...")
def compute_comparison(image_bytes: bytes, k: int):
    """Aynı görselde iki uzayın paletini ve ortak ölçütlerini (dE76, dE00) döndürür (FR-06)."""
    image = load_image(io.BytesIO(image_bytes))
    result = {}
    for space in ("rgb", "lab"):
        palette = extract_palette(image, k=k, color_space=space)
        result[space] = {"palette": palette, **mean_delta_e(image, palette, space)}
    return result


def gallery_files():
    return sorted(p for p in GALLERY_DIR.glob("*") if p.suffix.lower() in GALLERY_EXTS)


GALLERY_TITLES = {
    "yildizli_gece_van_gogh": "Yıldızlı Gece · Van Gogh",
    "buyuk_dalga_hokusai": "Büyük Dalga · Hokusai",
    "mona_lisa_da_vinci": "Mona Lisa · Da Vinci",
    "inci_kupeli_kiz_vermeer": "İnci Küpeli Kız · Vermeer",
    "sis_denizi_friedrich": "Sis Denizi · Friedrich",
    "gun_dogumu_monet": "Gün Doğumu İzlenimi · Monet",
    "opucuk_klimt": "Öpücük · Klimt",
}


def pretty_name(path: Path) -> str:
    return GALLERY_TITLES.get(path.stem, path.stem.replace("_", " ").title())


def get_image_bytes():
    """Yükleme ya da galeriden seçimle görsel baytlarını döndürür (yoksa None)."""
    source = st.sidebar.radio("Görsel kaynağı", ["Hazır galeri", "Görsel yükle"])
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
    choice = st.sidebar.selectbox("Tablo seçin", files, format_func=pretty_name)
    return choice.read_bytes()


def text_on(rgb):
    """Zemine göre daha okunaklı olan yazı rengi (siyah / beyaz)."""
    return "#000" if contrast_ratio(rgb, (0, 0, 0)) >= contrast_ratio(rgb, (255, 255, 255)) else "#fff"


def hero(palette=None):
    colors = [c["hex"] for c in palette[:3]] if palette else list(DEFAULT_GRADIENT)
    while len(colors) < 3:
        colors.append(colors[-1])
    st.markdown(
        f"""<div class="hero" style="background:linear-gradient(rgba(10,12,20,.45),rgba(10,12,20,.45)),
        linear-gradient(120deg,{colors[0]},{colors[1]},{colors[2]})">
        <h1>🎨 Renk Paleti Çıkarıcı</h1>
        <p>Görselinizin baskın renklerini, insan gözüne uygun CIELAB uzayında K-Means ile bulun.</p>
        <div class="chips"><span class="chip">K-Means</span><span class="chip">CIELAB</span>
        <span class="chip">WCAG 2.1</span><span class="chip">PNG · CSS · JSON</span></div></div>""",
        unsafe_allow_html=True)


def bar_html(palette):
    bar = "".join(f"<div style='flex:{c['percent']};background:{c['hex']}' "
                  f"title='{c['hex'].upper()} %{c['percent']:.1f}'></div>" for c in palette)
    return f"<div class='bar'>{bar}</div>"


def show_palette(palette):
    st.markdown(bar_html(palette), unsafe_allow_html=True)
    cards = "".join(
        f"""<div class="card"><div class="sw" style="background:{c['hex']};color:{text_on(c['rgb'])}">
        {c['hex'].upper()}</div><div class="meta"><b>%{c['percent']:.1f}</b><br>
        RGB {c['rgb'][0]}, {c['rgb'][1]}, {c['rgb'][2]}
        <div class="pct"><i style="width:{min(100, c['percent']):.1f}%;background:{c['hex']}"></i></div>
        </div></div>""" for c in palette)
    st.markdown(f"<div class='grid'>{cards}</div>", unsafe_allow_html=True)


def contrast_cell(rgb, fg):
    ratio = contrast_ratio(rgb, fg)
    level = wcag_level(ratio)
    fg_hex = rgb_to_hex(fg)
    return (f"<div class='ct' style='background:{rgb_to_hex(rgb)};color:{fg_hex}'>"
            f"<strong>{ratio:.1f}:1</strong>"
            f"<span class='badge {BADGE_CLASS[level]}'>{level}</span></div>")


def show_designer_tools(palette):
    """FR-10: tamamlayıcı renk ve WCAG 2.1 kontrast denetimi."""
    st.caption("Her rengin tamamlayıcısı (HSV'de 180°) ve beyaz / siyah metinle WCAG 2.1 kontrastı. "
               "AA ≥ 4,5:1 · AAA ≥ 7:1")
    st.markdown("<div class='th'><span>Renk</span><span>Tamamlayıcı</span>"
                "<span>Beyaz metin</span><span>Siyah metin</span></div>", unsafe_allow_html=True)
    rows = []
    for c in palette:
        comp = complementary_color(c["rgb"])
        rows.append(
            f"""<div class="trow">
            <div class="dot" style="background:{c['hex']};color:{text_on(c['rgb'])}">{c['hex'].upper()}</div>
            <div class="dot" style="background:{rgb_to_hex(comp)};color:{text_on(comp)}">{rgb_to_hex(comp).upper()}</div>
            {contrast_cell(c['rgb'], (255, 255, 255))}{contrast_cell(c['rgb'], (0, 0, 0))}</div>""")
    st.markdown("".join(rows), unsafe_allow_html=True)
    show_pairwise_contrast(palette)


def show_pairwise_contrast(palette):
    """Palet renklerinin kendi aralarındaki ikili kontrast matrisi (Bölüm 3.3).

    Hücrede satır renginin zemin, sütun renginin metin olarak kullanıldığı örnek gösterilir.
    """
    st.markdown("##### Palet içi kontrast (renk ↔ renk)")
    st.caption("Hangi palet renkleri birbirinin üstünde metin olarak kullanılabilir? "
               "Satır = zemin, sütun = metin rengi. Rozet rengi: yeşil AAA (≥7), sarı AA (≥4,5), "
               "kırmızı başarısız.")
    rgbs = [c["rgb"] for c in palette]
    matrix = pairwise_contrast(rgbs)
    n = len(palette)
    cells = ["<div></div>"]
    for c in palette:
        cells.append(f"<div class='h' style='background:{c['hex']};color:{text_on(c['rgb'])}'>"
                     f"{c['hex'].upper()}</div>")
    for i, row in enumerate(palette):
        cells.append(f"<div class='h' style='background:{row['hex']};color:{text_on(row['rgb'])}'>"
                     f"{row['hex'].upper()}</div>")
        for j, col in enumerate(palette):
            if i == j:
                cells.append("<div class='c x'>—</div>")
                continue
            ratio = matrix[i][j]
            level = wcag_level(ratio)
            cells.append(f"<div class='c' style='background:{row['hex']};color:{col['hex']}' "
                         f"title='{level}'><b>Aa</b>"
                         f"<span class='badge {BADGE_CLASS[level]}'>{ratio:.1f}</span></div>")
    st.markdown(f"<div class='mx' style='grid-template-columns:repeat({n + 1}, minmax(0, 1fr))'>"
                f"{''.join(cells)}</div>", unsafe_allow_html=True)
    usable = sum(1 for i in range(n) for j in range(i + 1, n) if matrix[i][j] >= 4.5)
    st.caption(f"{n * (n - 1) // 2} renk çiftinden {usable} tanesi normal metin için en az AA düzeyinde.")


def show_comparison(image_bytes, k):
    """FR-06: RGB ve CIELAB paletlerini ortalama dE76 / dE00 ile yan yana karşılaştırır."""
    data = compute_comparison(image_bytes, k)
    st.caption("Her pikselin kendi küme merkezine olan ortalama algısal renk farkı. "
               "**Düşük değer = palet görseli daha iyi temsil eder.**")
    left, right = st.columns(2, gap="large")
    for col, space, title in ((left, "rgb", "RGB uzayı"), (right, "lab", "CIELAB uzayı")):
        col.markdown(f"**{title}**")
        col.markdown(bar_html(data[space]["palette"]), unsafe_allow_html=True)

    for key, label, note in (
            ("de00", "Ortalama ΔE00 (CIEDE2000)",
             "Kümeleme ölçütünden bağımsız, asıl karşılaştırma ölçütü."),
            ("de76", "Ortalama ΔE76 (CIE76)",
             "CIELAB kümelemesinin kendi ölçütüdür; o uzayı doğal olarak kayırır.")):
        st.markdown(f"##### {label}")
        c1, c2, c3 = st.columns([1, 1, 1.4])
        c1.metric("RGB", f"{data['rgb'][key]:.2f}")
        c2.metric("CIELAB", f"{data['lab'][key]:.2f}")
        better = "CIELAB" if data["lab"][key] < data["rgb"][key] else "RGB"
        gap = abs(data["lab"][key] - data["rgb"][key])
        c3.markdown(f"<div style='padding-top:1.3rem'>Daha düşük: <b>{better}</b> "
                    f"(fark {gap:.2f})<br><span style='color:#8a90a6;font-size:.85rem'>{note}</span></div>",
                    unsafe_allow_html=True)


def show_downloads(palette):
    c1, c2, c3 = st.columns(3)
    c1.download_button("🖼️ PNG palet kartı", to_png(palette), "palet.png", "image/png")
    c2.download_button("🎨 CSS değişkenleri", to_css(palette), "palet.css", "text/css")
    c3.download_button("📦 JSON", to_json(palette), "palet.json", "application/json")
    t1, t2 = st.tabs(["CSS önizleme", "JSON önizleme"])
    t1.code(to_css(palette), language="css")
    t2.code(to_json(palette), language="json")


def main():
    st.markdown(CSS, unsafe_allow_html=True)

    image_bytes = get_image_bytes()
    k = st.sidebar.slider("Renk sayısı (K)", 2, 10, 5)                     # FR-05
    space = st.sidebar.selectbox("Renk uzayı", ["lab", "rgb"],
                                 format_func=lambda s: "CIELAB (önerilen)" if s == "lab" else "RGB")
    if image_bytes is None:
        hero()
        st.markdown("<div class='empty'><div class='big'>🖼️</div><h3>Başlamak için bir görsel seçin</h3>"
                    "Soldan hazır galeriden bir tablo seçin ya da kendi görselinizi yükleyin.</div>",
                    unsafe_allow_html=True)
        return

    try:
        palette = compute_palette(image_bytes, k, space)
    except ValueError as exc:                                              # NFR-03
        hero()
        st.error(f"Görsel işlenemedi: {exc}")
        return

    hero(palette)
    left, right = st.columns([1, 1.7], gap="large")
    left.image(image_bytes, caption="Seçilen görsel", width="stretch")
    with right:
        st.subheader("Baskın renkler")
        show_palette(palette)
    if len(palette) < k:
        st.warning(f"Görselde yalnızca {len(palette)} farklı renk var; K buna düşürüldü.")

    tab_tools, tab_compare, tab_export = st.tabs(
        ["🛠️ Tasarımcı araçları", "⚖️ RGB ↔ CIELAB", "⬇️ Dışa aktar"])
    with tab_tools:
        show_designer_tools(palette)
    with tab_compare:
        show_comparison(image_bytes, k)
    with tab_export:
        show_downloads(palette)


main()
