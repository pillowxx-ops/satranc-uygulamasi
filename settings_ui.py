"""Widget içindeki ayarlar + istatistik paneli."""
import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QLayout, QLineEdit,
                               QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget)

from paths import ROOT
from puzzle_themes import PER_LEVEL, THEMES, theme_name
import icons
from sounds import available_sets
from themes import THEMES as UI_THEMES

STARTUP_LNK = Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs\Startup\Satranç Bulmaca.lnk"



class FitWidth(QWidget):
    """Kaydırma alanı içeriği: genişlik pencereye uyar (en küçük genişlik dayatmaz)."""

    def minimumSizeHint(self):
        s = super().minimumSizeHint()
        return QSize(0, s.height())

def set_autostart(on):
    if not on:
        STARTUP_LNK.unlink(missing_ok=True)
        return
    pyw = Path(sys.executable).with_name("pythonw.exe")
    env = dict(os.environ, LNK=str(STARTUP_LNK), TGT=str(pyw if pyw.exists() else sys.executable),
               ARGS=f'"{ROOT / "main.py"}"', WD=str(ROOT))
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK);"
          "$s.TargetPath=$env:TGT;$s.Arguments=$env:ARGS;$s.WorkingDirectory=$env:WD;$s.Save()")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=30, check=True)


def _section(text):
    l = QLabel(text.upper())
    l.setObjectName("section")
    return l


def _card(title):
    f = QFrame()
    f.setObjectName("card")
    l = QVBoxLayout(f)
    l.setContentsMargins(7, 6, 5, 6)
    l.setSpacing(0)
    v = QLabel("0")
    v.setObjectName("bigNum")
    t = QLabel()
    icons.set_text(t, title, 12)
    t.setObjectName("small")
    l.addWidget(v)
    l.addWidget(t)
    return f, v


def _row(*widgets):
    r = QHBoxLayout()
    r.setSpacing(6)
    for w in widgets:
        if isinstance(w, str):
            w = QLabel(w)
        r.addWidget(w)
    return r


