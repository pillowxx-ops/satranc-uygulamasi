"""Tilki teması için elle çizilmiş 16x16 piksel taşlar (at = tilki kafası).

Haritalar yalnızca taşın dolgusunu tanımlar; kenar çizgisi ve ışık/gölge otomatik eklenir:
  '#' gövde   'a' süs (turuncu)   'w' açık ton (tilki ağzı)   'e' göz/burun (kenar rengi)
Simetrik taşlar sol yarı (8 sütun) olarak yazılır ve aynalanır.
"""
import chess
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage

N = 16

HALF = {
    chess.PAWN: [
        "........",
        "........",
        "........",
        "........",
        "......##",
        ".....###",
        ".....###",
        "......##",
        ".....###",
        "......##",
        "......##",
        ".....###",
        "....####",
        "...#####",
        "...#####",
        "........",
    ],
    chess.ROOK: [
        "........",
        "........",
        "...##.##",
        "...#####",
        "...aaaaa",
        "....####",
        "....####",
        "....####",
        "....####",
        "....####",
        "....####",
        "...#####",
        "..######",
        "..######",
        "..######",
        "........",
    ],
    chess.BISHOP: [
        "........",
        ".......a",
        "......##",
        ".....###",
        "....####",
        "....####",
        "....####",
        ".....###",
        "......##",
        ".....aaa",
        "......##",
        ".....###",
        "....####",
        "..######",
        "..######",
        "........",
    ],
    chess.QUEEN: [
        "........",
        "...a..a.",
        "...#..##",
        "...#.###",
        "...#####",
        "....####",
        "....####",
        ".....###",
        ".....###",
        "....aaaa",
        ".....###",
        "....####",
        "...#####",
        "..######",
        "..######",
        "........",
    ],
    chess.KING: [
        "........",
        ".......#",
        ".....###",
        ".......#",
        "..####.#",
        ".#######",
        ".#######",
        "..######",
        "...#####",
        "....aaaa",
        ".....###",
        "....####",
        "...#####",
        "..######",
        "..######",
        "........",
    ],
}

# At: sola bakan tilki kafası
FOX = [
    "................",
    "........#...#...",
    ".......#a..#a...",
    ".......#######..",
    "......########..",
    ".....#########..",
    "...#####e#####..",
    "..############..",
    ".ew###########..",
    "..www#########..",
    "....ww#######...",
    "......#######...",
    ".....########...",
    "....#########...",
    "...##########...",
    "................",
]

PALETTES = {
    chess.WHITE: {"O": "#3B2412", "B": "#F3E3C3", "L": "#FFFDF4", "D": "#D2B07E", "a": "#D97757", "w": "#FFFFFF"},
    chess.BLACK: {"O": "#0E0A08", "B": "#3E3346", "L": "#6B5D75", "D": "#261F2C", "a": "#F0A06F", "w": "#D9C39A"},
}


def _grid(pt):
    if pt == chess.KNIGHT:
        return [list(r) for r in FOX]
    return [list(r + r[::-1]) for r in HALF[pt]]


def sprite(color, pt) -> QImage:
    pal = PALETTES[color]
    g = _grid(pt)
    filled = lambda x, y: 0 <= x < N and 0 <= y < N and g[y][x] != "."
    img = QImage(N, N, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    for y in range(N):
        for x in range(N):
            ch = g[y][x]
            if ch == ".":
                if any(filled(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    img.setPixelColor(x, y, QColor(pal["O"]))
                continue
            if ch == "#":
                key = "B"
                if not filled(x - 1, y) or not filled(x, y - 1):
                    key = "L"
                if not filled(x + 1, y) or not filled(x, y + 1):
                    key = "D"
            elif ch == "e":
                key = "O"
            else:
                key = ch
            img.setPixelColor(x, y, QColor(pal[key]))
    return img


_cache = {}


def scaled(color, pt, size, dpr=1.0):
    """Bulanıklaşmasın diye (ekran pikselinde) tam sayı katına büyütülmüş sprite.
    size: mantıksal piksel; dönen görüntünün devicePixelRatio değeri ayarlıdır."""
    k = max(1, round(size * dpr / N))
    key = (color, pt, k, dpr)
    if key not in _cache:
        img = sprite(color, pt).scaled(N * k, N * k, Qt.IgnoreAspectRatio, Qt.FastTransformation)
        img.setDevicePixelRatio(dpr)
        _cache[key] = img
    return _cache[key]


def export(folder):
    """Uygulama simgesi vb. için PNG olarak kaydeder."""
    folder.mkdir(parents=True, exist_ok=True)
    codes = {chess.PAWN: "P", chess.KNIGHT: "N", chess.BISHOP: "B", chess.ROOK: "R",
             chess.QUEEN: "Q", chess.KING: "K"}
    for color, c in ((chess.WHITE, "w"), (chess.BLACK, "b")):
        for pt, code in codes.items():
            sprite(color, pt).scaled(128, 128, Qt.IgnoreAspectRatio, Qt.FastTransformation).save(
                str(folder / f"{c}{code}.png"))
