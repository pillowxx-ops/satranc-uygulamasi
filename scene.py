"""Tilki uygulamasındaki (token-gostergesi) piksel sahnenin satranç widget'ına uyarlaması.

Gökyüzü (4 bant), güneş/ay, bulutlar/yıldızlar, çam ağaçları, çimen ve toprak; saate göre
şafak/gündüz/akşam/gece. Köşeler piksel basamaklı yuvarlak, kenar koyu çizgi.
"""
import datetime as dt
import json
import math
import random
from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QFrame

ART = 2        # bir sanat pikseli = 2 mantıksal piksel (tilkideki gibi)
CORNER = 6     # köşe yarıçapı (sanat pikseli)
EDGE = "#1A1410"

PALETTES = {
    "Gunduz": dict(Sky=["#4C9BE6", "#6DB3EE", "#9DD0F5", "#C8E8F8"], Far="#5E9F86", FarD="#4C8A73", Near="#2F7A44",
                   NearD="#22603A", Grass="#5DBB4C", GrassL="#86D663", GrassD="#3E9440", Dirt="#7A5232", DirtD="#5E3D24",
                   Star=None, Body="#FFE27A", BodyL="#FFF6C8", Cloud="#FFFFFF", CloudD="#DCEBF5"),
    "Aksam": dict(Sky=["#3A3478", "#7B4A8E", "#D0687A", "#F5A35C"], Far="#6A4A78", FarD="#563B64", Near="#2F3F4A",
                  NearD="#24313A", Grass="#4A8A4A", GrassL="#6AA85A", GrassD="#2F6A38", Dirt="#6A4530", DirtD="#4E3222",
                  Star=None, Body="#FFB347", BodyL="#FFD98A", Cloud="#F7B8A0", CloudD="#D98C8C"),
    "Gece": dict(Sky=["#0A1030", "#101A42", "#182452", "#22305F"], Far="#1E2E52", FarD="#182644", Near="#0F2A26",
                 NearD="#0A201C", Grass="#1F5A3A", GrassL="#2C7448", GrassD="#164530", Dirt="#3A2A22", DirtD="#2A1E18",
                 Star="#FFF7D6", Body="#F2EFD2", BodyL="#FFFFFF", Cloud=None, CloudD=None),
}

FOX_CONFIG = Path.home() / "Desktop" / "deneme" / "token-gostergesi" / "ayarlar.json"


def _location():
    """Tilkinin ayarlarındaki konum (yoksa Ankara)."""
    try:
        c = json.loads(FOX_CONFIG.read_text(encoding="utf-8-sig"))
        return float(c.get("Enlem", 39.93)), float(c.get("Boylam", 32.86))
    except Exception:
        return 39.93, 32.86


_sun = {}


def sun_times(day: dt.date):
    """Gün doğumu ve batımı (yerel saat, ondalık). NOAA basit formülü."""
    if day in _sun:
        return _sun[day]
    lat, lon = _location()
    g = 2 * math.pi / 365 * (day.timetuple().tm_yday - 1)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                   - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    r = math.pi / 180
    cos_ha = math.cos(90.833 * r) / (math.cos(lat * r) * math.cos(decl)) - math.tan(lat * r) * math.tan(decl)
    ha = math.degrees(math.acos(max(-1.0, min(1.0, cos_ha))))
    noon = dt.datetime.combine(day, dt.time(12)).astimezone()
    off = noon.utcoffset().total_seconds() / 3600
    rise = (720 - 4 * (lon + ha) - eq) / 60 + off
    sset = (720 - 4 * (lon - ha) - eq) / 60 + off
    _sun[day] = (rise, sset)
    return rise, sset


def phase(now=None):
    now = now or dt.datetime.now()
    h = now.hour + now.minute / 60
    rise, sset = sun_times(now.date())
    if rise + 0.75 <= h < sset - 0.5:
        return "Gunduz"
    if rise - 0.75 <= h < sset + 0.75:
        return "Aksam"
    return "Gece"


