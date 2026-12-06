"""Uygulamanın ihtiyaç duyduğu dosyaları indirir:
  - Stockfish motoru
  - Taş görselleri (Lichess'in açık lisanslı setleri)
  - Lichess bulmaca veritabanından seçilmiş bir bölüm

Kullanım:  .venv\\Scripts\\python.exe setup_data.py [stockfish|pieces|puzzles]
Bağlantı koparsa kaldığı yerden devam eder.
"""
import csv
import io
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile
from collections import defaultdict

import requests
import zstandard

from paths import DATA, ENGINE_DIR, PIECES, PUZZLE_DB, stockfish_path
from puzzle_themes import THEMES

UA = {"User-Agent": "SatrancUygulamasi/1.0 (masaustu uygulama)"}
SF_BASE = "https://github.com/official-stockfish/Stockfish/releases/latest/download/"
PIECE_URL = "https://raw.githubusercontent.com/lichess-org/lila/master/public/piece/{set}/{code}.svg"
PIECE_SETS = ["cburnett", "merida", "pixel", "chessnut", "pirouetti"]  # pixel/pirouetti: AGPLv3+, chessnut: Apache 2.0
PUZZLE_URL = "https://database.lichess.org/lichess_db_puzzle.csv.zst"

# Veritabanı seçimi
MIN_POPULARITY = 80
MIN_PLAYS = 300
MAX_RD = 100
CAP_PER_BUCKET = 100   # her (tema, 100'lük puan aralığı) için en fazla bulmaca
GENERAL_CAP = 400      # günlük bulmaca havuzu için genel kova


def log(*a):
    print(*a, flush=True)


def download(url, dest, tries=40):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        return dest
    part = dest.with_name(dest.name + ".part")
    last_print = 0
    for attempt in range(tries):
        try:
            have = part.stat().st_size if part.exists() else 0
            headers = dict(UA)
            if have:
                headers["Range"] = f"bytes={have}-"
            with requests.get(url, headers=headers, stream=True, timeout=60) as r:
                if r.status_code == 416:  # zaten tamamı inmiş
                    part.replace(dest)
                    return dest
                r.raise_for_status()
                if have and r.status_code == 200:  # sunucu kaldığı yerden devam etmiyor
                    have = 0
                mode = "ab" if have else "wb"
                total = int(r.headers.get("Content-Length", 0)) + have
                with open(part, mode) as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        have += len(chunk)
                        if total and time.time() - last_print > 3:
                            last_print = time.time()
                            log(f"  {dest.name}: {have / 1e6:.1f} / {total / 1e6:.1f} MB")
            part.replace(dest)
            return dest
        except Exception as e:  # ağ hatası: bekle, devam et
            resp = getattr(e, "response", None)
            if resp is not None and 400 <= resp.status_code < 500:
                raise RuntimeError(f"{url} -> HTTP {resp.status_code}") from e
            wait = min(30, 2 + attempt * 2)
            log(f"  bağlantı hatası ({e.__class__.__name__}), {wait} sn sonra tekrar...")
            time.sleep(wait)
    raise RuntimeError(f"İndirilemedi: {url}")


