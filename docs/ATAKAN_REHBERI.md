# Atakan için Rehber: `core/extractor.py`, `experiments.py` ve testler

Merhaba Atakan! Arayüz (`app.py`), renk fonksiyonları (`core/colors.py`) ve dışa aktarma
(`core/export.py`) hazır. Senden istenenler aşağıda. Rapordaki bölüm numaraları parantez içindedir.

## 1. Önce projeyi çalıştır

```bash
git clone https://github.com/semra-ysln/Disiplinler-Aras-Proje.git
cd Disiplinler-Aras-Proje
git checkout claude/charming-euler-725bvo
pip install -r requirements.txt
python -m pytest -q          # tüm testler geçmeli
streamlit run app.py         # arayüzü aç
```

## 2. Asıl görevin: `core/extractor.py`

Şu an bu dosyada **geçici (yer tutucu) bir sürüm** var; arayüz çalışsın diye yazıldı.
**Üzerine kendi sürümünü yaz.** Tek şart: aşağıdaki sözleşmeye uy, böylece `app.py`'yi değiştirmek gerekmez.

### Sözleşme (değişmemeli)

```python
def load_image(file_like) -> numpy.ndarray:
    """Dosyayı (H, W, 3) uint8 RGB dizisine çevirir. Bozuk dosyada ValueError fırlatır."""

def extract_palette(image, k=5, color_space="lab") -> list[dict]:
    """Her eleman: {"hex": "#rrggbb", "rgb": (R, G, B), "percent": float}
    Liste kaplama yüzdesine göre AZALAN sırada olmalı."""
```

### Rapordaki kurallar (Bölüm 3.1 ve 3.2)

| Kural | Ayrıntı |
|---|---|
| Kanal | RGBA ve gri görseller Pillow ile 3 kanallı RGB'ye çevrilir (TC-06) |
| Küçültme | En uzun kenar 300 piksel, en-boy oranı korunur, `cv2.INTER_AREA` |
| K-Means | `KMeans(n_clusters=K, init="k-means++", n_init=10, random_state=42)` |
| Renk uzayı | RGB → [0,1] → gerçek CIELAB (L* 0–100). `core/colors.py` içindeki `rgb_to_lab` bunu yapar |
| K düşürme | Görselde K'dan az benzersiz renk varsa K, o sayıya düşer (TC-01) |
| Geri dönüşüm | Merkezler Lab→RGB yapılır, [0,255]'e kırpılır. `lab_to_rgb` hazır |
| Sıralama | Yüzdeye göre azalan; yüzdeler toplamı 100 ± 0,5 (TC-03) |
| Hata | Bozuk dosyada çökme yok, `ValueError` (TC-07, NFR-03) |
| Bellek | Görsel diske yazılmaz (NFR-05) |
| Hız | 1920×1080 görselde toplam ≤ 3 sn (NFR-01, TC-08) |

> Yer tutucudaki sürüm bu kuralların çoğunu zaten uyguluyor; bakıp geliştirebilirsin.

## 3. Testler: `tests/test_extractor.py`

Rapor Ek A'daki senaryolardan sana düşenler:

| Kod | Ne test edilecek |
|---|---|
| TC-01 | Tamamen `#FF0000` görsel, K=5 → tek elemanlı palet `#ff0000`, %100 |
| TC-02 | Rastgele çok renkli görsel → 5 elemanlı, azalan sıralı palet |
| TC-03 | Yüzdeler toplamı 100 ± 0,5 |
| TC-04 | HEX'ler `^#[0-9a-f]{6}$` biçiminde |
| TC-05 | Aynı görsel iki kez → birebir aynı sonuç |
| TC-06 | RGBA ve gri görsel hatasız çalışır |
| TC-07 | Bozuk dosya → `ValueError` |
| TC-08 | 1920×1080 görsel ≤ 3,0 sn |
| TC-12 | K=2..10 için palet uzunluğu K |

`tests/test_colors.py` içindeki yazılış biçimine bakabilirsin (TC-09, 10, 13 orada hazır).

## 4. Deneyler: `experiments.py` (Bölüm 3.4)

Kullanabileceğin hazır fonksiyonlar: `delta_e76`, `delta_e00`, `rgb_to_lab` (`core/colors.py`).

1. **Hız:** 640×480, 1280×720, 1920×1080, 3840×2160 çözünürlüklerinde küçültmeli ve küçültmesiz süre. Her biri 5 kez, ortalama ve standart sapma. Eşleştirilmiş t-testi (`scipy.stats.ttest_rel`).
2. **Renk uzayı:** En az 20 görselde K=5, RGB ve CIELAB paletleri. Her görsel için **ortalama ΔE76 ve ΔE00** (her pikselin kendi küme merkezine uzaklığı, ikisi de Lab'a çevrilerek). Wilcoxon testi (`scipy.stats.wilcoxon`, α=0,05).
3. **Elbow:** 3 tablo için K=1..10 WCSS (`KMeans.inertia_`) eğrisi (matplotlib).
4. SUS testini Fatma Nisa yürütüyor, sana düşmüyor.

`scipy` ve `matplotlib` gerekecek. Eklediğinde `requirements.txt` dosyasına yaz.

## 5. Git ile çalışma (önerilen)

```bash
git checkout -b atakan/extractor    # kendi dalın
# ... çalış ...
git add core/extractor.py tests/test_extractor.py
git commit -m "Gerçek K-Means çekirdeği ve testleri"
git push -u origin atakan/extractor
```

Sonra GitHub'da Pull Request aç; Semra birleştirir. Başkasının dosyasına (`app.py`, `core/colors.py`,
`core/export.py`) dokunman gerekirse önce Semra'ya haber ver.

## 6. Bitti sayılması için

- [ ] `python -m pytest -q` hepsi yeşil
- [ ] `streamlit run app.py` ile bir görselde palet çıkıyor
- [ ] Sözleşme (fonksiyon adları ve çıktı biçimi) değişmedi