class SettingsPanel(QWidget):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        snd = ctx.sound

        inner = FitWidth()
        inner.setObjectName("page")
        inner.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(inner)
        lay.setSizeConstraint(QLayout.SetNoConstraint)
        lay.setContentsMargins(2, 0, 8, 0)
        lay.setSpacing(6)

        # --- istatistik
        lay.addWidget(_section("İstatistikler"))
        cards = QHBoxLayout()
        cards.setSpacing(6)
        self.cards = {}
        for key, title in (("streak", "🔥 seri"), ("best", "🏆 en uzun"), ("solved", "✓ çözülen")):
            f, v = _card(title)
            self.cards[key] = v
            cards.addWidget(f)
        lay.addLayout(cards)
        self.stats = QLabel()
        self.stats.setTextFormat(Qt.RichText)
        self.stats.setWordWrap(True)
        self.stats.setObjectName("small")
        lay.addWidget(self.stats)

        # --- görünüm
        lay.addWidget(_section("Görünüm"))
        self.theme = QComboBox()
        for key, th in UI_THEMES.items():
            self.theme.addItem(th.name, key)
        self.theme.setCurrentIndex(self.theme.findData(ctx.theme.key))
        self.theme.currentIndexChanged.connect(lambda i: ctx.set_theme(self.theme.itemData(i)))
        lay.addLayout(_row("Tema:", self.theme))
        cb = QCheckBox("Koordinatları göster")
        cb.setChecked(ctx.show_coords)
        cb.toggled.connect(ctx.apply_coords)
        lay.addWidget(cb)

        # --- ses
        lay.addWidget(_section("Ses"))
        self.sound_cb = QCheckBox("Ses efektleri")
        self.sound_cb.setChecked(snd.enabled)
        self.sound_cb.toggled.connect(snd.set_enabled)
        lay.addWidget(self.sound_cb)
        vol = QSlider(Qt.Horizontal)
        vol.setRange(0, 100)
        vol.setValue(snd.volume)
        vol.valueChanged.connect(snd.set_volume)
        vol.sliderReleased.connect(lambda: snd.play("move"))
        lay.addLayout(_row("Düzey:", vol))
        self.sound_set = QComboBox()
        for key, name in available_sets().items():
            self.sound_set.addItem(name, key)
        self.sound_set.setCurrentIndex(max(0, self.sound_set.findData(snd.sound_set)))

        def on_set(i):
            snd.set_sound_set(self.sound_set.itemData(i))
            QTimer.singleShot(250, lambda: snd.play("move"))
        self.sound_set.currentIndexChanged.connect(on_set)
        lay.addLayout(_row("Set:", self.sound_set))
        tests = QHBoxLayout()
        tests.setSpacing(3)
        for text, name in (("Hamle", "move"), ("Alma", "capture"), ("Şah", "check"),
                           ("Yanlış", "wrong"), ("Çözüldü", "solved")):
            b = QPushButton(text)
            b.setObjectName("chip")
            b.clicked.connect(lambda _=False, n=name: snd.play(n))
            tests.addWidget(b)
        lay.addLayout(tests)

        # --- analiz
        lay.addWidget(_section("Analiz"))
        self.speed = QComboBox()
        opts = [("Hızlı (0.1 sn/hamle)", "0.1"), ("Normal (0.3 sn/hamle)", "0.3"),
                ("Derin (1 sn/hamle)", "1.0"), ("Çok derin (3 sn/hamle)", "3.0")]
        for name, v in opts:
            self.speed.addItem(name, v)
        self.speed.setCurrentIndex(max(0, self.speed.findData(ctx.store.get("analysis_seconds", "0.3"))))
        self.speed.currentIndexChanged.connect(
            lambda i: ctx.store.set("analysis_seconds", self.speed.itemData(i)))
        lay.addLayout(_row("Süre:", self.speed))
        for key, name in (("lichess", "Lichess:"), ("chesscom", "Chess.com:")):
            e = QLineEdit(ctx.store.get(f"user_{key}", ""))
            e.setPlaceholderText("kullanıcı adı")
            e.editingFinished.connect(lambda k=key, w=e: ctx.store.set(f"user_{k}", w.text().strip()))
            lbl = QLabel(name)
            lbl.setFixedWidth(72)
            lay.addLayout(_row(lbl, e))

        # --- genel
        lay.addWidget(_section("Genel"))
        self.autostart = QCheckBox("Windows açılınca başlat")
        self.autostart.setChecked(STARTUP_LNK.exists())
        self.autostart.toggled.connect(self._autostart)
        lay.addWidget(self.autostart)

        note = QLabel("Bulmacalar: Lichess veritabanı (CC0) · Motor: Stockfish (GPL) · "
                      "Taşlar: Lichess cburnett/merida · Sesler: Lichess SFX/Piyano/NES/Fütüristik — "
                      "Enigmahack (AGPLv3+)")
        note.setObjectName("small")
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def _autostart(self, on):
        try:
            set_autostart(on)
        except Exception as e:
            self.autostart.blockSignals(True)
            self.autostart.setChecked(not on)
            self.autostart.blockSignals(False)
            self.autostart.setToolTip(f"Ayarlanamadı: {e}")

    def refresh(self):
        s = self.ctx.store
        self.sound_cb.blockSignals(True)
        self.sound_cb.setChecked(self.ctx.sound.enabled)
        self.sound_cb.blockSignals(False)
        cur, best = s.streaks()
        st = s.stats()
        rate = f"%{100 * st['solved'] / st['total']:.0f}" if st["total"] else "—"
        self.cards["streak"].setText(str(cur))
        self.cards["best"].setText(str(best))
        self.cards["solved"].setText(str(st["solved"]))
        lines = [f"Günlük bulmaca <b>{st['daily_solved']}</b>/{st['daily_total']} · başarı <b>{rate}</b>"]
        states = s.all_theme_states()
        if states:
            top = sorted(states.items(), key=lambda kv: (-kv[1][0], -kv[1][1]))[:5]
            lines.append("🎯 " + ", ".join(f"{theme_name(t)} Sv{l}" for t, (l, _) in top))
        self.stats.setText(icons.rich("<br>".join(lines), 12))
