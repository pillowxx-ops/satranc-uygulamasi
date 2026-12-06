from dataclasses import dataclass

from paths import ASSETS


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    # tahta
    light: str
    dark: str
    last_light: str
    last_dark: str
    select: str
    arrow: str
    piece_set: str
    # arayüz
    bg_top: str
    bg_bottom: str
    panel: str
    panel2: str
    border: str
    text: str
    muted: str
    accent: str
    accent_hover: str
    accent_dark: str
    accent_light: str
    danger: str
    gold: str
    streak: str
    buttons_3d: bool
    font: str = "Segoe UI Variable Text"
    pixel: bool = False   # köşesiz, kalın kenarlı, sert gölgeli piksel görünüm
    grounded: bool = False  # taşları ortak bir tabana oturt ve altlarına gölge çiz


LICHESS = Theme(
    key="lichess", name="Lichess",
    light="#f0d9b5", dark="#b58863", last_light="#cdd26a", last_dark="#aaa23a",
    select="rgba(20,85,30,0.5)", arrow="#15781b", piece_set="cburnett",
    bg_top="#262421", bg_bottom="#1b1a18", panel="#2e2c29", panel2="#383532", border="#47433f",
    text="#e6e3df", muted="#9c978f",
    accent="#629924", accent_hover="#74b02c", accent_dark="#4a7a1a", accent_light="#a6d66a",
    danger="#e0533f", gold="#f2c14e", streak="#ff9a3c",
    buttons_3d=False,
)

CHESSCOM = Theme(
    key="chesscom", name="Chess.com tarzı",
    light="#ebecd0", dark="#739552", last_light="#f5f682", last_dark="#b9ca43",
    select="rgba(255,255,51,0.5)", arrow="#ffaa00", piece_set="merida",
    bg_top="#34312e", bg_bottom="#272522", panel="#3c3936", panel2="#47443f", border="#55514c",
    text="#ffffff", muted="#aaa8a4",
    accent="#81b64c", accent_hover="#95c95f", accent_dark="#45753c", accent_light="#b5e07f",
    danger="#fa412d", gold="#ffc935", streak="#ff8a2b",
    buttons_3d=True,
)

# Masaüstündeki tilki uygulamasının (token-gostergesi) ahşap/piksel görünümü
TILKI = Theme(
    key="tilki", name="🦊 Tilki (piksel)",
    light="#EBD3A8", dark="#A86A3A", last_light="#F7C98A", last_dark="#C98950",
    select="rgba(217,119,87,0.55)", arrow="#D97757", piece_set="pixel",
    bg_top="#5A3A1E", bg_bottom="#3B2412", panel="#6B4220", panel2="#7E4E27", border="#1A1410",
    text="#FFF4DC", muted="#D9C39A",
    accent="#D97757", accent_hover="#E8926F", accent_dark="#5A2410", accent_light="#F0A06F",
    danger="#D2483A", gold="#FFD166", streak="#FFB347",
    buttons_3d=True, font="Monocraft", pixel=True,
)

THEMES = {t.key: t for t in (LICHESS, CHESSCOM, TILKI)}


def register_fonts():
    """assets/fonts içindeki yazı tiplerini (Monocraft, SIL OFL) uygulamaya tanıtır."""
    from PySide6.QtGui import QFontDatabase
    for f in (ASSETS / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))


