import math

import chess
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QMenu, QSizePolicy, QWidget

from paths import PIECES

CODES = {chess.PAWN: "P", chess.KNIGHT: "N", chess.BISHOP: "B",
         chess.ROOK: "R", chess.QUEEN: "Q", chess.KING: "K"}
PROMO_NAMES = [(chess.QUEEN, "Vezir"), (chess.KNIGHT, "At"), (chess.ROOK, "Kale"), (chess.BISHOP, "Fil")]


def qcolor(s, alpha=None):
    if s.startswith("rgba"):
        r, g, b, a = [x.strip() for x in s[5:-1].split(",")]
        c = QColor(int(r), int(g), int(b))
        c.setAlphaF(float(a))
    else:
        c = QColor(s)
    if alpha is not None:
        c.setAlphaF(alpha)
    return c


class BoardWidget(QWidget):
    """Satranç tahtası. Yasal bir hamle denendiğinde `move_attempted` yayar;
    hamleyi tahtaya uygulamak sahibinin işidir (set_position ile)."""
    move_attempted = Signal(object)

    def __init__(self, theme, parent=None):
        super().__init__(parent)
        self.theme = theme
        self.board = chess.Board()
        self.orientation = chess.WHITE
        self.interactive = False
        self.movable_color = None
        self.last_move = None
        self.arrows = []          # (from, to, renk)
        self.marks = {}           # kare -> renk
        self.show_coords = True
        self._renderers = {}
        self._selected = None
        self._drag_from = None
        self._drag_pos = None
        self.setMouseTracking(True)
        self.setMinimumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._load_pieces()

    # ---------- dışarıdan kullanım ----------
    def set_theme(self, theme):
        self.theme = theme
        self._load_pieces()
        self.update()

    def set_position(self, board, last_move=None):
        self.board = board.copy(stack=False)
        self.last_move = last_move
        self._selected = None
        self._drag_from = None
        self.update()

    def set_orientation(self, color):
        self.orientation = color
        self.update()

    def flip(self):
        self.set_orientation(not self.orientation)

    def set_arrows(self, arrows):
        self.arrows = list(arrows)
        self.update()

    def set_marks(self, marks):
        self.marks = dict(marks)
        self.update()

    # ---------- geometri ----------
    align_left = False
    radius = 7

    def board_rect(self):
        ox, oy, sq = self._geom()
        return QRectF(ox, oy, sq * 8, sq * 8)

    PIXEL_SCALE = 0.86  # piksel temada tahta biraz küçük: çevresinde ahşap çerçeve ve manzara görünsün

    def _frame_w(self, side):
        return max(6, int(side * 0.035) // 2 * 2)

    def _geom(self):
        side = min(self.width(), self.height())
        if self.theme.pixel:
            fw = self._frame_w(side)
            sq = int(min(side * self.PIXEL_SCALE, side - 2 * fw) // 8)  # tam sayı kare: piksel desen keskin kalsın
            inner = sq * 8
            ox = fw if self.align_left else round((self.width() - inner) / 2)
            return ox, round((self.height() - inner) / 2), sq
        sq = side / 8
        ox = 0 if self.align_left else (self.width() - side) / 2
        return ox, (self.height() - side) / 2, sq

    def _square_rect(self, square):
        ox, oy, sq = self._geom()
        f, r = chess.square_file(square), chess.square_rank(square)
        col, row = (f, 7 - r) if self.orientation == chess.WHITE else (7 - f, r)
        return QRectF(ox + col * sq, oy + row * sq, sq, sq)

    def _square_at(self, pos):
        ox, oy, sq = self._geom()
        col, row = int((pos.x() - ox) // sq), int((pos.y() - oy) // sq)
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        if self.orientation == chess.WHITE:
            return chess.square(col, 7 - row)
        return chess.square(7 - col, row)

    def _load_pieces(self):
        self._renderers = {}
        self._grounded = {}
        folder = PIECES / self.theme.piece_set
        for color, c in ((chess.WHITE, "w"), (chess.BLACK, "b")):
            for pt, code in CODES.items():
                path = folder / f"{c}{code}.svg"
                if path.exists():
                    self._renderers[(color, pt)] = QSvgRenderer(str(path))

    # ---------- çizim ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = self.theme
        ox, oy, sq = self._geom()
        light, dark = QColor(t.light), QColor(t.dark)
        last = {self.last_move.from_square, self.last_move.to_square} if self.last_move else set()
        if self.radius and not t.pixel:
            clip = QPainterPath()
            clip.addRoundedRect(self.board_rect(), self.radius, self.radius)
            p.setClipPath(clip)

        for s in chess.SQUARES:
            rect = self._square_rect(s)
            is_light = (chess.square_file(s) + chess.square_rank(s)) % 2 == 1
            color = light if is_light else dark
            if s in last:
                color = QColor(t.last_light if is_light else t.last_dark)
            p.fillRect(rect, color)
            if t.pixel:
                self._wood_grain(p, s, rect, is_light, sq)
            if s == self._selected:
                p.fillRect(rect, qcolor(t.select))
            if s in self.marks:
                p.fillRect(rect, self.marks[s])

        # şah çekildiyse kırmızı parlama
        if self.board.is_check():
            k = self.board.king(self.board.turn)
            if k is not None:
                rect = self._square_rect(k)
                g = QRadialGradient(rect.center(), sq * 0.6)
                g.setColorAt(0, QColor(255, 0, 0, 230))
                g.setColorAt(0.5, QColor(231, 0, 0, 120))
                g.setColorAt(1, QColor(169, 0, 0, 0))
                p.fillRect(rect, QBrush(g))

        if t.pixel:
            self._wood_frame(p, ox, oy, sq)
        if self.show_coords:
            self._draw_coords(p, ox, oy, sq, light, dark)

        # taşlar
        for s, piece in self.board.piece_map().items():
            if s == self._drag_from and self._drag_pos is not None:
                continue
            self._draw_piece(p, piece, self._square_rect(s))

        # yasal hamle noktaları
        if self._selected is not None and self.interactive:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(20, 85, 30, 110))
            for m in self.board.legal_moves:
                if m.from_square != self._selected:
                    continue
                rect = self._square_rect(m.to_square)
                if self.board.piece_at(m.to_square) or self.board.is_en_passant(m):
                    path = QPainterPath()
                    path.addRect(rect)
                    path.addEllipse(rect.center(), sq * 0.5, sq * 0.5)
                    p.drawPath(path)
                else:
                    p.drawEllipse(rect.center(), sq * 0.15, sq * 0.15)

        for a, b, c in self.arrows:
            self._draw_arrow(p, a, b, c, sq)

        if self._drag_from is not None and self._drag_pos is not None:
            p.setClipping(False)
            piece = self.board.piece_at(self._drag_from)
            if piece:
                r = QRectF(0, 0, sq * 1.1, sq * 1.1)
                r.moveCenter(self._drag_pos)
                self._draw_piece(p, piece, r)
        p.end()

    def _draw_piece(self, p, piece, rect):
        if self.theme.piece_set == "tilki":  # elle çizilmiş piksel taşlar, keskin büyütme
            import pixel_pieces
            dpr = self.devicePixelRatioF()
            img = pixel_pieces.scaled(piece.color, piece.piece_type, rect.width() * 0.9, dpr)
            w = img.width() / dpr
            x = rect.x() + (rect.width() - w) / 2
            y = rect.y() + (rect.height() - w) / 2
            p.drawImage(QPointF(round(x), round(y)), img)
            return
        r = self._renderers.get((piece.color, piece.piece_type))
        if r and self.theme.piece_set == "pixel":  # 16x16 ızgara: tam katla keskin büyüt (eşit pikseller)
            dpr = self.devicePixelRatioF()
            key = ("px", piece.color, piece.piece_type, dpr, int(rect.width()))
            img = self._grounded.get(key)
            if img is None:
                small = QImage(16, 16, QImage.Format_ARGB32_Premultiplied)
                small.fill(Qt.transparent)
                qp = QPainter(small)
                r.render(qp, QRectF(0, 0, 16, 16))
                qp.end()
                k = max(1, round(rect.width() * dpr / 16))  # set ızgaranın ortasında küçük: kareyi doldursun
                img = small.scaled(16 * k, 16 * k, Qt.IgnoreAspectRatio, Qt.FastTransformation)
                img.setDevicePixelRatio(dpr)
                self._grounded[key] = img
            w = img.width() / dpr
            p.drawImage(QPointF(round(rect.x() + (rect.width() - w) / 2), round(rect.y() + (rect.height() - w) / 2)), img)
            return
        if r and self.theme.grounded:
            self._draw_grounded(p, piece, r, rect)
        elif r:
            r.render(p, rect)
        else:  # görseller henüz inmediyse unicode yedek
            p.setPen(QColor("white") if piece.color else QColor("black"))
            f = QFont("Segoe UI Symbol")
            f.setPixelSize(int(rect.height() * 0.8))
            p.setFont(f)
            p.drawText(rect, Qt.AlignCenter, piece.unicode_symbol())

    # Bazı setlerde taşların tabanı farklı yükseklikte (fil havada, piyon basık): her taşı
    # aynı tabana oturt ve altına yumuşak bir gölge koy.
    BASE = 0.90   # taşın tabanı karenin bu oranında
    HEIGHT = 0.80  # en uzun taşın (şah) yüksekliği

    def _grounded_image(self, piece, r, size):
        key = (piece.color, piece.piece_type, size)
        if key in self._grounded:
            return self._grounded[key]
        big = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
        big.fill(Qt.transparent)
        qp = QPainter(big)
        qp.setRenderHint(QPainter.Antialiasing)
        r.render(qp, QRectF(0, 0, size, size))
        qp.end()
        # görünür piksellerin sınırları
        top, bottom, left, right = size, -1, size, -1
        for y in range(size):
            row_any = False
            for x in range(0, size, 1):
                if big.pixelColor(x, y).alpha() > 60:
                    row_any = True
                    left, right = min(left, x), max(right, x)
            if row_any:
                top, bottom = min(top, y), max(bottom, y)
        info = (big, top, bottom, left, right) if bottom >= 0 else (big, 0, size - 1, 0, size - 1)
        self._grounded[key] = info
        return info

    def _set_scale(self, r, size):
        """Setin şahına göre ortak ölçek: şah karenin HEIGHT oranı kadar uzun olsun."""
        key = ("scale", size)
        if key not in self._grounded:
            king = self._renderers.get((chess.WHITE, chess.KING))
            if king is None:
                self._grounded[key] = 1.0
            else:
                _, top, bottom, _, _ = self._grounded_image(chess.Piece(chess.KING, chess.WHITE), king, size)
                self._grounded[key] = min(1.15, (self.HEIGHT * size) / max(1, bottom - top + 1))
        return self._grounded[key]

    def _draw_grounded(self, p, piece, r, rect):
        dpr = self.devicePixelRatioF()
        size = max(8, int(rect.width() * dpr))
        img, top, bottom, left, right = self._grounded_image(piece, r, size)
        k = self._set_scale(r, size) / dpr  # görüntü pikselinden mantıksal piksele
        cx = rect.x() + rect.width() / 2
        base_y = rect.y() + rect.height() * self.BASE
        w_piece = (right - left + 1) * k
        # gölge: taşın tabanında yassı, yumuşak bir elips
        g = QRadialGradient(0, 0, 1)
        g.setColorAt(0, QColor(0, 0, 0, 90))
        g.setColorAt(1, QColor(0, 0, 0, 0))
        p.save()
        p.translate(cx, base_y)
        p.scale(max(4.0, w_piece * 0.62), max(2.0, rect.height() * 0.07))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QPointF(0, 0), 1, 1)
        p.restore()
        # taş: görünür kısmın ortası cx'e, tabanı base_y'ye gelsin
        mid_x = (left + right + 1) / 2
        target = QRectF(cx - mid_x * k, base_y - (bottom + 1) * k, size * k, size * k)
        p.save()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(target, img)
        p.restore()

    # ---------- piksel ahşap (tilki teması) ----------
    def _wood_grain(self, p, s, rect, is_light, sq):
        """Karenin üstüne piksel ahşap damarları (tilkinin tabelasındaki gibi kısa koyu çizgiler)."""
        a = max(2, round(sq / 20))  # bir sanat pikseli
        n = int(sq // a)
        rnd = (s * 7919 + 17) & 0xFFFF
        grain = QColor(120, 70, 30, 38) if is_light else QColor(40, 20, 8, 55)
        hi = QColor(255, 255, 255, 30) if is_light else QColor(255, 220, 170, 22)
        for i in range(3 if is_light else 4):
            rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
            gx, gy = rnd % max(1, n - 5), (rnd >> 8) % max(1, n - 1)
            ln = 2 + (rnd >> 16) % 4
            p.fillRect(QRectF(rect.x() + gx * a, rect.y() + gy * a, ln * a, a), grain)
        p.fillRect(QRectF(rect.x(), rect.y(), rect.width(), a), hi)  # üst kenarda hafif ışık

    def _wood_frame(self, p, ox, oy, sq):
        """Tahtanın etrafında çivili ahşap tabela çerçevesi."""
        side = min(self.width(), self.height())
        fw = self._frame_w(side)
        a = max(2, fw // 4)
        inner = QRectF(ox, oy, sq * 8, sq * 8)
        outer = inner.adjusted(-fw, -fw, fw, fw)
        p.save()
        p.setClipping(False)
        p.setRenderHint(QPainter.Antialiasing, False)
        path = QPainterPath()
        path.addRect(outer)
        hole = QPainterPath()
        hole.addRect(inner)
        p.fillPath(path.subtracted(hole), QColor("#7E4E27"))
        # üst ve sol kenarlarda ışık, alt ve sağda gölge
        p.fillRect(QRectF(outer.x(), outer.y(), outer.width(), a), QColor("#94602F"))
        p.fillRect(QRectF(outer.x(), outer.y(), a, outer.height()), QColor("#94602F"))
        p.fillRect(QRectF(outer.x(), outer.bottom() - a, outer.width(), a), QColor("#663D1D"))
        p.fillRect(QRectF(outer.right() - a, outer.y(), a, outer.height()), QColor("#663D1D"))
        # damarlar
        rnd = 3
        for i in range(int(outer.width() // (a * 6))):
            rnd = (rnd * 1103515245 + 12345) & 0x7FFFFFFF
            ln = (2 + rnd % 4) * a
            x = outer.x() + a * 2 + (rnd >> 4) % max(1, int(outer.width() - ln - 4 * a))
            y = outer.y() + a * (1 + (rnd >> 12) % max(1, fw // a - 2)) if i % 2 else outer.bottom() - fw + a * (1 + (rnd >> 12) % max(1, fw // a - 2))
            p.fillRect(QRectF(x, y, ln, a), QColor("#663D1D"))
        # koyu dış ve iç çizgi
        edge = QColor("#1A1410")
        for r in (outer, inner.adjusted(-a, -a, a, a)):
            p.fillRect(QRectF(r.x(), r.y(), r.width(), a), edge)
            p.fillRect(QRectF(r.x(), r.bottom() - a, r.width(), a), edge)
            p.fillRect(QRectF(r.x(), r.y(), a, r.height()), edge)
            p.fillRect(QRectF(r.right() - a, r.y(), a, r.height()), edge)
        # köşelerde çiviler
        nail = QColor("#D9C39A")
        c = fw / 2 - a / 2
        for nx, ny in ((outer.x() + c, outer.y() + c), (outer.right() - c - a, outer.y() + c),
                       (outer.x() + c, outer.bottom() - c - a), (outer.right() - c - a, outer.bottom() - c - a)):
            p.fillRect(QRectF(nx, ny, a, a), nail)
        p.restore()

    def _draw_coords(self, p, ox, oy, sq, light, dark):
        f = QFont(self.theme.font)
        f.setPixelSize(max(9, int(sq * 0.17)))
        f.setBold(True)
        p.setFont(f)
        pad = sq * 0.06
        for i in range(8):
            # alt sıradaki harfler
            file_idx = i if self.orientation == chess.WHITE else 7 - i
            s = chess.square(file_idx, 0 if self.orientation == chess.WHITE else 7)
            rect = self._square_rect(s)
            is_light = (chess.square_file(s) + chess.square_rank(s)) % 2 == 1
            p.setPen(dark if is_light else light)
            p.drawText(rect.adjusted(pad, pad, -pad, -pad), Qt.AlignRight | Qt.AlignBottom, "abcdefgh"[file_idx])
            # sol sütundaki rakamlar
            rank_idx = i
            s = chess.square(0 if self.orientation == chess.WHITE else 7, rank_idx)
            rect = self._square_rect(s)
            is_light = (chess.square_file(s) + chess.square_rank(s)) % 2 == 1
            p.setPen(dark if is_light else light)
            p.drawText(rect.adjusted(pad, pad, -pad, -pad), Qt.AlignLeft | Qt.AlignTop, str(rank_idx + 1))

    def _draw_arrow(self, p, a, b, color, sq):
        ca, cb = self._square_rect(a).center(), self._square_rect(b).center()
        dx, dy = cb.x() - ca.x(), cb.y() - ca.y()
        length = math.hypot(dx, dy)
        if length == 0:
            return
        ux, uy = dx / length, dy / length
        head_len, head_w, shaft_w = sq * 0.45, sq * 0.38, sq * 0.16
        tip = QPointF(cb.x() - ux * sq * 0.15, cb.y() - uy * sq * 0.15)
        start = QPointF(ca.x() + ux * sq * 0.25, ca.y() + uy * sq * 0.25)
        base = QPointF(tip.x() - ux * head_len, tip.y() - uy * head_len)
        nx, ny = -uy, ux
        c = QColor(color)
        c.setAlphaF(0.8)
        p.setPen(QPen(c, shaft_w, Qt.SolidLine, Qt.FlatCap))
        p.drawLine(start, base)
        path = QPainterPath(tip)
        path.lineTo(base.x() + nx * head_w / 2, base.y() + ny * head_w / 2)
        path.lineTo(base.x() - nx * head_w / 2, base.y() - ny * head_w / 2)
        path.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawPath(path)

    # ---------- fare ----------
    def _can_move(self, color):
        side = self.movable_color if self.movable_color is not None else self.board.turn
        return self.interactive and color == side and self.board.turn == side

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton or not self.interactive:
            return
        s = self._square_at(e.position())
        if s is None:
            return
        piece = self.board.piece_at(s)
        if self._selected is not None and s != self._selected and not (piece and self._can_move(piece.color)):
            self._try_move(self._selected, s)
            return
        if piece and self._can_move(piece.color):
            self._selected = s
            self._drag_from = s
            self._drag_pos = e.position()
        else:
            self._selected = None
        self.update()

    def mouseMoveEvent(self, e):
        if self._drag_from is not None:
            self._drag_pos = e.position()
            self.update()

    def mouseReleaseEvent(self, e):
        if self._drag_from is None:
            return
        frm = self._drag_from
        self._drag_from = None
        self._drag_pos = None
        s = self._square_at(e.position())
        if s is not None and s != frm:
            self._try_move(frm, s)
        self.update()

    def _try_move(self, frm, to):
        cands = [m for m in self.board.legal_moves if m.from_square == frm and m.to_square == to]
        self._selected = None
        self.update()
        if not cands:
            return
        move = cands[0]
        if len(cands) > 1 or move.promotion:
            menu = QMenu(self)
            for pt, name in PROMO_NAMES:
                menu.addAction(name).setData(pt)
            from PySide6.QtGui import QCursor
            act = menu.exec(QCursor.pos())
            if not act:
                return
            move = chess.Move(frm, to, promotion=act.data())
        self.move_attempted.emit(move)
