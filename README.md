# Renk Paleti Çıkarıcı

Sanat ve dijital medya için K-Means tabanlı otomatik renk paleti oluşturma sistemi.
Pamukkale Üniversitesi, Elektrik-Elektronik Mühendisliği, Disiplinler Arası Proje (Grup 2).

Kullanıcı bir görsel yükler ya da hazır galeriden seçer; sistem CIELAB uzayında K-Means ile
baskın renkleri bulur, HEX/RGB kodlarını ve kaplama yüzdelerini gösterir, paleti PNG, CSS ve JSON
olarak dışa aktarır, tamamlayıcı renkleri ve WCAG 2.1 kontrast uygunluğunu raporlar.

## Kurulum ve çalıştırma

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Testler

```bash
python -m pytest -q
```

## Mimari (üç katman)

| Katman | Dosya | Sorumlu |
|---|---|---|
| Sunum | `app.py` | Ayşe Semra Yaslan |
| İş mantığı | `core/extractor.py`, `experiments.py` | Atakan Alp |
| Yardımcı / Çıktı | `core/colors.py`, `core/export.py` | Ayşe Semra Yaslan |

**Palet sözleşmesi:** `extract_palette(image, k=5, color_space="lab")` fonksiyonu, kaplama yüzdesine
göre azalan sırada bir liste döndürür; her eleman `{"hex": "#rrggbb", "rgb": (R, G, B), "percent": float}`.

> `core/extractor.py` şu an çalışan bir **yer tutucudur**; gerçek çekirdek (Atakan) geldiğinde
> aynı sözleşmeyle değiştirilecektir.

## Hazır galeri

`assets/gallery/` klasörüne telif hakkı serbest (kamu malı) tablo görselleri (JPG/PNG/WEBP) ekleyin;
arayüz bunları otomatik listeler.

## Gizlilik

Yüklenen görseller diske kaydedilmez, yalnızca bellekte işlenir.
