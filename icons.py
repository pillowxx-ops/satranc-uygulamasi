"""Tilki (piksel) teması için emojilerin yerine geçen 12x12 piksel ikonlar.

Diğer temalarda emoji olduğu gibi kalır. Kullanım:
    icons.set_text(widget, "💡 İpucu")   # düğme / etiket / menü eylemi; tema değişince kendini günceller
    icons.rich("🎉 Çözdün!")             # etiket HTML'i (emoji -> <img>)
Haritalar yalnızca dolguyu tanımlar; koyu kenar çizgisi otomatik eklenir.
'~' ve '!' kenar çizgisi almayan ince süslerdir (ses dalgası vb.).
"""
import html
import re

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QImage, QPixmap

from paths import ASSETS

N = 12
EDGE = "#1A1410"
PAL = {
    "R": "#D2483A", "F": "#F07A3A", "Y": "#FFD166", "y": "#FFF1A8", "d": "#E09A2E",
    "G": "#4F9D69", "g": "#8FD19E", "W": "#FFF8E8", "C": "#F1D9AE", "K": "#3B2412",
    "M": "#9C8F80", "T": "#A86A3A", "B": "#4CC9F0", "b": "#2A7FB8", "P": "#FF5D7A",
    "~": "#F1D9AE", "!": "#FF5D7A",
}
NO_EDGE = set("~!")

SPRITES = {
    "fire": [
        "............",
        ".....F......",
        ".....FF.....",
        "....FFF..F..",
        "....FYFF.F..",
        "...FFYYFFF..",
        "..FFYYyYFF..",
        "..FYYyyYYF..",
        "..FYyyyyYF..",
        "..FFYyyYFF..",
        "...FFYYFF...",
        "............",
    ],
    "trophy": [
        "............",
        "..YYYYYYYY..",
        ".YYyYYYYYdY.",
        ".Y.yYYYYd.Y.",
        ".YYyYYYYdYY.",
        "..YyYYYYd...",
        "...YYYYd....",
        ".....Yd.....",
        ".....Yd.....",
        "....YYdd....",
        "...TTTTTT...",
        "............",
    ],
    "check": [
        "............",
        "............",
        ".........gg.",
        "........ggG.",
        ".......ggG..",
        ".gg...ggG...",
        ".gGG.ggG....",
        "..GGGGG.....",
        "...GGG......",
        "....G.......",
        "............",
        "............",
    ],
    "cross": [
        "............",
        "............",
        ".RR.....RR..",
        ".RRR...RRR..",
        "..RRR.RRR...",
        "...RRRRR....",
        "....RRR.....",
        "...RRRRR....",
        "..RRR.RRR...",
        ".RRR...RRR..",
        ".RR.....RR..",
        "............",
    ],
    "puzzle": [
        "............",
        "....gg......",
        "...gggG.....",
        ".gggggGGG...",
        ".gGGGGGGG...",
        ".gGGGGGGGgG.",
        ".gGGGGGGGGG.",
        ".gGGGGGGG...",
        ".gGGGGGGG...",
        ".GGGGGGGG...",
        "............",
        "............",
    ],
    "knight": [
        "............",
        ".....WC.....",
        "....WCCC....",
        "...WCKCCC...",
        "..WCCCCCCC..",
        ".WCCCCCCCC..",
        ".CC..CCCCC..",
        ".....CCCC...",
        "....WCCCC...",
        "...WCCCCCC..",
        "..TTTTTTTT..",
        "............",
    ],
    "target": [
        "............",
        "...RRRRR....",
        "..RWWWWWR...",
        ".RWRRRRRWR..",
        ".RWRWWWRWR..",
        ".RWRWRWRWR..",
        ".RWRWWWRWR..",
        ".RWRRRRRWR..",
        "..RWWWWWR...",
        "...RRRRR....",
        "............",
        "............",
    ],
    "chart": [
        "............",
        "............",
        "........BB..",
        "........Bb..",
        ".....gG.Bb..",
        ".....gG.Bb..",
        "..yY.gG.Bb..",
        "..yY.gG.Bb..",
        "..yY.gG.Bb..",
        "..yY.gG.Bb..",
        "............",
        "............",
    ],
    "gear": [
        "............",
        ".....CC.....",
        "..C.CCCC.C..",
        "..CCCCCCCC..",
        "...CC..CC...",
        ".CCC....CCC.",
        ".CCC....CCC.",
        "...CC..CC...",
        "..CCCCCCCC..",
        "..C.CCCC.C..",
        ".....CC.....",
        "............",
    ],
    "sound": [
        "............",
        "........~...",
        "....C....~..",
        "...CC.~...~.",
        ".CCCC..~..~.",
        ".CCCC..~..~.",
        ".CCCC..~..~.",
        ".CCCC.~...~.",
        "...CC....~..",
        "....C...~...",
        "............",
        "............",
    ],
    "mute": [
        "............",
        "............",
        "....C.......",
        "...CC.......",
        ".CCCC.!...!.",
        ".CCCC..!.!..",
        ".CCCC...!...",
        ".CCCC..!.!..",
        "...CC.!...!.",
        "....C.......",
        "............",
        "............",
    ],
    "bulb": [
        "............",
        "....YYYY....",
        "...YyyYYd...",
        "..YYyYYYYd..",
        "..YyYYYYYd..",
        "..YYYYYYYd..",
        "...YYYYYd...",
        "....YYYd....",
        "....MMMM....",
        "....MMMM....",
        ".....MM.....",
        "............",
    ],
    "eye": [
        "............",
        "............",
        "............",
        "....WWWW....",
        "..WWWKKWWW..",
        ".WWWKbBKWWW.",
        ".WWWKbbKWWW.",
        "..WWWKKWWW..",
        "....WWWW....",
        "............",
        "............",
        "............",
    ],
    "party": [
        "............",
        ".....Y......",
        ".....Y......",
        "....YyY.....",
        ".YYYYyYYYY..",
        "..YYYyYYd...",
        "...YYYYd....",
        "...YY.Yd....",
        "..YY...dd...",
        "............",
        "............",
        "............",
    ],
    "calendar": [
        "............",
        "..K....K....",
        ".RRRRRRRRR..",
        ".RRRRRRRRR..",
        ".WWWWWWWWW..",
        ".WKWWKWWKW..",
        ".WWWWWWWWW..",
        ".WKWWKWWWW..",
        ".WWWWWWWWW..",
        "............",
        "............",
        "............",
    ],
    "clipboard": [
        "............",
        "....MMM.....",
        ".TTTMMMTTT..",
        ".TWWWWWWWT..",
        ".TWKKKKKWT..",
        ".TWWWWWWWT..",
        ".TWKKKKWWT..",
        ".TWWWWWWWT..",
        ".TWKKKKKWT..",
        ".TWWWWWWWT..",
        ".TTTTTTTTT..",
        "............",
    ],
}

