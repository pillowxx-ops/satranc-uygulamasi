"""Stockfish ile maç analizi ve hamle sınıflandırma."""
import math
import os
import subprocess

import chess
import chess.engine
from PySide6.QtCore import QThread, Signal

from paths import stockfish_path

MATE_CP = 100000

LABELS = {
    "best": ("En iyi hamle", "", "#5c8bb0"),
    "good": ("İyi", "", None),
    "inaccuracy": ("Yanlışlık", "?!", "#e6b800"),
    "mistake": ("Hata", "?", "#e68a00"),
    "blunder": ("Gaf", "??", "#d93b3b"),
}


def win_pct(cp):
    """Beyazın kazanma ihtimali (%) — Lichess formülü."""
    cp = max(-1000, min(1000, cp))
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def classify(before_cp, after_cp, mover_white, played, best):
    """Hamleden önceki ve sonraki değerlendirmeye (beyaz açısından cp) göre etiket."""
    wb, wa = win_pct(before_cp), win_pct(after_cp)
    if not mover_white:
        wb, wa = 100 - wb, 100 - wa
    loss = max(0.0, wb - wa)
    if best and played == best:
        label = "best"
    elif loss >= 30:
        label = "blunder"
    elif loss >= 20:
        label = "mistake"
    elif loss >= 10:
        label = "inaccuracy"
    else:
        label = "good"
    accuracy = max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * loss) - 3.1669))
    return label, loss, accuracy


def eval_text(res, board=None):
    if res is None:
        return "…"
    if board is not None and board.is_checkmate():
        return "0-1" if board.turn == chess.WHITE else "1-0"
    if res.get("mate") is not None and res["mate"] != 0:
        return f"{'' if res['mate'] > 0 else '-'}M{abs(res['mate'])}"
    cp = res["cp"]
    return f"{cp / 100:+.1f}"


class AnalysisWorker(QThread):
    """Verilen FEN listesindeki her pozisyonu sırayla analiz eder."""
    position_done = Signal(int, object)
    failed = Signal(str)

    def __init__(self, fens, seconds=0.3, parent=None):
        super().__init__(parent)
        self.fens = fens
        self.seconds = seconds
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        path = stockfish_path()
        if not path:
            self.failed.emit("Stockfish bulunamadı. Önce kurulumu çalıştırın: setup_data.py")
            return
        eng = None
        try:
            eng = chess.engine.SimpleEngine.popen_uci(
                str(path), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            eng.configure({"Threads": max(1, (os.cpu_count() or 2) - 1), "Hash": 128})
            for i, fen in enumerate(self.fens):
                if self._stop:
                    break
                b = chess.Board(fen)
                if b.is_checkmate():
                    cp = -MATE_CP if b.turn == chess.WHITE else MATE_CP
                    res = {"cp": cp, "mate": 0, "best": None, "pv": []}
                elif b.is_game_over():
                    res = {"cp": 0, "mate": None, "best": None, "pv": []}
                else:
                    info = eng.analyse(b, chess.engine.Limit(time=self.seconds))
                    sc = info["score"].white()
                    pv = info.get("pv", [])
                    res = {"cp": sc.score(mate_score=MATE_CP), "mate": sc.mate(),
                           "best": pv[0].uci() if pv else None,
                           "pv": [m.uci() for m in pv[:10]]}
                self.position_done.emit(i, res)
        except Exception as e:
            self.failed.emit(f"Motor hatası: {e}")
        finally:
            if eng:
                try:
                    eng.quit()
                except Exception:
                    pass


class Task(QThread):
    """Bir fonksiyonu arka planda çalıştırır (ağ istekleri vb.)."""
    done = Signal(object)
    error = Signal(str)

    def __init__(self, fn, *args, parent=None):
        super().__init__(parent)
        self.fn, self.args = fn, args

    def run(self):
        try:
            self.done.emit(self.fn(*self.args))
        except Exception as e:
            self.error.emit(str(e))
