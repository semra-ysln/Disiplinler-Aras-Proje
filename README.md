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

`tests/test_app.py` arayüzü Streamlit AppTest ile tarayıcısız çalıştırır (TC-12: K=2…10 kaydırıcısı).

## Bulut yayını (Streamlit Community Cloud)

Uygulama ücretsiz Streamlit Community Cloud üzerinde, doğrudan bu GitHub deposundan yayınlanır.

1. <https://share.streamlit.io> → **Continue with GitHub** → Streamlit'e depolara erişim izni verin.
2. Sağ üstte **Create app** → *Deploy a public app from GitHub*.
3. Repository: `semra-ysln/Disiplinler-Aras-Proje`, Branch: `main`, Main file path: `app.py`,
   App URL: ör. `renk-paleti-grup2`.
4. **Advanced settings** → Python **3.12** → *Save* → **Deploy**. İlk kurulum birkaç dakika sürer.
5. Sonraki her `git push` (aynı dala) uygulamayı kendiliğinden günceller.

> Not: Hugging Face Spaces'te Docker ve Gradio Space'leri artık ücretli plan istiyor; bu yüzden
> `tools/hf_hazirla.py` ile hazırlanan paket yalnızca yedek seçenek olarak duruyor.

## Gereksinim ve test eşleşmesi (Semra'nın katmanı)

| Gereksinim | Yer | Test |
|---|---|---|
| FR-01 Yükleme (JPG/PNG/WEBP, ≤10 MB) | `app.py` `get_image_bytes` | — |
| FR-02 Hazır galeri | `app.py`, `assets/gallery/` | `test_varsayilan_galeri_ile_acilis` |
| FR-04 HEX/RGB/yüzde gösterimi | `app.py` `show_palette` | — |
| FR-05 K kaydırıcısı (2–10) | `app.py` `main` | TC-12 |
| FR-06 RGB ↔ CIELAB ΔE76/ΔE00 | `core/compare.py`, sekme | `test_compare.py`, TC-13 |
| FR-07/08/09 PNG, CSS, JSON | `core/export.py` | TC-11, `test_png_*` |
| FR-10 Tamamlayıcı renk + WCAG (beyaz/siyah ve palet içi ikili) | `core/colors.py`, sekme | TC-09, TC-10, `test_palet_ici_*` |
| NFR-03 Bozuk dosyada uyarı | `app.py` (`ValueError` yakalanır) | TC-07 (çekirdek) |
| NFR-05 Diske yazmama | Yalnızca bellekte (`BytesIO`) | — |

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