# emoji -> ikon adı
EMOJI = {
    "🔥": "fire", "🏆": "trophy", "✓": "check", "✔": "check", "✅": "check", "✘": "cross",
    "❌": "cross", "🧩": "puzzle", "♞": "knight", "🎯": "target", "📈": "chart", "⚙": "gear",
    "🔊": "sound", "🔇": "mute", "💡": "bulb", "👁": "eye", "🎉": "party", "📅": "calendar",
    "📋": "clipboard",
}
_EMOJI_RE = re.compile("|".join(sorted(map(re.escape, EMOJI), key=len, reverse=True)) + "️?")

CTX = None  # AppContext; bind() ile ayarlanır


def bind(ctx):
    global CTX
    CTX = ctx


def pixel_on():
    return CTX is not None and getattr(CTX.theme, "pixel", False)


def _dpr():
    s = QGuiApplication.primaryScreen()
    return s.devicePixelRatio() if s else 1.0


def sprite(name) -> QImage:
    g = SPRITES[name]
    filled = lambda x, y: 0 <= x < N and 0 <= y < N and g[y][x] not in "." and g[y][x] not in NO_EDGE
    img = QImage(N, N, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    for y in range(N):
        for x in range(N):
            ch = g[y][x]
            if ch == ".":
                if any(filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    img.setPixelColor(x, y, QColor(EDGE))
            else:
                img.setPixelColor(x, y, QColor(PAL[ch]))
    return img


_pix = {}


def pixmap(name, logical=14):
    """Ekran pikselinde tam sayı katına büyütülmüş (keskin) ikon."""
    dpr = _dpr()
    k = max(1, round(logical * dpr / N))
    key = (name, k, dpr)
    if key not in _pix:
        pm = QPixmap.fromImage(sprite(name).scaled(N * k, N * k, Qt.IgnoreAspectRatio, Qt.FastTransformation))
        pm.setDevicePixelRatio(dpr)
        _pix[key] = pm
    return _pix[key]


def png_path(name, logical=14):
    """Zengin metin (<img>) için diske yazılmış ikon; (yol, mantıksal boyut)."""
    pm = pixmap(name, logical)
    d = ASSETS / "ui" / "icons"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{name}_{pm.width()}.png"
    if not p.exists():
        pm.toImage().save(str(p))
    return p.as_posix(), round(pm.width() / pm.devicePixelRatio())


def img_tag(name, logical=14):
    path, size = png_path(name, logical)
    return f'<img src="{path}" width="{size}" height="{size}" style="vertical-align: middle;">'


def rich(text, logical=14):
    """Metindeki emojileri piksel temada <img> ile değiştirir (diğer temalarda dokunmaz)."""
    if not pixel_on():
        return text
    return _EMOJI_RE.sub(lambda m: img_tag(EMOJI[m.group(0).rstrip("️")], logical), text)


def split(text):
    """'💡 İpucu' -> ('bulb', 'İpucu'); baştaki emoji yoksa (None, text)."""
    m = _EMOJI_RE.match(text)
    if not m:
        return None, text
    return EMOJI[m.group(0).rstrip("️")], text[m.end():].lstrip()


def set_text(w, text, logical=14):
    """Düğme / menü eylemi / etiket metni; piksel temada emoji yerine ikon. Tema değişince yenilenir."""
    w._icon_text = (text, logical)
    _apply(w)
    if CTX is not None and not getattr(w, "_icon_hooked", False):
        w._icon_hooked = True

        def again(_t, w=w):
            try:
                _apply(w)
            except RuntimeError:  # widget silinmiş
                pass
        CTX.theme_changed.connect(again)


def _apply(w):
    text, logical = w._icon_text
    if hasattr(w, "setIcon"):  # QPushButton / QAction
        name, rest = split(text)
        if pixel_on() and name:
            w.setIcon(QIcon(pixmap(name, logical)))
            if hasattr(w, "setIconSize"):
                w.setIconSize(QSize(logical, logical))
            w.setText(" " + rest if rest else "")
        else:
            w.setIcon(QIcon())
            w.setText(text)
    else:  # QLabel
        if pixel_on():
            w.setTextFormat(Qt.RichText)
            w.setText(rich(html.escape(text, quote=False) if "<" not in text else text, logical))
        else:
            w.setText(text)
