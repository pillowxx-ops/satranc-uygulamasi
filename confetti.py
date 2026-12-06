"""Bulmaca çözülünce patlayan konfeti. Ekranda saydam, tıklamaları geçiren ayrı bir katmanda çizilir,
böylece widget'ın dışına da taşabilir."""
import math
import random

from PySide6.QtCore import QElapsedTimer, QPointF, QRect, QRectF, Qt, QTimer
import icons
from PySide6.QtGui import QColor, QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

COLORS = ["#ff4d6d", "#ff8a3d", "#ffd23f", "#7bd389", "#3ec1d3", "#5b8def", "#b36bff", "#ff6fd8", "#ffffff"]
PIXEL_COLORS = ["#FF5D7A", "#FFD166", "#06D6A0", "#4CC9F0", "#D97757", "#FFFFFF"]  # tilki uygulamasının konfetisi
PX = 3  # piksel konfeti ızgarası
GRAVITY = 1400.0   # px/sn²
DRAG = 1.6         # hava direnci (1/sn)


class _Piece:
    __slots__ = ("x", "y", "vx", "vy", "rot", "vrot", "flip", "vflip", "w", "h", "color", "circle", "life")


class ConfettiOverlay(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowTransparentForInput | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.pieces = []
        self.clock = QElapsedTimer()
        self.last = 0
        self.timer = QTimer(self, interval=16, timeout=self._tick)

    def burst(self, global_origin, around: QRect, count=110, power=1.0):
        """global_origin: patlamanın ekran koordinatı; around: katmanın kaplayacağı bölge (widget)."""
        scr = QGuiApplication.screenAt(global_origin) or QGuiApplication.primaryScreen()
        area = around.adjusted(-260, -360, 260, 120).intersected(scr.availableGeometry())
        if not self.isVisible() or not self.geometry().contains(area):
            self.setGeometry(area)
        ox, oy = global_origin.x() - self.x(), global_origin.y() - self.y()
        rnd = random.Random()
        for _ in range(int(count * power)):
            p = _Piece()
            ang = math.radians(rnd.uniform(-90 - 70, -90 + 70))  # yukarı doğru yelpaze
            speed = rnd.uniform(380, 950) * (0.85 + 0.3 * power)
            p.x, p.y = ox + rnd.uniform(-20, 20), oy + rnd.uniform(-10, 10)
            p.vx, p.vy = math.cos(ang) * speed, math.sin(ang) * speed
            p.rot, p.vrot = rnd.uniform(0, 360), rnd.uniform(-540, 540)
            p.flip, p.vflip = rnd.uniform(0, math.tau), rnd.uniform(6, 14)
            p.circle = rnd.random() < 0.22
            p.w = rnd.uniform(6, 11)
            p.h = p.w if p.circle else rnd.uniform(3.5, 6)
            p.color = QColor(rnd.choice(PIXEL_COLORS if icons.pixel_on() else COLORS))
            p.life = rnd.uniform(1.6, 2.4)
            self.pieces.append(p)
        if not self.timer.isActive():
            self.clock.start()
            self.last = 0
            self.timer.start()
        self.show()
        self.raise_()

    def _tick(self):
        now = self.clock.elapsed() / 1000
        dt = min(0.05, now - self.last)
        self.last = now
        alive = []
        for p in self.pieces:
            p.life -= dt
            if p.life <= 0 or p.y > self.height() + 20:
                continue
            p.vx -= p.vx * DRAG * dt
            p.vy += GRAVITY * dt - p.vy * DRAG * dt
            p.vx += math.sin(p.flip) * 30 * dt  # hafif savrulma
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.rot += p.vrot * dt
            p.flip += p.vflip * dt
            alive.append(p)
        self.pieces = alive
        if not alive:
            self.timer.stop()
            self.hide()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setPen(Qt.NoPen)
        if icons.pixel_on():  # dönmeyen, ızgaraya oturan piksel kareler; dönme yerine yanıp sönen boyut
            for c in self.pieces:
                col = QColor(c.color)
                col.setAlphaF(min(1.0, c.life / 0.5))
                s = PX * (2 if abs(math.cos(c.flip)) > 0.4 else 1)
                x, y = round(c.x / PX) * PX, round(c.y / PX) * PX
                p.fillRect(int(x - s / 2), int(y - s / 2), s, s, col)
            p.end()
            return
        p.setRenderHint(QPainter.Antialiasing)
        for c in self.pieces:
            col = QColor(c.color)
            col.setAlphaF(min(1.0, c.life / 0.5))  # son yarım saniyede sön
            p.setBrush(col)
            p.save()
            p.translate(QPointF(c.x, c.y))
            p.rotate(c.rot)
            sx = abs(math.cos(c.flip))  # dönen kâğıt etkisi
            if c.circle:
                p.drawEllipse(QRectF(-c.w / 2, -c.h / 2, c.w, c.h))
            else:
                w = max(1.0, c.w * sx)
                p.drawRect(QRectF(-w / 2, -c.h / 2, w, c.h))
            p.restore()
        p.end()