def rgba(hex_color, alpha):
    """'#rrggbb' + 0..1 saydamlık -> QSS rgba()."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{int(alpha * 255)})"


def _icons(t: Theme):
    """Açılır menü oku ve onay işareti için tema renginde küçük SVG'ler üretir."""
    d = ASSETS / "ui" / t.key
    d.mkdir(parents=True, exist_ok=True)
    (d / "chevron.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M4 6l4 4 4-4" '
        f'fill="none" stroke="{t.muted}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        encoding="utf-8")
    (d / "check.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" '
        'fill="none" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        encoding="utf-8")
    return (d / "chevron.svg").as_posix(), (d / "check.svg").as_posix()


def stylesheet(t: Theme) -> str:
    import re
    css = _stylesheet(t)
    return re.sub(r"border-radius:\s*\d+px", "border-radius: 0px", css) if t.pixel else css


def _stylesheet(t: Theme) -> str:
    chevron, check = _icons(t)
    primary_3d = (f"border-bottom: 3px solid {t.accent_dark}; padding-bottom: 5px;" if t.buttons_3d else "")
    button_3d = (f"border-bottom: 3px solid {rgba('#000000', 0.35)}; padding-bottom: 5px;" if t.buttons_3d else "")
    return f"""
    * {{ font-family: '{t.font}', 'Segoe UI'; }}
    QWidget {{ background: transparent; color: {t.text}; font-size: 13px; }}
    QDialog, QMessageBox {{ background: {t.bg_bottom}; }}
    QWidget#miniRoot {{ background: transparent; }}
    QFrame#miniFrame {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t.bg_top}, stop:1 {t.bg_bottom});
        border: 1px solid {t.border}; border-radius: 16px; }}
    QLabel#muted {{ color: {t.muted}; }}
    QLabel#section {{ color: {t.muted}; font-size: 11px; font-weight: 700; padding-top: 10px; }}
    QLabel#bigNum {{ font-size: 20px; font-weight: 700; }}
    QLabel#small {{ color: {t.muted}; font-size: 11px; }}

    /* --- düğmeler --- */
    QPushButton {{
        background: {t.panel}; border: 1px solid {t.border}; border-radius: 9px;
        padding: 7px 10px; color: {t.text}; font-weight: 600; {button_3d} }}
    QPushButton:hover {{ background: {t.panel2}; border-color: {rgba(t.accent, 0.55)}; }}
    QPushButton:pressed {{ background: {t.border}; }}
    QPushButton:disabled {{ color: {rgba(t.muted, 0.55)}; background: {rgba(t.panel, 0.55)};
                            border-color: {rgba(t.border, 0.5)}; }}
    QPushButton#primary {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {t.accent_hover}, stop:1 {t.accent});
        border: none; color: #ffffff; {primary_3d} }}
    QPushButton#primary:hover {{ background: {t.accent_hover}; }}
    QPushButton#primary:pressed {{ background: {t.accent_dark}; }}
    QPushButton#mini {{ background: transparent; border: none; border-radius: 7px; padding: 0;
                        color: {t.muted}; font-size: 14px; font-weight: 400; }}
    QPushButton#mini:hover {{ background: {rgba('#ffffff', 0.08)}; color: {t.text}; }}
    QPushButton#mini:checked {{ background: {rgba(t.accent, 0.2)}; color: {t.accent_light}; }}
    QPushButton#modeBtn {{
        background: {rgba('#ffffff', 0.06)}; border: 1px solid {rgba('#ffffff', 0.08)};
        border-radius: 13px; padding: 4px 12px; font-size: 13px; font-weight: 700; text-align: left; }}
    QPushButton#modeBtn:hover {{ background: {rgba('#ffffff', 0.11)}; border-color: {rgba(t.accent, 0.5)}; }}
    QPushButton#modeBtn::menu-indicator {{ image: none; width: 0; }}
    QPushButton#streakOn, QPushButton#streakOff {{ border-radius: 12px; padding: 2px 10px;
                                                   font-weight: 800; font-size: 13px; }}
    QPushButton#streakOn {{ background: {rgba(t.streak, 0.16)}; color: {t.streak};
                            border: 1px solid {rgba(t.streak, 0.45)}; }}
    QPushButton#streakOn:hover {{ background: {rgba(t.streak, 0.26)}; }}
    QPushButton#streakOff {{ background: {rgba('#ffffff', 0.05)}; color: {t.muted};
                             border: 1px solid {rgba('#ffffff', 0.1)}; }}
    QPushButton#streakOff:hover {{ border-color: {rgba(t.streak, 0.5)}; }}
    QPushButton#nav {{ padding: 6px 2px; font-size: 13px; }}
    QPushButton#chip {{ padding: 4px 2px; font-size: 11px; font-weight: 600; border-radius: 8px; }}

    /* --- durum kutusu --- */
    QLabel#status, QLabel#statusOk, QLabel#statusBad {{
        border-radius: 10px; padding: 8px 10px; font-size: 13px; font-weight: 600; }}
    QLabel#status {{ background: {rgba('#ffffff', 0.05)}; border: 1px solid {rgba('#ffffff', 0.07)}; }}
    QLabel#statusOk {{ background: {rgba(t.accent, 0.17)}; border: 1px solid {rgba(t.accent, 0.5)};
                       color: {t.accent_light}; }}
    QLabel#statusBad {{ background: {rgba(t.danger, 0.15)}; border: 1px solid {rgba(t.danger, 0.5)};
                        color: #ff9d8f; }}
    QLabel#comment {{ background: {rgba('#ffffff', 0.05)}; border: 1px solid {rgba('#ffffff', 0.07)};
                      border-radius: 10px; padding: 7px 9px; font-size: 12px; }}

    /* --- kartlar --- */
    QFrame#card {{ background: {rgba('#ffffff', 0.045)}; border: 1px solid {rgba('#ffffff', 0.07)};
                   border-radius: 12px; }}

    /* --- giriş alanları --- */
    QComboBox {{ background: {t.panel}; border: 1px solid {t.border}; border-radius: 9px;
                 padding: 6px 26px 6px 10px; font-weight: 600; }}
    QComboBox:hover {{ border-color: {rgba(t.accent, 0.6)}; }}
    QComboBox::drop-down {{ border: none; width: 24px; }}
    QComboBox::down-arrow {{ image: url("{chevron}"); width: 12px; height: 12px; }}
    QComboBox QAbstractItemView {{ background: {t.panel}; border: 1px solid {t.border}; padding: 4px;
                                   selection-background-color: {t.panel2}; selection-color: {t.accent_light};
                                   outline: 0; }}
    QLineEdit, QPlainTextEdit {{ background: {t.panel}; border: 1px solid {t.border}; border-radius: 9px;
                                 padding: 6px 10px; selection-background-color: {t.accent}; }}
    QLineEdit:focus, QPlainTextEdit:focus {{ border-color: {t.accent}; }}
    QCheckBox {{ spacing: 9px; }}
    QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 6px; border: 1px solid {t.border};
                            background: {t.panel}; }}
    QCheckBox::indicator:hover {{ border-color: {t.accent}; }}
    QCheckBox::indicator:checked {{ background: {t.accent}; border-color: {t.accent}; image: url("{check}"); }}
    QSlider::groove:horizontal {{ height: 4px; background: {t.panel2}; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {t.accent}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ background: #ffffff; width: 14px; height: 14px; margin: -5px 0;
                                  border-radius: 7px; }}
    QListWidget {{ background: {t.panel}; border: 1px solid {t.border}; border-radius: 10px; padding: 4px;
                   outline: 0; }}
    QListWidget::item {{ padding: 8px; border-radius: 7px; }}
    QListWidget::item:selected {{ background: {t.panel2}; color: {t.accent_light}; }}
    QListWidget::item:hover {{ background: {rgba('#ffffff', 0.05)}; }}

    QProgressBar {{ background: {rgba('#ffffff', 0.06)}; border: none; border-radius: 2px; color: transparent; }}
    QProgressBar::chunk {{ background: {t.accent}; border-radius: 2px; }}
    QScrollBar:vertical {{ background: transparent; width: 6px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {rgba('#ffffff', 0.16)}; border-radius: 3px; min-height: 30px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

    QMenu {{ background: {t.panel}; border: 1px solid {t.border}; border-radius: 10px; padding: 6px; }}
    QMenu::item {{ padding: 7px 22px 7px 12px; border-radius: 6px; font-size: 13px; }}
    QMenu::item:selected {{ background: {t.panel2}; color: {t.accent_light}; }}
    QMenu::separator {{ height: 1px; background: {t.border}; margin: 4px 6px; }}
    QToolTip {{ background: {t.panel2}; color: {t.text}; border: 1px solid {t.border}; padding: 4px 8px; }}
    QDialogButtonBox QPushButton {{ min-width: 80px; }}
    """ + (_pixel_rules(t) if t.pixel else "")


def _pixel_rules(t: Theme) -> str:
    import wood
    """Piksel tema: yuvarlak köşe yok, 2px koyu kenar, düğmelerde sert alt gölge."""
    edge = t.border
    return f"""
    QWidget {{ font-size: 12px; }}
    QLabel#bigNum {{ font-size: 17px; }}
    QLabel#small, QLabel#section {{ font-size: 10px; }}
    QPushButton#chip {{ font-size: 9px; padding: 3px 0px; }}
    QLabel#status, QLabel#statusOk, QLabel#statusBad {{ font-size: 12px; }}
    QLabel#comment {{ font-size: 11px; }}
    QComboBox {{ padding: 5px 22px 5px 8px; }}
    QFrame#miniFrame {{ background: transparent; border: none; }}  /* sahneyi scene.SceneFrame çizer */
    QWidget#page {{ {wood.panel_border()} }}  /* ahşap tahtalardan pano */
    QLabel#small, QLabel#muted {{ background: {rgba('#1A1410', 0.62)}; color: {t.text}; padding: 1px 5px; }}
    QWidget#page QLabel#small, QWidget#page QLabel#muted, QFrame#card QLabel#small {{ background: transparent; padding: 0; }}
    /* butonlar: tahta çerçevesiyle aynı ahşap tabela dokusu (wood.py) */
    QPushButton {{ {wood.border("wood")} padding: 1px 6px 2px 6px; color: {t.text}; }}
    QPushButton:hover {{ {wood.border("wood_hov")} }}
    QPushButton:pressed {{ {wood.border("wood_down", True)} padding: 3px 6px 0px 6px; }}
    QPushButton:disabled {{ {wood.border("wood_off")} color: {rgba(t.muted, 0.6)}; }}
    QPushButton#primary {{ {wood.border("fox")} color: #FFF8E8; }}
    QPushButton#primary:hover {{ {wood.border("fox_hov")} }}
    QPushButton#primary:pressed {{ {wood.border("fox_down", True)} }}
    QPushButton#mini, QPushButton#mini:hover, QPushButton#mini:pressed {{ border-image: none; border: none; padding: 0; }}
    QPushButton#mini:hover {{ background: {rgba('#1A1410', 0.35)}; }}
    QPushButton#modeBtn, QPushButton#streakOn, QPushButton#streakOff {{ {wood.border("wood")} }}
    QPushButton#modeBtn:hover, QPushButton#streakOn:hover, QPushButton#streakOff:hover {{ {wood.border("wood_hov")} }}
    QPushButton#modeBtn:pressed {{ {wood.border("wood_down", True)} }}
    QPushButton#modeBtn {{ padding: 1px 10px 2px 8px; }}
    QPushButton#streakOn {{ color: {t.streak}; padding: 1px 8px 2px 8px; }}
    QPushButton#streakOff {{ color: {t.muted}; padding: 1px 8px 2px 8px; }}
    QLabel#status, QLabel#comment {{ background: #F3E3C3; color: #3B2412; border: 2px solid {edge}; }}
    QLabel#statusOk {{ background: #4F9D69; color: #FFF8E8; border: 2px solid {edge}; }}
    QLabel#statusBad {{ background: {t.danger}; color: #FFF8E8; border: 2px solid {edge}; }}
    QFrame#card {{ {wood.border("wood")} }}
    QComboBox, QLineEdit, QPlainTextEdit, QListWidget {{ {wood.field_border()} color: {t.text}; }}
    QComboBox {{ padding: 2px 20px 2px 6px; }}
    QLineEdit, QPlainTextEdit {{ padding: 2px 6px; }}
    QComboBox QAbstractItemView {{ background: #4E3222; }}
    QMenu {{ border: 2px solid {edge}; }}
    QComboBox QAbstractItemView {{ border: 2px solid {edge}; }}
    QCheckBox::indicator {{ border: 2px solid {edge}; }}
    QSlider::groove:horizontal {{ height: 6px; background: {edge}; }}
    QSlider::handle:horizontal {{ background: #F1D9AE; border: 2px solid {edge}; width: 10px; height: 14px;
                                  margin: -6px 0; }}
    QProgressBar {{ background: {edge}; }}
    QProgressBar::chunk {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #C96442, stop:1 #F0A06F); }}
    QScrollBar::handle:vertical {{ background: {t.panel2}; }}
    """
