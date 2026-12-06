"""Bulmaca veritabanı (salt okunur) ve kullanıcı verileri (ilerleme, istatistik, ayarlar)."""
import datetime as dt
import random
import sqlite3

from paths import DATA, PUZZLE_DB, USER_DB
from puzzle_themes import MAX_LEVEL, PER_LEVEL, level_center

USER_SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS daily(day TEXT PRIMARY KEY, puzzle_id TEXT, result INTEGER);
CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY AUTOINCREMENT, puzzle_id TEXT,
    mode TEXT, theme TEXT, solved INTEGER, ts TEXT);
CREATE TABLE IF NOT EXISTS theme_progress(theme TEXT PRIMARY KEY, level INTEGER, solved INTEGER);
CREATE TABLE IF NOT EXISTS activity(day TEXT PRIMARY KEY, solved INTEGER);
"""

PUZZLE_COLS = "id, fen, moves, rating, popularity, plays, themes, url"


def _row_to_puzzle(row):
    if not row:
        return None
    keys = ["id", "fen", "moves", "rating", "popularity", "plays", "themes", "url"]
    return dict(zip(keys, row))


class Store:
    def __init__(self):
        DATA.mkdir(exist_ok=True)
        self.u = sqlite3.connect(USER_DB)
        self.u.executescript(USER_SCHEMA)
        self.pz = None
        self.reload_puzzles()

    def reload_puzzles(self):
        if self.pz is None and PUZZLE_DB.exists():
            self.pz = sqlite3.connect(f"file:{PUZZLE_DB.as_posix()}?mode=ro", uri=True)
        return self.pz is not None

    @property
    def has_puzzles(self):
        return self.reload_puzzles()

    # ---------- ayarlar ----------
    def get(self, key, default=None):
        r = self.u.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r[0] if r else default

    def set(self, key, value):
        self.u.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, str(value)))
        self.u.commit()

    # ---------- bulmacalar ----------
    def puzzle(self, pid):
        return _row_to_puzzle(self.pz.execute(
            f"SELECT {PUZZLE_COLS} FROM puzzles WHERE id=?", (pid,)).fetchone())

    def record_attempt(self, pid, mode, theme, solved):
        self.u.execute("INSERT INTO attempts(puzzle_id, mode, theme, solved, ts) VALUES (?,?,?,?,?)",
                       (pid, mode, theme, int(solved), dt.datetime.now().isoformat(timespec="seconds")))
        self.u.commit()

    # ---------- günlük ----------
    def daily(self, day: dt.date):
        """Günün bulmacası ve sonucu (None = henüz bitmedi, 1 = çözüldü, 0 = hatalı)."""
        key = day.isoformat()
        r = self.u.execute("SELECT puzzle_id, result FROM daily WHERE day=?", (key,)).fetchone()
        if r:
            return self.puzzle(r[0]), r[1]
        rng = random.Random(day.toordinal() * 7919)
        where = "rating BETWEEN 1000 AND 1900 AND popularity >= 90"
        n = self.pz.execute(f"SELECT COUNT(*) FROM puzzles WHERE {where}").fetchone()[0]
        if n == 0:
            where = "1=1"
            n = self.pz.execute("SELECT COUNT(*) FROM puzzles").fetchone()[0]
        row = self.pz.execute(f"SELECT {PUZZLE_COLS} FROM puzzles WHERE {where} "
                              f"ORDER BY rowid LIMIT 1 OFFSET ?", (rng.randrange(n),)).fetchone()
        p = _row_to_puzzle(row)
        self.u.execute("INSERT INTO daily VALUES (?,?,NULL)", (key, p["id"]))
        self.u.commit()
        return p, None

    def finish_daily(self, day: dt.date, solved: bool):
        """Günlük bulmacada deneme sınırı yok: yalnızca çözülünce kaydedilir.
        (Eskiden hatalı (0) kalmış bir gün sonradan çözülürse 1 olur.)"""
        if not solved:
            return
        cur = self.u.execute("UPDATE daily SET result=1 WHERE day=? AND (result IS NULL OR result=0)",
                             (day.isoformat(),))
        self.u.commit()
        if cur.rowcount:
            p = self.u.execute("SELECT puzzle_id FROM daily WHERE day=?", (day.isoformat(),)).fetchone()
            self.record_attempt(p[0], "daily", None, solved)

    # ---------- seri (Duolingo tarzı: o gün en az 1 bulmaca çözmek yeter) ----------
    def record_activity(self, day=None):
        """Bugün bir bulmaca çözüldü. Günün ilk çözümüyse True döner (seri uzadı)."""
        day = day or dt.date.today()
        key = day.isoformat()
        first = day not in self.active_days()
        self.u.execute("INSERT INTO activity VALUES (?,1) ON CONFLICT(day) DO UPDATE SET solved=solved+1", (key,))
        self.u.commit()
        return first

    def active_days(self):
        days = {dt.date.fromisoformat(r[0]) for r in self.u.execute("SELECT day FROM activity WHERE solved>0")}
        days |= {dt.date.fromisoformat(r[0]) for r in self.u.execute("SELECT day FROM daily WHERE result=1")}
        return days

    def active_today(self):
        return dt.date.today() in self.active_days()

    def solved_on(self, day):
        r = self.u.execute("SELECT solved FROM activity WHERE day=?", (day.isoformat(),)).fetchone()
        return r[0] if r else 0

    def streaks(self):
        days = self.active_days()
        today = dt.date.today()
        d = today if today in days else today - dt.timedelta(days=1)
        current = 0
        while d in days:
            current += 1
            d -= dt.timedelta(days=1)
        longest = run = 0
        prev = None
        for d in sorted(days):
            run = run + 1 if prev and (d - prev).days == 1 else 1
            longest = max(longest, run)
            prev = d
        return current, longest

    def daily_history(self, n=30):
        return self.u.execute("SELECT day, result FROM daily ORDER BY day DESC LIMIT ?", (n,)).fetchall()

    # ---------- tematik ----------
    def theme_counts(self):
        return dict(self.pz.execute("SELECT theme, COUNT(*) FROM puzzle_themes GROUP BY theme"))

    def theme_state(self, theme):
        r = self.u.execute("SELECT level, solved FROM theme_progress WHERE theme=?", (theme,)).fetchone()
        return (r[0], r[1]) if r else (1, 0)

    def all_theme_states(self):
        return {t: (l, s) for t, l, s in self.u.execute("SELECT theme, level, solved FROM theme_progress")}

    def theme_puzzle(self, theme, level):
        done = {r[0] for r in self.u.execute(
            "SELECT DISTINCT puzzle_id FROM attempts WHERE mode='theme'")}
        center = level_center(level)
        for width in (75, 150, 300, 600, 3000):
            rows = self.pz.execute(
                "SELECT puzzle_id FROM puzzle_themes WHERE theme=? AND rating BETWEEN ? AND ?",
                (theme, center - width, center + width)).fetchall()
            ids = [r[0] for r in rows if r[0] not in done]
            if ids:
                return self.puzzle(random.choice(ids))
        # hepsi çözülmüşse tekrar et
        rows = self.pz.execute("SELECT puzzle_id FROM puzzle_themes WHERE theme=? "
                               "ORDER BY ABS(rating-?) LIMIT 50", (theme, center)).fetchall()
        return self.puzzle(random.choice(rows)[0]) if rows else None

    def theme_solved(self, theme):
        level, solved = self.theme_state(theme)
        solved += 1
        up = False
        if solved >= PER_LEVEL and level < MAX_LEVEL:
            level, solved, up = level + 1, 0, True
        self.u.execute("INSERT OR REPLACE INTO theme_progress VALUES (?,?,?)", (theme, level, solved))
        self.u.commit()
        return level, solved, up

    def set_theme_level(self, theme, level):
        self.u.execute("INSERT OR REPLACE INTO theme_progress VALUES (?,?,0)", (theme, level))
        self.u.commit()

    # ---------- mini widget (karışık bulmacalar) ----------
    @property
    def widget_rating(self):
        return int(self.get("widget_rating", "1200"))

    def widget_result(self, solved, puzzle_rating):
        """Basit Elo: hatasız çözünce puan artar, hatada düşer."""
        r = self.widget_rating
        expected = 1 / (1 + 10 ** ((puzzle_rating - r) / 400))
        r = round(r + 40 * ((1 if solved else 0) - expected))
        r = max(400, min(2800, r))
        self.set("widget_rating", r)
        return r

    def random_puzzle(self, rating):
        done = {r[0] for r in self.u.execute("SELECT DISTINCT puzzle_id FROM attempts")}
        for width in (75, 150, 300, 3000):
            rows = self.pz.execute("SELECT id FROM puzzles WHERE rating BETWEEN ? AND ?",
                                   (rating - width, rating + width)).fetchall()
            ids = [r[0] for r in rows if r[0] not in done]
            if ids:
                return self.puzzle(random.choice(ids))
        return None

    # ---------- istatistik ----------
    def stats(self):
        def q(sql, *a):
            return self.u.execute(sql, a).fetchone()[0] or 0
        return {
            "total": q("SELECT COUNT(*) FROM attempts"),
            "solved": q("SELECT SUM(solved) FROM attempts"),
            "daily_total": q("SELECT COUNT(*) FROM daily WHERE result IS NOT NULL"),
            "daily_solved": q("SELECT COUNT(*) FROM daily WHERE result=1"),
            "theme_total": q("SELECT COUNT(*) FROM attempts WHERE mode='theme'"),
            "theme_solved": q("SELECT SUM(solved) FROM attempts WHERE mode='theme'"),
        }

    def theme_stats(self):
        return {t: (n, s or 0) for t, n, s in self.u.execute(
            "SELECT theme, COUNT(*), SUM(solved) FROM attempts WHERE mode='theme' GROUP BY theme")}
