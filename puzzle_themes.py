# Lichess bulmaca temaları -> Türkçe adlar (sıra = listede görünme sırası)
THEMES = {
    "fork": "Çatal",
    "pin": "Açmaz",
    "skewer": "Şiş",
    "discoveredAttack": "Açarak Saldırı",
    "doubleCheck": "Çifte Şah",
    "hangingPiece": "Korumasız Taş",
    "trappedPiece": "Kapana Kısılan Taş",
    "sacrifice": "Fedakârlık",
    "deflection": "Saptırma",
    "attraction": "Çekme",
    "interference": "Araya Girme",
    "clearance": "Yol Açma",
    "capturingDefender": "Savunanı Alma",
    "xRayAttack": "X-Işını",
    "intermezzo": "Ara Hamle",
    "quietMove": "Sessiz Hamle",
    "defensiveMove": "Savunma Hamlesi",
    "zugzwang": "Zugzwang",
    "mateIn1": "1 Hamlede Mat",
    "mateIn2": "2 Hamlede Mat",
    "mateIn3": "3 Hamlede Mat",
    "mateIn4": "4 Hamlede Mat",
    "backRankMate": "Arka Sıra Matı",
    "smotheredMate": "Boğmaca Mat",
    "anastasiaMate": "Anastasia Matı",
    "arabianMate": "Arap Matı",
    "hookMate": "Kanca Matı",
    "bodenMate": "Boden Matı",
    "doubleBishopMate": "Çift Fil Matı",
    "dovetailMate": "Kırlangıç Kuyruğu Matı",
    "attackingF2F7": "f2/f7 Saldırısı",
    "kingsideAttack": "Şah Kanadı Saldırısı",
    "queensideAttack": "Vezir Kanadı Saldırısı",
    "exposedKing": "Açıkta Kalan Şah",
    "promotion": "Terfi",
    "underPromotion": "Eksik Terfi",
    "advancedPawn": "İlerlemiş Piyon",
    "enPassant": "Geçerken Alma",
    "castling": "Rok",
    "opening": "Açılış",
    "middlegame": "Oyun Ortası",
    "endgame": "Oyun Sonu",
    "pawnEndgame": "Piyon Oyun Sonu",
    "rookEndgame": "Kale Oyun Sonu",
    "queenEndgame": "Vezir Oyun Sonu",
    "bishopEndgame": "Fil Oyun Sonu",
    "knightEndgame": "At Oyun Sonu",
}

# Tematik mod seviyeleri
LEVEL_BASE = 500      # 1. seviyenin ortalama bulmaca puanı
LEVEL_STEP = 100      # her seviyede artış
PER_LEVEL = 5         # seviye atlamak için gereken çözüm
MAX_LEVEL = 24


def level_center(level: int) -> int:
    return LEVEL_BASE + (level - 1) * LEVEL_STEP


def theme_name(key: str) -> str:
    return THEMES.get(key, key)
