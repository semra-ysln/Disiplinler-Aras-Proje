"""Palet dışa aktarma: PNG kartı, CSS değişkenleri, JSON.

Palet sözleşmesi (core/extractor.py ile ortak): her eleman şu anahtarları içeren
bir sözlüktür -> {"hex": "#rrggbb", "rgb": (R, G, B), "percent": 42.5}
"""
import io
import json

from PIL import Image, ImageDraw, ImageFont

from core.colors import contrast_ratio


def to_css(palette, prefix="color"):
    """Paleti ':root' CSS değişkenleri olarak döndürür."""
    lines = [f"  --{prefix}-{i}: {c['hex']};" for i, c in enumerate(palette, start=1)]
    return ":root {\n" + "\n".join(lines) + "\n}\n"


def to_json(palette):
    """Paleti yapılandırılmış JSON metni olarak döndürür."""
    data = {
        "count": len(palette),
        "colors": [
            {"hex": c["hex"], "rgb": list(c["rgb"]), "percent": round(float(c["percent"]), 2)}
            for c in palette
        ],
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def to_png(palette, width=1600, height=900):
    """Palet kartını PNG baytları olarak döndürür (renk şeritleri + HEX ve yüzde)."""
    if not palette:
        raise ValueError("Boş palet dışa aktarılamaz.")
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=max(18, width // 60))
    x0 = 0
    for i, c in enumerate(palette):
        # Son şerit kalan genişliği alır; yuvarlama boşluğu kalmaz.
        x1 = width if i == len(palette) - 1 else round(width * (i + 1) / len(palette))
        draw.rectangle([x0, 0, x1, height], fill=tuple(c["rgb"]))
        # Metin rengi: zemine göre daha okunaklı olan (siyah/beyaz).
        text_rgb = max(((0, 0, 0), (255, 255, 255)), key=lambda t: contrast_ratio(c["rgb"], t))
        label = f"{c['hex'].upper()}\n%{c['percent']:.1f}"
        draw.multiline_text((x0 + 20, height - 120), label, fill=text_rgb, font=font, spacing=8)
        x0 = x1
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
