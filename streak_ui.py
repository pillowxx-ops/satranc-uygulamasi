"""Duolingo tarzı günlük seri: haftalık şerit, aylık takvim, seri sayfası ve kutlama kartı."""
import datetime as dt

from PySide6.QtCore import QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QCheckBox, QFrame, QGraphicsColorizeEffect, QGraphicsOpacityEffect,
                               QHBoxLayout, QLabel, QLayout, QPushButton, QScrollArea, QVBoxLayout, QWidget)

import icons

DAYS = ["Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pz"]
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
          "Eylül", "Ekim", "Kasım", "Aralık"]
MILESTONES = (3, 7, 14, 30, 50, 100, 200, 365, 500, 1000)



class FitWidth(QWidget):
    """Kaydırma alanı içeriği: genişlik pencereye uyar (en küçük genişlik dayatmaz)."""

    def minimumSizeHint(self):
        s = super().minimumSizeHint()
        return QSize(0, s.height())

def streak_message(n):
    if n in MILESTONES:
        return f"Muhteşem! {n} gün dönüm noktası 🏆"
    if n == 1:
        return "Yeni bir seri başladı! Yarın da gel."
    return "Seriyi uzattın, böyle devam!"


def flame_label(size, ctx):
    l = QLabel()
    l.setAlignment(Qt.AlignCenter)

    def apply(_t=None):
        try:
            if ctx.theme.pixel:  # tilki teması: büyük piksel alev
                l.setStyleSheet("")
                l.setPixmap(icons.pixmap("fire", int(size * 0.9)))
            else:
                l.setText("🔥")
                l.setStyleSheet(f"font-family: 'Segoe UI Emoji'; font-size: {size}px;")
        except RuntimeError:
            pass
    apply()
    ctx.theme_changed.connect(apply)
    eff = QGraphicsColorizeEffect(l)
    eff.setColor(QColor("#8a8580"))
    eff.setStrength(1.0)
    eff.setEnabled(False)
    l.setGraphicsEffect(eff)
    l.grey = eff
    return l