def scene_image(W, H, ph):
    """W x H sanat pikselinden oluşan sahne (QImage, köşeleri saydam)."""
    P = PALETTES[ph]
    col = {k: QColor(v).rgba() for k, v in P.items() if k != "Sky" and v}
    sky = [QColor(c).rgba() for c in P["Sky"]]
    px = [[0] * W for _ in range(H)]
    rnd = random.Random(7)
    ground = H - 9                     # çimen çizgisi: alttaki düğmelerin arkası
    band = max(1, math.ceil(ground / 4))
    for y in range(H):
        b = min(3, y // band)
        edge = (y + 1) % band == 0 and b < 3
        for x in range(W):
            px[y][x] = sky[b + 1] if edge and (x + y) % 2 == 0 else sky[b]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            px[y][x] = c

    if P["Star"]:
        for _ in range(W * H // 120):
            put(rnd.randrange(W), rnd.randrange(max(1, ground - 8)), col["Star"])
    # güneş/ay: başlık çubuğunun ortasındaki boşlukta
    bx, by = 3, 24   # tahtanın solundaki boş gökyüzü (başlık düğmelerinin altında)
    disc = [".XXX.", "XXXXX", "XXXXX", "XXXXX", ".XXX."]
    for y in range(5):
        for x in range(5):
            if disc[y][x] == "X":
                put(bx + x, by + y, col["BodyL"] if x <= 1 and y <= 1 else col["Body"])
    if ph == "Gece":
        for qx, qy in ((3, 1), (3, 2), (4, 2), (2, 3), (3, 3)):
            put(bx + qx, by + qy, sky[0])
    if P["Cloud"]:
        cloud = ["..XXX....", ".XXXXXX..", "XXXXXXXXX"]
        for i, cx in enumerate((int(W * 0.08), int(W * 0.62), int(W * 0.3), int(W * 0.8))):
            cy = rnd.randrange(12, max(13, ground - 16))
            for y in range(3):
                for x in range(9):
                    if cloud[y][x] == "X":
                        put(cx + x, cy + y, col["CloudD"] if y == 2 else col["Cloud"])

    def tree(tx, base, ht, c, cd):
        for r in range(ht):
            y = base - ht + r
            half = int(((r % 4) + (r // 4) * 1.5) / 1.4)
            for x in range(-half, half + 1):
                put(tx + x, y, cd if x > 0 else c)

    tx = 1
    while tx < W:
        tree(tx, ground + 1, rnd.randint(7, 10), col["Far"], col["FarD"])
        tx += rnd.randint(4, 6)
    tx = 3
    while tx < W:
        tree(tx, ground + 1, rnd.randint(11, 14), col["Near"], col["NearD"])
        tx += rnd.randint(9, 14)
    for x in range(W):
        for y in range(ground, H):
            d = y - ground
            if d == 0:
                c = col["GrassL"]
            elif d <= 2:
                c = col["Grass"]
            elif d == 3:
                c = col["GrassD"] if x % 3 == 0 else col["Dirt"]
            else:
                c = col["DirtD"] if (x * 7 + y * 3) % 11 == 0 else col["Dirt"]
            px[y][x] = c
        if rnd.randrange(3) == 0:
            put(x, ground - 1, col["GrassL"])
    for fx in (int(W * 0.3), int(W * 0.93)):
        put(fx, ground - 2, QColor("#FFD166").rgba())
        put(fx, ground - 1, col["GrassD"])

    # basamaklı yuvarlak köşeler + koyu kenar
    R = CORNER

    def inside(x, y):
        if not (0 <= x < W and 0 <= y < H):
            return False
        cx = R if x < R else (W - 1 - R if x > W - 1 - R else None)
        cy = R if y < R else (H - 1 - R if y > H - 1 - R else None)
        if cx is None or cy is None:
            return True
        return (x - cx) ** 2 + (y - cy) ** 2 <= (R + 0.3) ** 2

    img = QImage(W, H, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    edge = QColor(EDGE).rgba()
    for y in range(H):
        for x in range(W):
            if not inside(x, y):
                continue
            border = any(not inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            img.setPixel(x, y, edge if border else px[y][x])
    return img


class SceneFrame(QFrame):
    """Piksel temada arka plana tilki sahnesini çizen çerçeve; diğer temalarda normal QFrame."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._cache = (None, None)
        self._timer = QTimer(self, interval=60_000, timeout=self._tick)
        self._timer.start()
        self._phase = phase()

    def _tick(self):
        p = phase()
        if p != self._phase:
            self._phase = p
            self.update()

    def paintEvent(self, e):
        if not getattr(self.ctx.theme, "pixel", False):
            return super().paintEvent(e)
        W, H = max(16, self.width() // ART), max(16, self.height() // ART)
        key = (W, H, self._phase)
        if self._cache[0] != key:
            self._cache = (key, scene_image(W, H, self._phase))
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.drawImage(QRect(0, 0, W * ART, H * ART), self._cache[1])
        p.end()
