"""Ekranın köşesinde duran, her zaman üstte satranç widget'ı (uygulamanın tek penceresi)."""
import datetime as dt

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter
from PySide6.QtWidgets import (QComboBox, QFrame, QGraphicsColorizeEffect, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                               QMenu, QPushButton, QSizeGrip, QStackedWidget, QVBoxLayout, QWidget)

from analysis_ui import AnalysisPanel
from confetti import ConfettiOverlay
from scene import SceneFrame
from themes import rgba
from puzzle_themes import MAX_LEVEL, PER_LEVEL, THEMES, level_center, theme_name
import icons
from puzzles_ui import PuzzlePlayer
from settings_ui import SettingsPanel
from streak_ui import MILESTONES, StreakCelebration, StreakPage

MODES = {"daily": "🧩 Günlük", "random": "♞ Karışık", "theme": "🎯 Tematik", "analysis": "📈 Analiz"}
M = 14  # gölge için pencere kenar boşluğu
DEFAULT_SIZE = {"puzzle": (330 + 2 * M, 500 + 2 * M), "analysis": (360 + 2 * M, 660 + 2 * M)}
MIN_SIZE = (290 + 2 * M, 400 + 2 * M)
COLLAPSED_H = 46 + 2 * M
QMAX = 16777215


class LevelBar(QWidget):
    """Seviye ilerlemesi: parçalı çubuk."""

    def __init__(self, total, ctx, parent=None):
        super().__init__(parent)
        self.total, self.value, self.ctx = total, 0, ctx
        self.setFixedHeight(6)

    def set_value(self, v):
        self.value = v
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        gap = 4
        w = (self.width() - gap * (self.total - 1)) / self.total
        for i in range(self.total):
            p.setBrush(QColor(self.ctx.theme.accent) if i < self.value else QColor(255, 255, 255, 22))
            rad = 0 if self.ctx.theme.pixel else 3
            p.drawRoundedRect(QRectF(i * (w + gap), 0, w, self.height()), rad, rad)
        p.end()