def stockfish_works(path):
    try:
        out = subprocess.run([str(path)], input="uci\nquit\n", capture_output=True,
                             text=True, timeout=20,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return "uciok" in out.stdout
    except Exception:
        return False


def setup_stockfish():
    p = stockfish_path()
    if p and stockfish_works(p):
        log(f"Stockfish hazır: {p.name}")
        return
    rel = requests.get("https://api.github.com/repos/official-stockfish/Stockfish/releases/latest",
                       headers=UA, timeout=30).json()
    assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
    prefs = ["stockfish-windows-x86-64-universal.zip", "stockfish-windows-x86-64-avx2.zip",
             "stockfish-windows-x86-64.zip"]
    variants = [n for n in prefs if n in assets] or \
               [n for n in assets if "windows-x86-64" in n and n.endswith(".zip")]
    for variant in variants:
        log(f"Stockfish indiriliyor ({variant})...")
        shutil.rmtree(ENGINE_DIR, ignore_errors=True)
        ENGINE_DIR.mkdir(parents=True)
        z = download(assets[variant], DATA / "dl" / variant)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(ENGINE_DIR)
        p = stockfish_path()
        if p and stockfish_works(p):
            log(f"Stockfish hazır: {p.name}")
            return
        log("Bu sürüm bu işlemcide çalışmadı, diğeri deneniyor...")
    raise RuntimeError("Stockfish kurulamadı")


def setup_pieces():
    for s in PIECE_SETS:
        for color in "wb":
            for kind in "KQRBNP":
                code = color + kind
                download(PIECE_URL.format(set=s, code=code), PIECES / s / f"{code}.svg")
    log("Taş görselleri hazır.")


def setup_puzzles():
    if PUZZLE_DB.exists():
        log("Bulmaca veritabanı zaten var.")
        return
    log("Lichess bulmaca veritabanı indiriliyor (~280 MB, bir kez)...")
    zst = download(PUZZLE_URL, DATA / "dl" / "lichess_db_puzzle.csv.zst")

    log("Bulmacalar seçiliyor ve veritabanına yazılıyor...")
    tmp = PUZZLE_DB.with_name("puzzles.tmp.db")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    con.executescript("""
        CREATE TABLE puzzles(id TEXT PRIMARY KEY, fen TEXT, moves TEXT, rating INTEGER,
                             popularity INTEGER, plays INTEGER, themes TEXT, url TEXT);
        CREATE TABLE puzzle_themes(puzzle_id TEXT, theme TEXT, rating INTEGER);
    """)
    buckets = defaultdict(int)
    kept = seen = 0
    batch, tbatch = [], []
    with open(zst, "rb") as fh:
        reader = zstandard.ZstdDecompressor().stream_reader(fh)
        text = io.TextIOWrapper(reader, encoding="utf-8", newline="")
        rows = csv.reader(text)
        next(rows)  # başlık
        for row in rows:
            seen += 1
            if seen % 500000 == 0:
                log(f"  {seen:,} bulmaca tarandı, {kept:,} seçildi")
            try:
                pid, fen, moves, rating, rd, pop, plays, themes, url = row[:9]
                rating, rd, pop, plays = int(rating), int(rd), int(pop), int(plays)
            except ValueError:
                continue
            if pop < MIN_POPULARITY or plays < MIN_PLAYS or rd > MAX_RD:
                continue
            tlist = [t for t in themes.split() if t in THEMES]
            b = rating // 100
            want = buckets[("_all", b)] < GENERAL_CAP
            for t in tlist:
                if buckets[(t, b)] < CAP_PER_BUCKET:
                    want = True
            if not want:
                continue
            buckets[("_all", b)] += 1
            for t in tlist:
                buckets[(t, b)] += 1
                tbatch.append((pid, t, rating))
            batch.append((pid, fen, moves, rating, pop, plays, themes, url))
            kept += 1
            if len(batch) >= 5000:
                con.executemany("INSERT INTO puzzles VALUES (?,?,?,?,?,?,?,?)", batch)
                con.executemany("INSERT INTO puzzle_themes VALUES (?,?,?)", tbatch)
                batch, tbatch = [], []
    con.executemany("INSERT INTO puzzles VALUES (?,?,?,?,?,?,?,?)", batch)
    con.executemany("INSERT INTO puzzle_themes VALUES (?,?,?)", tbatch)
    con.executescript("""
        CREATE INDEX ix_pt ON puzzle_themes(theme, rating);
        CREATE INDEX ix_pr ON puzzles(rating);
    """)
    con.commit()
    con.close()
    tmp.replace(PUZZLE_DB)
    zst.unlink(missing_ok=True)
    log(f"Bulmaca veritabanı hazır: {kept:,} bulmaca ({seen:,} içinden).")


SOUND_URL = "https://raw.githubusercontent.com/lichess-org/lila/master/public/sound/{set}/{name}.mp3"
# Yalnızca özgür lisanslı setler (AGPLv3+, Enigmahack). Lichess'in "standard" seti
# lisans dosyasında özgür olmayan istisnalar arasında olduğu için alınmıyor.
SOUND_SETS = ["sfx", "piano", "nes", "futuristic"]
SOUND_FILES = ["Move", "Capture", "Check", "Victory", "Tournament1st", "LowTime"]


def setup_sounds():
    from paths import ASSETS
    for s in SOUND_SETS:
        for n in SOUND_FILES:
            dest = ASSETS / "sounds" / f"lichess-{s}" / f"{n}.mp3"
            download(SOUND_URL.format(set=s, name=n), dest)
            if dest.stat().st_size < 200:  # git kısayolu (ör. ../standard/Error.mp3), gerçek ses değil
                dest.unlink()
                log(f"  atlandı: {s}/{n} (özgür olmayan standard sete kısayol)")
    for stale in ("Error", "Confirmation"):
        for s in SOUND_SETS:
            (ASSETS / "sounds" / f"lichess-{s}" / f"{stale}.mp3").unlink(missing_ok=True)
    log("Lichess sesleri hazır.")


def main():
    DATA.mkdir(exist_ok=True)
    steps = {"stockfish": setup_stockfish, "pieces": setup_pieces, "puzzles": setup_puzzles,
             "sounds": setup_sounds}
    wanted = sys.argv[1:] or list(steps)
    for name in wanted:
        steps[name]()
    shutil.rmtree(DATA / "dl", ignore_errors=True) if not any((DATA / "dl").glob("*.part")) else None
    log("Kurulum tamam.")


if __name__ == "__main__":
    main()