class WeekStrip(QWidget):
    """Bu haftanın günleri: dolu = o gün bulmaca çözüldü."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.active = set()
        self.setFixedHeight(54)

    def set_days(self, active):
        self.active = active
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        t = self.ctx.theme
        p.setRenderHint(QPainter.Antialiasing, not t.pixel)
        shape = p.drawRect if t.pixel else p.drawEllipse  # piksel temada kare
        today = dt.date.today()
        monday = today - dt.timedelta(days=today.weekday())
        col_w = self.width() / 7
        d = min(28, col_w - 8)
        fl = QFont(t.font)
        fl.setPixelSize(11)
        for i in range(7):
            day = monday + dt.timedelta(days=i)
            cx = col_w * i + col_w / 2
            is_today = day == today
            p.setFont(fl)
            fl.setBold(is_today)
            p.setPen(QColor(t.streak) if is_today else QColor(t.muted))
            p.drawText(QRectF(cx - col_w / 2, 0, col_w, 16), Qt.AlignCenter, DAYS[i])
            r = QRectF(cx - d / 2, 22, d, d)
            if day in self.active:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(t.streak))
                if t.pixel:
                    p.setPen(QPen(QColor(t.border), 2))
                    shape(r.adjusted(1, 1, -1, -1))
                    p.setPen(QPen(QColor("white"), 3, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
                else:
                    shape(r)
                    p.setPen(QPen(QColor("white"), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                c = r.center()
                s = d / 28
                p.drawPolyline(QPolygonF([c + QPointF(-6 * s, 0), c + QPointF(-1.5 * s, 4.5 * s),
                                          c + QPointF(6 * s, -4.5 * s)]))
            elif is_today:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(t.streak), 2, Qt.DashLine))
                shape(r.adjusted(1, 1, -1, -1))
            elif day < today:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 22))
                shape(r)
            else:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(255, 255, 255, 30), 1.5))
                shape(r.adjusted(1, 1, -1, -1))
        p.end()


class MonthGrid(QWidget):
    """Bu ayın takvimi; seri yapılan günler turuncu."""

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.active = set()
        self.setMinimumHeight(190)

    def set_days(self, active):
        self.active = active
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = self.ctx.theme
        today = dt.date.today()
        first = today.replace(day=1)
        nxt = (first + dt.timedelta(days=32)).replace(day=1)
        ndays = (nxt - first).days
        rad = 0 if t.pixel else 6
        p.setRenderHint(QPainter.Antialiasing, not t.pixel)
        f = QFont(t.font)
        f.setPixelSize(12)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(t.text))
        p.drawText(QRectF(0, 0, self.width(), 18), Qt.AlignLeft | Qt.AlignVCenter,
                   f"{MONTHS[today.month - 1]} {today.year}")
        f.setBold(False)
        f.setPixelSize(10)
        p.setFont(f)
        gap = 4
        cw = (self.width() - 6 * gap) / 7
        rows = (first.weekday() + ndays + 6) // 7
        ch = min(cw, (self.height() - 40 - (rows - 1) * gap) / rows)
        for i in range(7):
            p.setPen(QColor(t.muted))
            p.drawText(QRectF(i * (cw + gap), 20, cw, 14), Qt.AlignCenter, DAYS[i])
        for n in range(ndays):
            day = first + dt.timedelta(days=n)
            idx = first.weekday() + n
            r = QRectF((idx % 7) * (cw + gap), 38 + (idx // 7) * (ch + gap), cw, ch)
            if day in self.active:
                p.setPen(QPen(QColor(t.border), 2) if t.pixel else Qt.NoPen)
                p.setBrush(QColor(t.streak))
                txt = QColor("white")
            elif day > today:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 8))
                txt = QColor(255, 255, 255, 60)
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 20))
                txt = QColor(t.muted)
            p.drawRoundedRect(r.adjusted(1, 1, -1, -1) if t.pixel else r, rad, rad)
            if day == today:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor(t.streak) if day not in self.active else QColor("white"), 2))
                p.drawRoundedRect(r.adjusted(1, 1, -1, -1), rad, rad)
            p.setPen(txt)
            p.drawText(r, Qt.AlignCenter, str(day.day))
        p.end()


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


class StreakPage(QWidget):
    back = Signal()

    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        inner = FitWidth()
        inner.setObjectName("page")
        inner.setAttribute(Qt.WA_StyledBackground, True)
        lay = QVBoxLayout(inner)
        lay.setSizeConstraint(QLayout.SetNoConstraint)
        lay.setContentsMargins(2, 0, 8, 0)
        lay.setSpacing(10)

        top = QHBoxLayout()
        self.flame = flame_label(64, ctx)
        top.addWidget(self.flame)
        nums = QVBoxLayout()
        nums.setSpacing(0)
        self.count = QLabel("0")
        self.count.setStyleSheet(f"font-size: 44px; font-weight: 800; color: {ctx.theme.streak};")
        sub = QLabel("günlük seri")
        sub.setStyleSheet("font-size: 15px; font-weight: 700;")
        nums.addWidget(self.count)
        nums.addWidget(sub)
        top.addLayout(nums)
        top.addStretch(1)
        lay.addLayout(top)

        self.state = QLabel()
        self.state.setWordWrap(True)
        lay.addWidget(self.state)

        self.week = WeekStrip(ctx)
        lay.addWidget(self.week)

        cards = QHBoxLayout()
        cards.setSpacing(6)
        f1, self.v_best = _card("🏆 en uzun")
        f2, self.v_month = _card("📅 bu ay")
        f3, self.v_today = _card("✓ bugün")
        for f in (f1, f2, f3):
            cards.addWidget(f)
        lay.addLayout(cards)

        self.month = MonthGrid(ctx)
        lay.addWidget(self.month)

        self.reminder = QCheckBox("Akşam 20:00'de hatırlat")
        self.reminder.setToolTip("O gün bulmaca çözmediysen akşam 20:00'de bildirim gelir")
        self.reminder.setChecked(ctx.store.get("reminder", "1") == "1")
        self.reminder.toggled.connect(lambda on: ctx.store.set("reminder", "1" if on else "0"))
        lay.addWidget(self.reminder)

        self.btn = QPushButton("Bulmaca çöz ➜")
        self.btn.setObjectName("primary")
        self.btn.clicked.connect(self.back.emit)
        lay.addWidget(self.btn)
        lay.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def refresh(self):
        s, t = self.ctx.store, self.ctx.theme
        cur, best = s.streaks()
        days = s.active_days()
        today = dt.date.today()
        done = today in days
        self.count.setText(str(cur))
        self.count.setStyleSheet(f"font-size: 44px; font-weight: 800; color: {t.streak if done else t.muted};")
        self.flame.grey.setEnabled(not done)
        if done:
            self.state.setText(icons.rich(f"<span style='color:{t.accent_light}'><b>✓ Bugün seriyi uzattın!</b></span> "
                                          f"Yarın görüşürüz."))
        elif cur:
            self.state.setText(f"<span style='color:{t.streak}'><b>Serin tehlikede!</b></span> "
                               f"Korumak için bugün 1 bulmaca çöz.")
        else:
            self.state.setText("Bugün 1 bulmaca çözerek yeni bir seri başlat.")
        self.week.set_days(days)
        self.month.set_days(days)
        self.v_best.setText(str(best))
        self.v_month.setText(str(sum(1 for d in days if d.year == today.year and d.month == today.month)))
        self.v_today.setText(str(s.solved_on(today)))
        self.btn.setText("Devam et ➜" if done else "Bulmaca çöz ➜")


class StreakCelebration(QWidget):
    """Günün ilk bulmacası çözülünce widget'ın üstünde beliren kutlama kartı."""

    def __init__(self, ctx, parent):
        super().__init__(parent)
        self.ctx = ctx
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("celebration")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(6)
        lay.addStretch(1)
        self.flame = flame_label(96, ctx)
        lay.addWidget(self.flame)
        self.count = QLabel()
        self.count.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.count)
        self.title = QLabel("günlük seri!")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setStyleSheet("font-size: 20px; font-weight: 800;")
        lay.addWidget(self.title)
        self.msg = QLabel()
        self.msg.setAlignment(Qt.AlignCenter)
        self.msg.setWordWrap(True)
        self.msg.setObjectName("muted")
        lay.addWidget(self.msg)
        lay.addSpacing(10)
        self.week = WeekStrip(ctx)
        lay.addWidget(self.week)
        lay.addSpacing(8)
        hint = QLabel("devam etmek için tıkla")
        hint.setAlignment(Qt.AlignCenter)
        hint.setObjectName("small")
        lay.addWidget(hint)
        lay.addStretch(1)

        self.opacity = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity)
        self.anim = QPropertyAnimation(self.opacity, b"opacity", self)
        self.anim.setDuration(260)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._anim_done)
        self.close_timer = QTimer(self, singleShot=True, interval=3600, timeout=self.dismiss)
        self.hide()

    def _set_count(self, n):
        self.count.setText(str(n))
        self.count.setStyleSheet(f"font-size: 64px; font-weight: 900; color: {self.ctx.theme.streak};")

    def play(self, streak):
        t = self.ctx.theme
        self.setStyleSheet(f"QWidget#celebration {{ background: {t.bg_bottom}; border-radius: 16px; }}")
        self.setGeometry(self.parentWidget().rect())
        self._set_count(max(0, streak - 1))
        self.msg.setText(icons.rich(streak_message(streak)))
        self.week.set_days(self.ctx.store.active_days() - {dt.date.today()})
        self.flame.grey.setEnabled(True)
        self.show()
        self.raise_()
        self.anim.stop()
        self.opacity.setEnabled(True)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.start()
        QTimer.singleShot(650, lambda: self._bump(streak))
        self.close_timer.start()

    def _bump(self, streak):
        """Sayı bir artar, alev yanar, bugünün dairesi dolar."""
        self.flame.grey.setEnabled(False)
        self._set_count(streak)
        self.week.set_days(self.ctx.store.active_days())
        self.ctx.sound.play("check")

    def dismiss(self):
        if not self.isVisible():
            return
        self.anim.stop()
        self.opacity.setEnabled(True)
        self.anim.setStartValue(self.opacity.opacity())
        self.anim.setEndValue(0.0)
        self.anim.start()

    def _anim_done(self):
        if self.opacity.opacity() < 0.05:
            self.hide()
        else:
            self.opacity.setEnabled(False)  # tam görünürken efekti kapat (iç içe efekt sorunlarını önler)

    def mousePressEvent(self, e):
        self.dismiss()

    def resizeEvent(self, e):
        super().resizeEvent(e)
