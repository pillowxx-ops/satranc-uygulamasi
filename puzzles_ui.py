import datetime as dt

import chess
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import icons
from puzzle_themes import THEMES, theme_name

GOOD = QColor(98, 153, 36, 140)
BAD = QColor(204, 51, 51, 150)
HINT = QColor(53, 146, 231, 130)
COLOR_TR = {chess.WHITE: "Beyaz", chess.BLACK: "Siyah"}


class PuzzlePlayer(QWidget):
    """Tahta + kontroller. Bir bulmacayı yükler ve oynatır."""
    result_known = Signal(bool)   # ilk kez belli olduğunda: hatasız çözüldü mü
    finished = Signal(bool)       # bulmaca bitti (hatasız mı)

    def __init__(self, ctx, parent=None, compact=False):
        super().__init__(parent)
        self.ctx = ctx
        self.compact = compact
        self.puzzle = None
        self.board = ctx.make_board()
        self.board.move_attempted.connect(self._on_move)

        self.header = QVBoxLayout()
        self.status = QLabel("")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        self.info = QLabel("")
        self.info.setObjectName("muted")
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.RichText)
        self.info.setOpenExternalLinks(True)

        self.btn_hint = QPushButton()
        icons.set_text(self.btn_hint, "💡 İpucu")
        self.btn_solution = QPushButton("Çözümü göster")
        self.btn_hint.clicked.connect(self.hint)
        self.btn_solution.clicked.connect(self.show_solution)
        row = QHBoxLayout()
        row.addWidget(self.btn_hint)
        row.addWidget(self.btn_solution)
        self.extra = QVBoxLayout()

        if compact:  # mini widget düzeni: her şey alt alta
            icons.set_text(self.btn_solution, "👁 Çözüm")
            self.info.setObjectName("small")
            lay = QVBoxLayout(self)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(8)
            lay.addLayout(self.header)
            self.board.setMinimumSize(240, 240)
            lay.addWidget(self.board, 1)
            lay.addWidget(self.status)
            lay.addWidget(self.info)
            row.addLayout(self.extra)
            lay.addLayout(row)
            return

        side = QFrame()
        side.setObjectName("panel")
        side.setFixedWidth(360)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(18, 18, 18, 18)
        sl.setSpacing(12)
        sl.addLayout(self.header)
        sl.addWidget(self.status)
        sl.addLayout(row)
        sl.addLayout(self.extra)
        sl.addStretch(1)
        sl.addWidget(self.info)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(16)
        lay.addWidget(self.board, 1)
        lay.addWidget(side)

    # ---------- akış ----------
    def load(self, puzzle, show_themes=False):
        self.gen = getattr(self, "gen", 0) + 1
        self.puzzle = puzzle
        self.show_themes = show_themes
        self.b = chess.Board(puzzle["fen"])
        self.sol = [chess.Move.from_uci(m) for m in puzzle["moves"].split()]
        self.idx = 0
        self.failed = False
        self.done = False
        self.reported = False
        self.used_solution = False   # çözüm gösterildiyse seriye sayılmaz
        self.mistakes = 0
        self.hint_level = 0
        self.player = not self.b.turn
        self.board.set_orientation(self.player)
        self.board.interactive = False
        self.board.set_marks({})
        self.board.set_arrows([])
        self.board.set_position(self.b)
        self.btn_hint.setEnabled(True)
        self.btn_solution.setEnabled(True)
        self._set_status("Rakip hamle yapıyor…")
        self._update_info()
        self._later(700, self._opponent_move)

    def show_finished(self, puzzle, solved):
        """Daha önce bitirilmiş bulmacayı çözülmüş hâliyle göster."""
        self.load(puzzle, show_themes=True)
        self.done = True
        for m in self.sol:
            self.b.push(m)
        self.board.set_position(self.b, self.sol[-1])
        self.board.interactive = False
        self.btn_hint.setEnabled(False)
        self.btn_solution.setEnabled(False)
        self._set_status("✅ Bugünün bulmacasını çözdün!" if solved else "❌ Bugünün bulmacası hatayla bitti.",
                         solved)
        self._update_info(reveal=True)

    def _opponent_move(self):
        if self.done or self.idx >= len(self.sol) or self.puzzle is None:
            return
        m = self.sol[self.idx]
        self.ctx.sound.play_move(self.b, m)
        self.b.push(m)
        self.idx += 1
        self.board.set_position(self.b, m)
        self.board.movable_color = self.player
        self.board.interactive = True
        self.hint_level = 0
        self._set_status(f"{COLOR_TR[self.player]} oynar — en iyi hamleyi bul." if self.compact else
                         f"Sıra sende — {COLOR_TR[self.player]} için en iyi hamleyi bul.")

    def _on_move(self, move):
        if self.done:
            return
        expected = self.sol[self.idx]
        test = self.b.copy()
        test.push(move)
        if move == expected or test.is_checkmate():
            self.ctx.sound.play_move(self.b, move)
            self.b.push(move)
            self.idx += 1
            self.board.set_arrows([])
            self.board.set_position(self.b, move)
            self.board.set_marks({move.to_square: GOOD})
            if self.idx >= len(self.sol) or test.is_checkmate():
                self._finish()
            else:
                self.board.interactive = False
                self._set_status("✔ Doğru! Devam…", True)
                self._later(500, self._opponent_move)
        else:
            self._report(False)
            self.failed = True
            self.mistakes += 1
            self.board.interactive = False
            self.board.set_position(test, move)
            self.board.set_marks({move.to_square: BAD})
            self.ctx.sound.play("wrong")
            self._set_status("✘ Yanlış hamle. Tekrar dene.", False)
            self._later(800, self._undo_wrong)

    def _undo_wrong(self):
        if self.done:
            return
        last = self.sol[self.idx - 1] if self.idx else None
        self.board.set_position(self.b, last)
        self.board.set_marks({})
        self.board.interactive = True

    def _finish(self):
        self.done = True
        self.board.interactive = False
        self.btn_hint.setEnabled(False)
        self.btn_solution.setEnabled(False)
        self._report(not self.failed)
        if self.failed:
            self._set_status("Bulmaca bitti — ama hatayla. Bir dahakine!", False)
        else:
            self._set_status("🎉 Tebrikler, hatasız çözdün!", True)
        self._update_info(reveal=True)
        self.sound_handled = False   # dinleyici kendi sesini çalacaksa True yapar
        self.finished.emit(not self.failed)
        if not self.failed and not self.sound_handled:
            self._later(150, lambda: self.ctx.sound.play("solved"))

    def _report(self, ok):
        if not self.reported:
            self.reported = True
            self.result_known.emit(ok)

    def hint(self):
        if self.done or not self.board.interactive:
            return
        m = self.sol[self.idx]
        self.hint_level += 1
        if self.hint_level == 1:
            self.board.set_marks({m.from_square: HINT})
            self._set_status("İpucu: işaretli taşı oynat.")
        else:
            self.board.set_arrows([(m.from_square, m.to_square, self.ctx.theme.arrow)])
            self._set_status("İpucu: oktaki hamleyi oyna.")

    def show_solution(self):
        if self.done:
            return
        self._report(False)
        self.failed = True
        self.used_solution = True
        self.board.interactive = False
        self.btn_hint.setEnabled(False)
        self.btn_solution.setEnabled(False)
        self._set_status("Çözüm gösteriliyor…")
        self._step_solution()

    def _step_solution(self):
        if self.idx >= len(self.sol):
            self._finish()
            return
        m = self.sol[self.idx]
        self.ctx.sound.play_move(self.b, m)
        self.b.push(m)
        self.idx += 1
        self.board.set_arrows([])
        self.board.set_position(self.b, m)
        self._later(800, self._step_solution)

    # ---------- yardımcılar ----------
    def _later(self, ms, fn):
        gen = self.gen
        QTimer.singleShot(ms, lambda: fn() if gen == self.gen else None)

    def _set_status(self, text, ok=None):
        self.status.setText(icons.rich(text))
        self.status.setObjectName({True: "statusOk", False: "statusBad"}.get(ok, "status"))
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _update_info(self, reveal=False):
        p = self.puzzle
        link_color = self.ctx.theme.accent_light
        if self.compact:
            line = f"Puan <b>{p['rating']}</b>"
            if reveal:
                names = [theme_name(t) for t in p["themes"].split()
                         if t in THEMES and t not in ("middlegame", "endgame", "opening")][:3]
                if names:
                    line += " · " + ", ".join(names)
                if p.get("url"):
                    line += f' · <a href="{p["url"]}" style="color:{link_color}; text-decoration:none">maç ↗</a>'
            self.info.setText(line)
            return
        parts = [f"Bulmaca puanı: <b>{p['rating']}</b>"]
        if reveal:
            names = [theme_name(t) for t in p["themes"].split() if t in THEMES]
            if names:
                parts.append("Temalar: " + ", ".join(names))
            if p.get("url"):
                parts.append(f'<a href="{p["url"]}" style="color:{link_color}">Bulmacanın geldiği maç</a>')
        self.info.setText("<br>".join(parts))