class MiniWidget(QWidget):
    hidden = Signal()

    def __init__(self, ctx):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setObjectName("miniRoot")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Satranç")
        self.ctx = ctx
        self.mode = None
        self.day = None
        self.theme_key = ctx.store.get("widget_theme", "fork")
        self._drag = None
        self._programmatic = False
        self.collapsed = False
        self._save_timer = QTimer(self, singleShot=True, interval=400, timeout=self._save_geometry)

        frame = self.frame = SceneFrame(ctx)
        frame.setObjectName("miniFrame")
        self._apply_shadow(ctx.theme)
        ctx.theme_changed.connect(self._apply_shadow)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(M, M, M, M)
        outer.addWidget(frame)
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(12, 9, 12, 12)
        fl.setSpacing(9)
        self.confetti = ConfettiOverlay()

        # ---- başlık çubuğu
        bar = QHBoxLayout()
        bar.setSpacing(2)
        self.mode_btn = QPushButton()
        self.mode_btn.setObjectName("modeBtn")
        self.mode_btn.setToolTip("Mod değiştir")
        menu = QMenu(self)
        for key, name in MODES.items():
            a = menu.addAction("")
            icons.set_text(a, name)
            a.triggered.connect(lambda _=False, k=key: self.set_mode(k))
        self.mode_btn.setMenu(menu)
        bar.addWidget(self.mode_btn)
        bar.addStretch(1)
        self.streak_btn = QPushButton()
        icons.set_text(self.streak_btn, "🔥 0")
        self.streak_btn.setObjectName("streakOff")
        self.streak_btn.setCursor(Qt.PointingHandCursor)
        self.streak_btn.clicked.connect(self.toggle_streak)
        self._streak_grey = QGraphicsColorizeEffect(self.streak_btn)
        self._streak_grey.setColor(QColor("#8a8580"))
        self._streak_grey.setStrength(1.0)
        self.streak_btn.setGraphicsEffect(self._streak_grey)
        bar.addWidget(self.streak_btn)
        bar.addSpacing(4)
        self.btn_settings = self._mini_btn("⚙", "Ayarlar ve istatistikler", self.toggle_settings)
        self.btn_settings.setCheckable(True)
        self.btn_sound = self._mini_btn("", "Sesi aç / kapat", self.toggle_sound)
        self.btn_collapse = self._mini_btn("–", "Küçült / büyüt", self.toggle_collapse)
        self._mini_btn("×", "Kapat", self.close)
        for b in (self.btn_settings, self.btn_sound, self.btn_collapse, self._close_btn):
            bar.addWidget(b)
        self._sound_icon()
        fl.addLayout(bar)

        # ---- bulmaca sayfası
        self.puzzle_page = QWidget()
        pl = QVBoxLayout(self.puzzle_page)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(6)
        self.theme_row = QWidget()
        tr = QVBoxLayout(self.theme_row)
        tr.setContentsMargins(0, 0, 0, 0)
        tr.setSpacing(2)
        trow = QHBoxLayout()
        trow.setSpacing(3)
        self.theme_combo = QComboBox()
        self.theme_combo.currentIndexChanged.connect(self._theme_selected)
        self.lvl_down = self._small_btn("◀", "Bir seviye aşağı", lambda: self._change_level(-1))
        self.lvl_up = self._small_btn("▶", "Bir seviye atla", lambda: self._change_level(1))
        trow.addWidget(self.theme_combo, 1)
        trow.addWidget(self.lvl_down)
        trow.addWidget(self.lvl_up)
        tr.addLayout(trow)
        self.level_lbl = QLabel("")
        self.level_lbl.setTextFormat(Qt.RichText)
        self.level_lbl.setObjectName("small")
        tr.setSpacing(5)
        tr.addWidget(self.level_lbl)
        self.level_bar = LevelBar(PER_LEVEL, ctx)
        tr.addWidget(self.level_bar)
        pl.addWidget(self.theme_row)

        self.player = PuzzlePlayer(ctx, compact=True)
        self.player.result_known.connect(self._on_result)
        self.player.finished.connect(self._on_finished)
        self.btn_next = QPushButton("Sonraki ➜")
        self.btn_next.setObjectName("primary")
        self.btn_next.clicked.connect(self._next_clicked)
        self.player.extra.addWidget(self.btn_next)
        pl.addWidget(self.player, 1)

        # ---- diğer sayfalar
        self.analysis = AnalysisPanel(ctx)
        self.settings = SettingsPanel(ctx)
        self.streak_page = StreakPage(ctx)
        self.streak_page.back.connect(self.back_to_mode)
        self.stack = QStackedWidget()
        for w in (self.puzzle_page, self.analysis, self.settings, self.streak_page):
            self.stack.addWidget(w)
        fl.addWidget(self.stack, 1)
        self.frame = frame
        self.celebration = StreakCelebration(ctx, frame)
        self._was_active = True

        self.grip = QSizeGrip(self)
        self.grip.setFixedSize(14, 14)
        self.grip.setToolTip("Boyutlandır")
        self.grip.setStyleSheet("background: transparent;")

        self.setMinimumSize(*MIN_SIZE)
        self._initial_geometry()

    def _mini_btn(self, text, tip, fn):
        b = QPushButton()
        icons.set_text(b, text)
        b.setObjectName("mini")
        b.setToolTip(tip)
        b.setFixedSize(26, 24)
        b.clicked.connect(fn)
        if text == "×":
            self._close_btn = b
        return b

    def _small_btn(self, text, tip, fn):
        b = QPushButton(text)
        b.setToolTip(tip)
        b.setFixedWidth(30)
        b.setStyleSheet("padding: 4px 0;")
        b.clicked.connect(fn)
        return b

    # ================================================================ konum / boyut
    def _kind(self, mode=None):
        return "analysis" if (mode or self.mode) == "analysis" else "puzzle"

    def _saved_size(self, kind):
        s = self.ctx.store.get(f"widget_size2_{kind}")
        if s:
            w, h = map(int, s.split(","))
            return max(w, MIN_SIZE[0]), max(h, MIN_SIZE[1])
        return DEFAULT_SIZE[kind]

    def _initial_geometry(self):
        w, h = self._saved_size("puzzle")
        saved = self.ctx.store.get("widget_pos")
        if saved:
            x, y = map(int, saved.split(","))
            if any(s.availableGeometry().contains(QPoint(x + 20, y + 20)) for s in QGuiApplication.screens()):
                self._set_geom(QRect(x, y, w, h))
                return
        g = QGuiApplication.primaryScreen().availableGeometry()
        self._set_geom(QRect(g.right() - w - 16, g.bottom() - h - 16, w, h))

    def _set_geom(self, rect):
        self._programmatic = True
        self.setGeometry(rect)
        self._programmatic = False

    def _resize_anchored(self, w, h):
        """Sağ alt köşe sabit kalacak şekilde boyutlandır, ekrandan taşırma."""
        g = self.geometry()
        right, bottom = g.right(), g.bottom()
        scr = (self.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        w, h = min(w, scr.width()), min(h, scr.height())
        x = max(scr.left(), min(right - w + 1, scr.right() - w + 1))
        y = max(scr.top(), min(bottom - h + 1, scr.bottom() - h + 1))
        self._set_geom(QRect(x, y, w, h))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.grip.move(self.width() - self.grip.width() - M - 3, self.height() - self.grip.height() - M - 3)
        if self.celebration.isVisible():
            self.celebration.setGeometry(self.frame.rect())
        if not self._programmatic and not self.collapsed:
            self._save_timer.start()

    def _save_geometry(self):
        if self.collapsed:
            return
        self.ctx.store.set(f"widget_size2_{self._kind()}", f"{self.width()},{self.height()}")
        self.ctx.store.set("widget_pos", f"{self.x()},{self.y()}")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e):
        if self._drag is not None:
            self._drag = None
            self.ctx.store.set("widget_pos", f"{self.x()},{self.y()}")

    def toggle_collapse(self):
        g = self.geometry()
        self.collapsed = not self.collapsed
        self.stack.setVisible(not self.collapsed)
        self.grip.setVisible(not self.collapsed)
        if self.collapsed:
            self._expanded_h = g.height()
            self.setMinimumHeight(COLLAPSED_H)
            self.setFixedHeight(COLLAPSED_H)
            self.move(g.x(), g.bottom() - COLLAPSED_H + 1)
            self.btn_collapse.setText("□")
        else:
            self.setMinimumHeight(MIN_SIZE[1])
            self.setMaximumHeight(QMAX)
            self._resize_anchored(g.width(), self._expanded_h)
            self.btn_collapse.setText("–")

    def closeEvent(self, e):
        self.confetti.hide()
        self.ctx.store.set("widget_pos", f"{self.x()},{self.y()}")
        self.analysis.shutdown()
        super().closeEvent(e)
        QTimer.singleShot(0, self.hidden.emit)

    def showEvent(self, e):
        super().showEvent(e)
        if self.mode is None:
            self.start()
        elif self.mode == "daily" and self.day != dt.date.today():
            self.set_mode("daily")

    # ================================================================ modlar
    def start(self):
        s = self.ctx.store
        if s.has_puzzles and s.daily(dt.date.today())[1] != 1:
            self.set_mode("daily")
        else:
            m = s.get("widget_mode", "random")
            self.set_mode(m if m in MODES else "random")

    def set_mode(self, mode):
        old_kind = self._kind() if self.mode else None
        self.mode = mode
        self.ctx.store.set("widget_mode", mode)
        icons.set_text(self.mode_btn, MODES[mode] + " ▾")
        self.btn_settings.setChecked(False)
        if old_kind != self._kind() and not self.collapsed:
            self._resize_anchored(*self._saved_size(self._kind()))
        self.btn_settings.setChecked(False)
        self._update_streak()
        if mode == "analysis":
            self.stack.setCurrentWidget(self.analysis)
            self.analysis.setFocus()
            return
        self.stack.setCurrentWidget(self.puzzle_page)
        self.theme_row.setVisible(mode == "theme")
        if mode == "theme":
            self._fill_themes()
        self.next_puzzle()

    def back_to_mode(self):
        self.stack.setCurrentWidget(self.analysis if self.mode == "analysis" else self.puzzle_page)
        self.btn_settings.setChecked(False)
        self._update_info()

    def _open_page(self, page):
        if self.collapsed:
            self.toggle_collapse()
        page.refresh()
        self.stack.setCurrentWidget(page)
        self.btn_settings.setChecked(page is self.settings)

    def toggle_settings(self):
        if self.stack.currentWidget() is self.settings:
            self.back_to_mode()
        else:
            self._open_page(self.settings)

    def toggle_streak(self):
        if self.stack.currentWidget() is self.streak_page:
            self.back_to_mode()
        else:
            self._open_page(self.streak_page)

    def _update_streak(self):
        s, t = self.ctx.store, self.ctx.theme
        cur, _ = s.streaks()
        on = s.active_today()
        icons.set_text(self.streak_btn, f"🔥 {cur}")
        self.streak_btn.setObjectName("streakOn" if on else "streakOff")
        self._streak_grey.setEnabled(not on)
        self.streak_btn.style().unpolish(self.streak_btn)
        self.streak_btn.style().polish(self.streak_btn)
        self.streak_btn.setToolTip("Bugün seriyi uzattın ✓" if on else
                                   ("Serin tehlikede! Bugün 1 bulmaca çöz." if cur else
                                    "Bugün 1 bulmaca çözerek seri başlat"))

    def toggle_sound(self):
        self.ctx.sound.set_enabled(not self.ctx.sound.enabled)
        self._sound_icon()

    def _sound_icon(self):
        icons.set_text(self.btn_sound, "🔊" if self.ctx.sound.enabled else "🔇")

    # ================================================================ bulmacalar
    def next_puzzle(self):
        s = self.ctx.store
        if not s.has_puzzles:
            self.player.status.setText("Bulmaca veritabanı bulunamadı. setup_data.py çalıştırılmalı.")
            return
        self.btn_next.setText("Sonraki ➜")
        self._was_active = s.active_today()
        # günlükte çözümü gösterme yok: çözene kadar dene (ipucu serbest)
        self.player.btn_solution.setVisible(self.mode != "daily")
        if self.mode == "daily":
            self.day = dt.date.today()
            p, result = s.daily(self.day)
            if result != 1:
                self.player.load(p)
                self.btn_next.hide()
            else:
                self.player.show_finished(p, True)
                self._daily_done_button()
        elif self.mode == "random":
            self.btn_next.show()
            p = s.random_puzzle(s.widget_rating)
            if p:
                self.player.load(p)
        elif self.mode == "theme":
            self.btn_next.show()
            level, _ = s.theme_state(self.theme_key)
            p = s.theme_puzzle(self.theme_key, level)
            if p:
                self.player.load(p, show_themes=True)
        self._update_info()

    def _apply_shadow(self, t):
        # Tema değişince gölge efekti eski temanın görüntüsünü önbellekte tutup ekrana basıyordu
        # (yalnızca üzerine gelinen yerler yenileniyordu). Efekti kaldır, her şeyi yeniden çiz, sonra geri tak.
        self.frame.setGraphicsEffect(None)
        self.shadow = None
        QTimer.singleShot(0, self._repaint_all)

    def _repaint_all(self):
        for w in [self] + self.findChildren(QWidget):
            w.update()
        self.repaint()
        QTimer.singleShot(30, self._make_shadow)

    def _make_shadow(self):
        t = self.ctx.theme
        self.shadow = QGraphicsDropShadowEffect(self.frame)
        if t.pixel:  # tilki gibi: bulanık olmayan, sert piksel gölge
            self.shadow.setBlurRadius(0)
            self.shadow.setOffset(5, 6)
            self.shadow.setColor(QColor(0, 0, 0, 110))
        else:
            self.shadow.setBlurRadius(28)
            self.shadow.setOffset(0, 6)
            self.shadow.setColor(QColor(0, 0, 0, 150))
        self.frame.setGraphicsEffect(self.shadow)
        self.update()

    def _daily_done_button(self):
        self.btn_next.setText("Karışık ➜")
        self.btn_next.setToolTip("Karışık bulmacalara geç")
        self.btn_next.show()

    def _next_clicked(self):
        if self.mode == "daily":
            self.set_mode("random")
        else:
            self.next_puzzle()

    def _update_info(self):
        s = self.ctx.store
        self._update_streak()
        if self.mode == "theme":
            level, solved = s.theme_state(self.theme_key)
            self.level_lbl.setText(f"Seviye <b>{level}</b> · ~{level_center(level)} puan · "
                                   f"atlamak için <b>{solved}/{PER_LEVEL}</b>")
            self.level_bar.set_value(solved)
            self.lvl_down.setEnabled(level > 1)
            self.lvl_up.setEnabled(level < MAX_LEVEL)

    def _on_result(self, ok):
        s = self.ctx.store
        p = self.player.puzzle
        if self.mode == "daily":
            pass  # günlükte yanlış hamle başarısızlık sayılmaz; sonuç bulmaca bitince yazılır
        elif self.mode == "random":
            s.record_attempt(p["id"], "widget", None, ok)
            s.widget_result(ok, p["rating"])  # zorluk arka planda ayarlanır, puan gösterilmez
        elif self.mode == "theme":
            s.record_attempt(p["id"], "theme", self.theme_key, ok)

    def celebrate(self, power=1.0):
        b = self.player.board
        r = b.board_rect()
        origin = b.mapToGlobal(r.center().toPoint())
        self.confetti.burst(origin, self.frameGeometry(), power=power)

    def _on_finished(self, clean):
        daily_solved = self.mode == "daily" and not self.player.used_solution
        if daily_solved:
            self.ctx.store.finish_daily(self.day, True)
        if clean or daily_solved:
            QTimer.singleShot(80, lambda: self.celebrate(1.0))
        if daily_solved and not clean:  # hatasız değilse player sesi çalmadı
            QTimer.singleShot(150, lambda: self.ctx.sound.play("solved"))
        if not self.player.used_solution:
            self.ctx.store.record_activity()
            if not self._was_active:  # günün ilk çözümü: seri uzadı!
                self._was_active = True
                cur, _ = self.ctx.store.streaks()
                if cur in MILESTONES:
                    QTimer.singleShot(1300, lambda: self.celebrate(2.2))
                QTimer.singleShot(900, lambda: self.celebration.play(cur))
            self._update_streak()
        if self.mode == "daily":
            n = self.player.mistakes
            self.player._set_status("🎉 Hatasız çözdün!" if n == 0 else
                                    f"🎉 Çözdün! ({n + 1}. denemede)", True)
            self._daily_done_button()
        elif self.mode == "theme" and clean:
            level, solved, up = self.ctx.store.theme_solved(self.theme_key)
            self._update_info()
            self._refresh_theme_item()
            if up:
                QTimer.singleShot(700, lambda: self.celebrate(1.8))
                self.player.sound_handled = True
                QTimer.singleShot(150, lambda: self.ctx.sound.play("levelup"))
                self.player._set_status(f"🏆 Seviye atladın! Artık Seviye {level}.", True)
            gen = self.player.gen
            QTimer.singleShot(2500 if up else 1500,
                              lambda: self.next_puzzle() if gen == self.player.gen and self.mode == "theme"
                              and self.stack.currentWidget() is self.puzzle_page else None)

    # ---- tematik
    def _fill_themes(self):
        s = self.ctx.store
        counts = getattr(self, "_counts", None) or s.theme_counts()
        self._counts = counts
        states = s.all_theme_states()
        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        for key, name in THEMES.items():
            if counts.get(key, 0) < 20:
                continue
            self.theme_combo.addItem(f"{name} — Sv {states.get(key, (1, 0))[0]}", key)
        i = self.theme_combo.findData(self.theme_key)
        if i < 0:
            i = 0
            self.theme_key = self.theme_combo.itemData(0)
        self.theme_combo.setCurrentIndex(i)
        self.theme_combo.blockSignals(False)

    def _refresh_theme_item(self):
        i = self.theme_combo.findData(self.theme_key)
        if i >= 0:
            level, _ = self.ctx.store.theme_state(self.theme_key)
            self.theme_combo.setItemText(i, f"{theme_name(self.theme_key)} — Sv {level}")

    def _theme_selected(self, i):
        key = self.theme_combo.itemData(i)
        if key and key != self.theme_key:
            self.theme_key = key
            self.ctx.store.set("widget_theme", key)
            self.next_puzzle()

    def _change_level(self, d):
        level, _ = self.ctx.store.theme_state(self.theme_key)
        self.ctx.store.set_theme_level(self.theme_key, max(1, min(MAX_LEVEL, level + d)))
        self._refresh_theme_item()
        self.next_puzzle()
