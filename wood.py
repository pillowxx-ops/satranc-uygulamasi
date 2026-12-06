"""Tilki teması: ahşap tabela görünümlü buton dokuları (QSS border-image ile 9 dilim kullanılır).

Her doku ART mantıksal piksellik sanat pikselleriyle çizilir; @2x sürümü yüksek DPI ekranlar içindir.
Dilim kalınlıkları: SLICE (sol/üst/sağ) ve SLICE_B (alt, kabartma gölgesiyle daha kalın).
"""
import random

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage

from paths import ASSETS

ART = 2
W, H = 40, 16          # sanat pikseli
SLICE, SLICE_B = 3, 4  # sanat pikseli
EDGE = "#1A1410"

VARIANTS = {
    #            gövde      ışık       gölge      damar      alt kabartma
    "wood":     ("#7E4E27", "#94602F", "#663D1D", "#6B4221", "#3B2412"),
    "wood_hov": ("#8E5A2D", "#A86E37", "#704321", "#7A4C26", "#3B2412"),
    "wood_down": ("#6B4220", "#7E4E27", "#55341A", "#5E3A1C", "#3B2412"),
    "wood_off": ("#5E4632", "#6E543D", "#4E3A2A", "#56402E", "#2E2218"),
    "fox":      ("#D97757", "#F0A06F", "#B85A3C", "#C9684A", "#5A2410"),
    "fox_hov":  ("#E8926F", "#F7B88C", "#C66A4A", "#D97F5E", "#5A2410"),
    "fox_down": ("#C0603F", "#D97757", "#A04C30", "#B05A3C", "#5A2410"),
}


