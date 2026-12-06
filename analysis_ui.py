import io

import chess
import chess.pgn
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QKeySequence, QPainter, QPainterPath, QPen,
                           QPolygonF, QShortcut)
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QFrame, QGridLayout,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPlainTextEdit, QProgressBar,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

import fetchers
import icons
from engine import LABELS, AnalysisWorker, Task, classify, eval_text, win_pct

SIDE_TR = {chess.WHITE: "Beyaz", chess.BLACK: "Siyah"}


# ---------------------------------------------------------------- bileşenler
class EvalBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(28)
        self.win = 50.0
        self.text = ""
        self.white_bottom = True
        self.board_ref = None

    def set_eval(self, res, board):
        if res is None:
            self.win, self.text = 50.0, ""
        else:
            self.win = win_pct(res["cp"])
            self.text = eval_text(res, board)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        w = self.width()
        if self.board_ref is not None:  # tahtayla aynı yükseklikte çiz
            r = self.board_ref.board_rect()
            p.translate(0, r.top())
            h = int(r.height())
        else:
            h = self.height()
        white_h = h * self.win / 100
        pix = icons.pixel_on()
        dark, light = (QColor("#2A1A0C"), QColor("#F3E3C3")) if pix else (QColor("#403d39"), QColor("#f0f0f0"))
        p.setRenderHint(QPainter.Antialiasing)
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), 0 if pix else 5, 0 if pix else 5)
        p.setClipPath(clip)
        p.fillRect(0, 0, w, h, dark)
        if self.white_bottom:
            p.fillRect(QRectF(0, h - white_h, w, white_h), light)
        else:
            p.fillRect(QRectF(0, 0, w, white_h), light)
        if pix:  # piksel çerçeve
            p.setPen(QPen(QColor("#1A1410"), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(1, 1, w - 2, h - 2))
        p.setPen(QPen(QColor(200, 60, 60, 160), 1))
        p.drawLine(0, h // 2, w, h // 2)
        f = QFont()
        f.setPixelSize(10)
        f.setBold(True)
        p.setFont(f)
        white_ahead = self.win >= 50
        at_bottom = white_ahead == self.white_bottom
        p.setPen(dark if white_ahead else light)
        rect = QRectF(0, h - 20, w, 18) if at_bottom else QRectF(0, 2, w, 18)
        p.drawText(rect, Qt.AlignCenter, self.text.replace("+", ""))
        p.end()


class EvalGraph(QWidget):
    ply_clicked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(110)
        self.evals = []
        self.labels = []
        self.ply = 0
        self.setCursor(Qt.PointingHandCursor)

    def set_data(self, evals, labels, ply):
        self.evals, self.labels, self.ply = evals, labels, ply
        self.update()

    def _x(self, i):
        n = max(1, len(self.evals) - 1)
        return 4 + (self.width() - 8) * i / n

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        clip = QPainterPath()
        pix = icons.pixel_on()
        clip.addRoundedRect(QRectF(0, 0, w, h), 0 if pix else 8, 0 if pix else 8)
        p.setClipPath(clip)
        p.fillRect(0, 0, w, h, QColor("#2A1A0C") if pix else QColor(255, 255, 255, 12))
        pts = [(i, win_pct(e["cp"])) for i, e in enumerate(self.evals) if e is not None]
        if len(pts) >= 2:
            poly = QPolygonF([QPointF(self._x(pts[0][0]), h)])
            for i, wp in pts:
                poly.append(QPointF(self._x(i), h * (1 - wp / 100)))
            poly.append(QPointF(self._x(pts[-1][0]), h))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#F3E3C3") if pix else QColor(235, 235, 235, 200))
            p.drawPolygon(poly)
        p.setPen(QPen(QColor(255, 255, 255, 50), 1, Qt.DashLine))
        p.drawLine(0, h / 2, w, h / 2)
        # hata noktaları
        for m, lab in enumerate(self.labels):
            if lab and lab[0] in ("inaccuracy", "mistake", "blunder") and self.evals[m + 1] is not None:
                c = QColor(LABELS[lab[0]][2])
                p.setPen(QPen(QColor(0, 0, 0, 120), 1))
                p.setBrush(c)
                pt = QPointF(self._x(m + 1), h * (1 - win_pct(self.evals[m + 1]["cp"]) / 100))
                if pix:
                    p.setPen(QPen(QColor("#1A1410"), 2))
                    p.drawRect(QRectF(pt.x() - 4, pt.y() - 4, 8, 8))
                else:
                    p.drawEllipse(pt, 4, 4)
        if self.evals:
            x = self._x(self.ply)
            p.setPen(QPen(QColor("#D97757") if pix else QColor("#3692e7"), 2))
            p.drawLine(QPointF(x, 0), QPointF(x, h))
        if pix:
            p.setClipping(False)
            p.setPen(QPen(QColor("#1A1410"), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(QRectF(1, 1, w - 2, h - 2))
        p.end()

    def mousePressEvent(self, e):
        if len(self.evals) > 1:
            n = len(self.evals) - 1
            i = round((e.position().x() - 4) / max(1, self.width() - 8) * n)
            self.ply_clicked.emit(max(0, min(n, i)))


# ---------------------------------------------------------------- diyaloglar
class PgnDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PGN yapıştır")
        self.resize(560, 420)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Maçın PGN metnini buraya yapıştır (Lichess/Chess.com → Paylaş → PGN):"))
        self.edit = QPlainTextEdit()
        self.edit.setPlaceholderText('[White "..."]\n[Black "..."]\n\n1. e4 e5 2. Nf3 Nc6 ...')
        lay.addWidget(self.edit)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Analiz et")
        bb.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def pgn(self):
        return self.edit.toPlainText()


class FetchDialog(QDialog):
    SOURCES = {"lichess": ("Lichess", fetchers.lichess_games),
               "chesscom": ("Chess.com", fetchers.chesscom_games)}

    def __init__(self, ctx, source, parent=None):
        super().__init__(parent)
        self.ctx, self.source = ctx, source
        name, self.fn = self.SOURCES[source]
        self.setWindowTitle(f"{name}'dan maç getir")
        self.resize(640, 520)
        self.games = []
        self.selected_pgn = None
        self.username = ""
        self.task = None

        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.user = QLineEdit(ctx.store.get(f"user_{source}", ""))
        self.user.setPlaceholderText(f"{name} kullanıcı adı")
        self.user.returnPressed.connect(self.fetch)
        self.btn = QPushButton("Getir")
        self.btn.setObjectName("primary")
        self.btn.clicked.connect(self.fetch)
        row.addWidget(self.user, 1)
        row.addWidget(self.btn)
        lay.addLayout(row)
        self.msg = QLabel("")
        self.msg.setObjectName("muted")
        lay.addWidget(self.msg)
        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda *_: self.choose())
        lay.addWidget(self.list, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Analiz et")
        bb.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        bb.accepted.connect(self.choose)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        if self.user.text():
            self.fetch()

    def fetch(self):
        u = self.user.text().strip()
        if not u or (self.task and self.task.isRunning()):
            return
        self.username = u
        self.ctx.store.set(f"user_{self.source}", u)
        self.msg.setText("Maçlar getiriliyor…")
        self.btn.setEnabled(False)
        self.list.clear()
        self.task = Task(self.fn, u, parent=self)
        self.task.done.connect(self._loaded)
        self.task.error.connect(self._error)
        self.task.start()

    def _loaded(self, games):
        self.btn.setEnabled(True)
        self.games = games
        self.msg.setText(f"{len(games)} maç bulundu. Analiz etmek için birini seç.")
        speeds = {"bullet": "Bullet", "blitz": "Blitz", "rapid": "Hızlı", "classical": "Klasik",
                  "daily": "Günlük", "correspondence": "Yazışmalı"}
        for g in games:
            we = f" ({g['white_elo']})" if g["white_elo"] else ""
            be = f" ({g['black_elo']})" if g["black_elo"] else ""
            line1 = f"⚪ {g['white']}{we}   vs   ⚫ {g['black']}{be}     {g['result']}"
            line2 = f"{g['date']} · {speeds.get(g['speed'], g['speed'])}" + (f" · {g['opening']}" if g["opening"] else "")
            it = QListWidgetItem(f"{line1}\n{line2}")
            self.list.addItem(it)
        if games:
            self.list.setCurrentRow(0)

    def _error(self, msg):
        self.btn.setEnabled(True)
        self.msg.setText(f"Hata: {msg}")

    def choose(self):
        r = self.list.currentRow()
        if r < 0 or r >= len(self.games):
            return
        self.selected_pgn = self.games[r]["pgn"]
        self.accept()


# ---------------------------------------------------------------- widget içi analiz paneli
BAD_LABELS = ("inaccuracy", "mistake", "blunder")


class AnalysisPanel(QWidget):
    # piksel temada arkasında ahşap pano (objectName "page")
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.ctx = ctx
        self.worker = None
        self.fens, self.moves, self.sans, self.evals, self.labels = [chess.STARTING_FEN], [], [], [None], []
        self.headers = {}
        self.ply = 0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        lr = QHBoxLayout()
        lr.setSpacing(4)
        for text, fn in (("📋 PGN", self.load_pgn_dialog),
                         ("Lichess", lambda: self.fetch_dialog("lichess")),
                         ("Chess.com", lambda: self.fetch_dialog("chesscom"))):
            b = QPushButton()
            icons.set_text(b, text)
            b.clicked.connect(fn)
            lr.addWidget(b)
        lay.addLayout(lr)

        self.players = QLabel("Analiz için bir maç yükle.")
        self.players.setObjectName("muted")
        self.players.setWordWrap(True)
        lay.addWidget(self.players)
        self.progress = QProgressBar()
        self.progress.setFixedHeight(4)
        self.progress.hide()
        lay.addWidget(self.progress)

        self.board = ctx.make_board()
        self.board.align_left = True
        self.board.setMinimumSize(220, 220)
        self.bar = EvalBar()
        self.bar.setFixedWidth(18)
        self.bar.board_ref = self.board
        bl = QHBoxLayout()
        bl.setSpacing(4)
        bl.addWidget(self.bar)
        bl.addWidget(self.board, 1)
        lay.addLayout(bl, 1)

        self.graph = EvalGraph()
        self.graph.setFixedHeight(46)
        self.graph.ply_clicked.connect(self.go)
        lay.addWidget(self.graph)

        self.comment = QLabel("")
        self.comment.setWordWrap(True)
        self.comment.setTextFormat(Qt.RichText)
        self.comment.setObjectName("comment")
        self.comment.setMinimumHeight(62)
        self.comment.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lay.addWidget(self.comment)

        self.summary = QLabel("")
        self.summary.setTextFormat(Qt.RichText)
        self.summary.setStyleSheet("font-size: 11px;")
        lay.addWidget(self.summary)

        nav = QHBoxLayout()
        nav.setSpacing(3)
        for text, fn, tip in (("⏮", lambda: self.go(0), "Başa (Home)"),
                              ("◀", lambda: self.go(self.ply - 1), "Geri (←)"),
                              ("▶", lambda: self.go(self.ply + 1), "İleri (→)"),
                              ("⏭", lambda: self.go(len(self.moves)), "Sona (End)"),
                              ("✘◀", lambda: self.jump_mistake(-1), "Önceki hata"),
                              ("▶✘", lambda: self.jump_mistake(1), "Sonraki hata"),
                              ("⇅", self._flip, "Tahtayı çevir (F)")):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.setObjectName("nav")
            b.setFixedHeight(32)  # yedek yazı tipine düşen simgeler (⇅) düğmeyi uzatmasın
            b.clicked.connect(fn)
            nav.addWidget(b)
        lay.addLayout(nav)

        for key, fn in ((Qt.Key_Left, lambda: self.go(self.ply - 1)),
                        (Qt.Key_Right, lambda: self.go(self.ply + 1)),
                        (Qt.Key_Home, lambda: self.go(0)),
                        (Qt.Key_End, lambda: self.go(len(self.moves))),
                        (Qt.Key_F, self._flip)):
            sc = QShortcut(QKeySequence(key), self)
            sc.setContext(Qt.WidgetWithChildrenShortcut)
            sc.activated.connect(fn)
        self.setFocusPolicy(Qt.StrongFocus)
        self.go(0)

    # ---------- yükleme ----------
    def load_pgn_dialog(self):
        d = PgnDialog(self)
        if d.exec():
            self.load_pgn(d.pgn())

    def fetch_dialog(self, source):
        d = FetchDialog(self.ctx, source, self)
        if d.exec() and d.selected_pgn:
            self.load_pgn(d.selected_pgn, me=d.username)

    def load_pgn(self, text, me=None):
        game = chess.pgn.read_game(io.StringIO(text))
        if game is None or (not list(game.mainline_moves()) and not game.errors):
            QMessageBox.warning(self, "PGN okunamadı", "Bu metinde geçerli bir maç bulunamadı.")
            return
        if game.errors:
            QMessageBox.warning(self, "PGN hatası", f"PGN okunurken hata: {game.errors[0]}")
            return
        self._stop_worker()
        b = game.board()
        self.fens, self.moves, self.sans = [b.fen()], [], []
        for m in game.mainline_moves():
            self.sans.append(b.san(m))
            b.push(m)
            self.moves.append(m)
            self.fens.append(b.fen())
        self.evals = [None] * len(self.fens)
        self.labels = [None] * len(self.moves)
        self.headers = h = dict(game.headers)

        we = f" ({h['WhiteElo']})" if h.get("WhiteElo", "?") not in ("?", "") else ""
        be = f" ({h['BlackElo']})" if h.get("BlackElo", "?") not in ("?", "") else ""
        self.players.setText(f"⚪ {h.get('White', '?')}{we}  –  ⚫ {h.get('Black', '?')}{be}   "
                             f"<b>{h.get('Result', '*')}</b>")
        orient = chess.WHITE
        if me and h.get("Black", "").lower() == me.lower():
            orient = chess.BLACK
        self.board.set_orientation(orient)
        self.bar.white_bottom = orient == chess.WHITE

        self._update_summary()
        self.ply = 0
        self.go(0)
        self.setFocus()

        self.progress.setRange(0, len(self.fens))
        self.progress.setValue(0)
        self.progress.show()
        self.worker = AnalysisWorker(list(self.fens), self.ctx.analysis_seconds, self)
        self.worker.position_done.connect(self._on_eval)
        self.worker.failed.connect(lambda m: QMessageBox.warning(self, "Analiz", m))
        self.worker.finished.connect(self.progress.hide)
        self.worker.start()

    def _stop_worker(self):
        if self.worker and self.worker.isRunning():
            self.worker.blockSignals(True)
            self.worker.stop()
            self.worker.wait(5000)
        self.worker = None

    def shutdown(self):
        self._stop_worker()

    # ---------- analiz sonuçları ----------
    def _on_eval(self, i, res):
        if i >= len(self.evals):
            return
        self.evals[i] = res
        self.progress.setValue(i + 1)
        for m in (i - 1, i):
            if 0 <= m < len(self.moves) and self.evals[m] and self.evals[m + 1]:
                mover_white = chess.Board(self.fens[m]).turn == chess.WHITE
                self.labels[m] = classify(self.evals[m]["cp"], self.evals[m + 1]["cp"], mover_white,
                                          self.moves[m].uci(), self.evals[m]["best"])
        self._update_summary()
        if i in (self.ply, self.ply - 1):
            self.go(self.ply)
        else:
            self.graph.set_data(self.evals, self.labels, self.ply)

    def _update_summary(self):
        if not self.moves:
            self.summary.setText("")
            return
        white_first = chess.Board(self.fens[0]).turn == chess.WHITE
        parts = []
        for side, icon in ((chess.WHITE, "⚪"), (chess.BLACK, "⚫")):
            labs = [self.labels[m] for m in range(len(self.moves))
                    if (m % 2 == 0) == (white_first == (side == chess.WHITE)) and self.labels[m]]
            acc = f"%{sum(l[2] for l in labs) / len(labs):.0f}" if labs else "…"
            counts = []
            for k in BAD_LABELS:
                n = sum(1 for l in labs if l[0] == k)
                color = LABELS[k][2] if n else "#8f8c89"
                counts.append(f"<span style='color:{color}'>{n}{LABELS[k][1]}</span>")
            parts.append(f"{icon} isabet <b>{acc}</b> &nbsp;{' '.join(counts)}")
        self.summary.setText(" &nbsp;│&nbsp; ".join(parts))

    # ---------- gezinme ----------
    def _flip(self):
        self.board.flip()
        self.bar.white_bottom = self.board.orientation == chess.WHITE
        self.bar.update()

    def jump_mistake(self, direction):
        m = self.ply - 1 + direction
        while 0 <= m < len(self.moves):
            lab = self.labels[m]
            if lab and lab[0] in BAD_LABELS:
                self.go(m + 1)
                return
            m += direction

    def go(self, ply):
        ply = max(0, min(len(self.moves), ply))
        if ply == self.ply + 1:
            self.ctx.sound.play_move(chess.Board(self.fens[ply - 1]), self.moves[ply - 1])
        elif ply == self.ply - 1:
            self.ctx.sound.play("move")
        self.ply = ply
        b = chess.Board(self.fens[ply])
        last = self.moves[ply - 1] if ply else None
        self.board.set_position(b, last)
        res = self.evals[ply]
        self.bar.set_eval(res, b)
        self.graph.set_data(self.evals, self.labels, ply)

        arrows, marks = [], {}
        if res and res.get("best"):
            bm = chess.Move.from_uci(res["best"])
            arrows.append((bm.from_square, bm.to_square, "#3692e7"))
        lines = []
        if ply:
            m = ply - 1
            prev = chess.Board(self.fens[m])
            no = f"{prev.fullmove_number}{'.' if prev.turn == chess.WHITE else '...'}"
            lab = self.labels[m]
            head = f"<b>{no} {self.sans[m]}</b>"
            if lab:
                name, sym, color = LABELS[lab[0]]
                if color:
                    c = QColor(color)
                    c.setAlpha(120)
                    marks[last.to_square] = c
                head += f" — <span style='color:{color or '#bbb'}'>{name}</span>"
                best = self.evals[m]["best"]
                if lab[0] in BAD_LABELS and best:
                    head += f" · en iyisi <b>{prev.san(chess.Move.from_uci(best))}</b>"
            lines.append(head)
        elif self.moves:
            lines.append("<b>Başlangıç pozisyonu</b>")
        if res:
            line = f"Değerlendirme <b>{eval_text(res, b)}</b>"
            if res.get("pv"):
                tmp = b.copy()
                sans = []
                for u in res["pv"][:5]:
                    mv = chess.Move.from_uci(u)
                    if mv not in tmp.legal_moves:
                        break
                    sans.append(tmp.san(mv))
                    tmp.push(mv)
                line += f" <span style='color:#8f8c89'>· {' '.join(sans)}</span>"
            lines.append(line)
        elif self.moves:
            lines.append("<span style='color:#8f8c89'>Analiz ediliyor…</span>")
        else:
            lines.append("<span style='color:#8f8c89'>PGN yapıştır ya da kullanıcı adınla son maçlarını getir.</span>")
        self.comment.setText("<br>".join(lines))
        self.board.set_arrows(arrows)
        self.board.set_marks(marks)
