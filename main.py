import datetime as dt
import sys

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QAction, QFont, QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QAbstractScrollArea, QAbstractSlider, QAbstractSpinBox, QApplication, QComboBox, QMenu,
                               QScrollBar, QSystemTrayIcon)

from context import AppContext
from paths import PIECES
from store import Store
from themes import register_fonts, stylesheet
from widget import MiniWidget

SERVER_NAME = "satranc-uygulamasi-tek-kopya"
REMINDER_HOUR = 20


def app_icon(ctx):
    if ctx.theme.piece_set == "tilki":
        import pixel_pieces
        if not (PIECES / "tilki" / "wN.png").exists():
            pixel_pieces.export(PIECES / "tilki")
        return QIcon(str(PIECES / "tilki" / "wN.png"))
    p = PIECES / ctx.theme.piece_set / "wN.svg"
    return QIcon(str(p)) if p.exists() else QIcon()


class NoWheelFilter(QObject):
    """Seçim kutuları, kaydırıcılar ve sayı kutuları fare tekerleğiyle değişmesin; teker sayfayı kaydırsın."""

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Wheel and isinstance(obj, (QComboBox, QAbstractSpinBox, QAbstractSlider)) \
                and not isinstance(obj, QScrollBar):
            w = obj.parentWidget()
            while w is not None and not isinstance(w, QAbstractScrollArea):
                w = w.parentWidget()
            if w is not None:
                sb = w.verticalScrollBar()
                sb.setValue(sb.value() - round(ev.angleDelta().y() / 120 * sb.singleStep() * 3))
            return True
        return False


class Controller(QObject):
    """Widget'ı ve sistem tepsisi simgesini yönetir."""

    def __init__(self, app, ctx):
        super().__init__()
        self.app, self.ctx = app, ctx
        register_fonts()
        ctx.theme_changed.connect(lambda t: app.setStyleSheet(stylesheet(t)))
        app.setStyleSheet(stylesheet(ctx.theme))
        app.setWindowIcon(app_icon(ctx))

        self.widget = MiniWidget(ctx)
        self.widget.hidden.connect(self.app.quit)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(app_icon(ctx))
            self.tray.setToolTip("Satranç bulmaca — tıkla: göster/gizle")
            menu = QMenu()
            a1 = QAction("Göster / gizle", menu)
            a1.triggered.connect(self.toggle)
            a2 = QAction("Çıkış", menu)
            a2.triggered.connect(self.widget.close)
            menu.addAction(a1)
            menu.addSeparator()
            menu.addAction(a2)
            self.tray.setContextMenu(menu)
            self._menu = menu
            self.tray.activated.connect(
                lambda r: self.toggle() if r == QSystemTrayIcon.Trigger else None)
            self.tray.messageClicked.connect(self.show)
            self.tray.show()

        # Akşam hatırlatıcısı (Duolingo gibi): o gün çözülmediyse 20:00'den sonra bir kez bildir
        self.reminder = QTimer(self, interval=60_000, timeout=self.check_reminder)
        self.reminder.start()
        QTimer.singleShot(5000, self.check_reminder)

    def check_reminder(self):
        s = self.ctx.store
        now = dt.datetime.now()
        today = now.date().isoformat()
        if (self.tray is None or s.get("reminder", "1") != "1" or now.hour < REMINDER_HOUR
                or s.get("reminded_day") == today or s.active_today()):
            return
        s.set("reminded_day", today)
        cur, _ = s.streaks()
        if cur:
            title, msg = f"🔥 {cur} günlük serin tehlikede!", "Seriyi korumak için bugün 1 bulmaca çöz."
        else:
            title, msg = "♞ Bugün bir bulmaca?", "1 bulmaca çöz, yeni bir seri başlat!"
        self.tray.showMessage(title, msg, app_icon(self.ctx), 8000)

    def show(self):
        if self.widget.isMinimized() or not self.widget.isVisible():
            self.widget.showNormal()
        self.widget.raise_()
        self.widget.activateWindow()

    def toggle(self):
        """Tepsiden: gizle/göster (kapatmadan)."""
        if self.widget.isVisible():
            self.widget.hide()
        else:
            self.show()


def main():
    app = QApplication(sys.argv)
    app._no_wheel = NoWheelFilter(app)
    app.installEventFilter(app._no_wheel)
    app.setApplicationName("Satranç")
    app.setFont(QFont("Segoe UI Variable Text", 10))
    app.setQuitOnLastWindowClosed(False)

    # Zaten açık bir kopya varsa onu öne getir ve çık
    sock = QLocalSocket()
    sock.connectToServer(SERVER_NAME)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.flush()
        sock.waitForBytesWritten(500)
        return

    QLocalServer.removeServer(SERVER_NAME)
    server = QLocalServer()
    server.listen(SERVER_NAME)

    ctx = AppContext(Store())
    ctl = Controller(app, ctx)

    def on_conn():
        c = server.nextPendingConnection()
        c.waitForReadyRead(500)
        c.close()
        ctl.show()

    server.newConnection.connect(on_conn)
    ctl.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
