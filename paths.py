from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
PIECES = ASSETS / "pieces"
DATA = ROOT / "data"
ENGINE_DIR = ROOT / "engine"
PUZZLE_DB = DATA / "puzzles.db"
USER_DB = DATA / "user.db"


def stockfish_path():
    if not ENGINE_DIR.exists():
        return None
    for p in sorted(ENGINE_DIR.rglob("stockfish*.exe")):
        return p
    return None