def _art(variant, pressed=False):
    base, hi, lo, grain, bottom = (QColor(c) for c in VARIANTS[variant])
    edge = QColor(EDGE)
    img = QImage(W, H, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    rnd = random.Random(5)
    for y in range(H):
        for x in range(W):
            img.setPixelColor(x, y, base)
    for x in range(1, W - 1):
        img.setPixelColor(x, 1, hi)                        # üst ışık
    for y in range(1, H - 2):
        img.setPixelColor(1, y, hi)                        # sol ışık
        img.setPixelColor(W - 2, y, lo)                    # sağ gölge
    # damarlar (yalnız ortadaki tekrar eden bölgede)
    for _ in range(9):
        gy = rnd.randrange(SLICE + 1, H - SLICE_B - 1)
        gx = rnd.randrange(SLICE, W - SLICE - 5)
        for k in range(rnd.randrange(2, 5)):
            img.setPixelColor(gx + k, gy, grain)
    # alt kabartma (basılıyken yok)
    if not pressed:
        for x in range(1, W - 1):
            img.setPixelColor(x, H - 3, lo)
            img.setPixelColor(x, H - 2, bottom)
    else:
        for x in range(1, W - 1):
            img.setPixelColor(x, H - 2, lo)
    # koyu kenar, kertikli köşeler (tilkinin tabelasındaki gibi)
    for x in range(W):
        img.setPixelColor(x, 0, edge)
        img.setPixelColor(x, H - 1, edge)
    for y in range(H):
        img.setPixelColor(0, y, edge)
        img.setPixelColor(W - 1, y, edge)
    for x, y in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
        img.setPixelColor(x, y, QColor(0, 0, 0, 0))
    for x, y in ((1, 1), (W - 2, 1), (1, H - 2), (W - 2, H - 2)):
        img.setPixelColor(x, y, edge)
    return img


def _plank_panel():
    """Sayfa panosu: koyu ahşap tahtalar (tilkinin tabelası gibi), 3 sanat pikseli kenar."""
    PW, PH, S, P = 48, 36, 3, 10      # P: tahta genişliği (ek yerleri arası)
    base, hi, seam, grain = (QColor(c) for c in ("#5A3A1E", "#6B4522", "#2E1C0E", "#4A2F18"))
    edge = QColor(EDGE)
    img = QImage(PW, PH, QImage.Format_ARGB32)
    img.fill(base)
    rnd = random.Random(11)
    for y in range(S, PH - S):
        k = (y - S) % P
        for x in range(PW):
            if k == P - 1:
                img.setPixelColor(x, y, seam)       # tahta ek yeri
            elif k == 0:
                img.setPixelColor(x, y, hi)         # tahtanın üst ışığı
    for _ in range(14):
        gy = rnd.randrange(S, PH - S)
        if (gy - S) % P in (0, P - 1):
            continue
        gx = rnd.randrange(S, PW - S - 6)
        for k in range(rnd.randrange(2, 6)):
            img.setPixelColor(gx + k, gy, grain)
    # çerçeve: koyu dış çizgi + ahşap kenar + iç gölge
    frame, frame_hi = QColor("#7E4E27"), QColor("#94602F")
    for x in range(PW):
        for y in (0, PH - 1):
            img.setPixelColor(x, y, edge)
        img.setPixelColor(x, 1, frame_hi)
        img.setPixelColor(x, PH - 2, frame)
        img.setPixelColor(x, 2, edge)
        img.setPixelColor(x, PH - 3, edge)
    for y in range(PH):
        for x in (0, PW - 1):
            img.setPixelColor(x, y, edge)
        img.setPixelColor(1, y, frame_hi if 0 < y < PH - 1 else edge)
        img.setPixelColor(PW - 2, y, frame if 0 < y < PH - 1 else edge)
        if 1 < y < PH - 2:
            img.setPixelColor(2, y, edge)
            img.setPixelColor(PW - 3, y, edge)
    for x, y in ((0, 0), (PW - 1, 0), (0, PH - 1), (PW - 1, PH - 1)):
        img.setPixelColor(x, y, QColor(0, 0, 0, 0))
    # çiviler
    nail = QColor("#D9C39A")
    for x, y in ((1, 1), (PW - 2, 1), (1, PH - 2), (PW - 2, PH - 2)):
        img.setPixelColor(x, y, nail)
    return img


def _field():
    """Seçim kutusu / yazı alanı: ahşap çerçeveli koyu alan (tilkinin sohbet kutusu gibi)."""
    FW, FH = 40, 14
    img = QImage(FW, FH, QImage.Format_ARGB32)
    img.fill(QColor("#2A1A0C"))
    edge, frame, frame_hi, shade = QColor(EDGE), QColor("#7E4E27"), QColor("#94602F"), QColor("#1C1108")
    for x in range(FW):
        img.setPixelColor(x, 0, edge)
        img.setPixelColor(x, FH - 1, edge)
        img.setPixelColor(x, 1, frame_hi)
        img.setPixelColor(x, FH - 2, frame)
        img.setPixelColor(x, 2, shade)           # iç gölge
    for y in range(FH):
        img.setPixelColor(0, y, edge)
        img.setPixelColor(FW - 1, y, edge)
        if 0 < y < FH - 1:
            img.setPixelColor(1, y, frame_hi)
            img.setPixelColor(FW - 2, y, frame)
    for x, y in ((0, 0), (FW - 1, 0), (0, FH - 1), (FW - 1, FH - 1)):
        img.setPixelColor(x, y, QColor(0, 0, 0, 0))
    return img


def _save(name, art):
    d = ASSETS / "ui" / "wood"
    d.mkdir(parents=True, exist_ok=True)
    for scale, suffix in ((ART, ""),):  # @2x yok: Qt dilimleri @2x'te yanlış kesiyor
        art.scaled(art.width() * scale, art.height() * scale, Qt.IgnoreAspectRatio,
                   Qt.FastTransformation).save(str(d / f"{name}{suffix}.png"))
    return (d / f"{name}.png").as_posix()


def panel_border():
    s = 3 * ART
    return (f"border-image: url(\"{_save('panel', _plank_panel())}\") {s} {s} {s} {s} repeat repeat; "
            f"border-style: solid; border-width: {s}px; background: transparent;")


def field_border():
    s = 2 * ART
    return (f"border-image: url(\"{_save('field', _field())}\") {s + 2} {s} {s} {s} stretch stretch; "
            f"border-style: solid; border-width: {s + 2}px {s}px {s}px {s}px; background: transparent;")


def png(variant, pressed=False):
    """Dokuyu diske yazar (1x ve @2x); QSS için yolu döndürür."""
    d = ASSETS / "ui" / "wood"
    d.mkdir(parents=True, exist_ok=True)
    name = f"{variant}{'_p' if pressed else ''}"
    art = _art(variant, pressed)
    for scale, suffix in ((ART, ""),):  # @2x yok: Qt dilimleri @2x'te yanlış kesiyor
        art.scaled(W * scale, H * scale, Qt.IgnoreAspectRatio, Qt.FastTransformation).save(str(d / f"{name}{suffix}.png"))
    return (d / f"{name}.png").as_posix()


def border(variant, pressed=False):
    """QSS: 'border-image: ...; border-width: ...;' satırları."""
    s, b = SLICE * ART, SLICE_B * ART
    return (f"border-image: url(\"{png(variant, pressed)}\") {s} {s} {b} {s} repeat repeat; "
            f"border-style: solid; border-width: {s}px {s}px {b}px {s}px; background: transparent;")
