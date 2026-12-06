"""Lichess ve Chess.com'dan kullanıcının son maçlarını çeker."""
import datetime as dt
import json

import requests

UA = {"User-Agent": "SatrancUygulamasi/1.0 (masaustu uygulama)"}


def _fmt_time(ts):
    return dt.datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M")


def lichess_games(username, n=40):
    r = requests.get(
        f"https://lichess.org/api/games/user/{username}",
        params={"max": n, "pgnInJson": "true", "clocks": "false", "evals": "false", "opening": "true"},
        headers={**UA, "Accept": "application/x-ndjson"}, timeout=30)
    if r.status_code == 404:
        raise RuntimeError("Lichess'te bu kullanıcı bulunamadı.")
    r.raise_for_status()
    games = []
    for line in r.text.splitlines():
        if not line.strip():
            continue
        g = json.loads(line)
        if g.get("variant", "standard") != "standard":
            continue
        pw, pb = g["players"]["white"], g["players"]["black"]
        name = lambda p: p.get("user", {}).get("name") or ("Stockfish" if p.get("aiLevel") else "Anonim")
        winner = g.get("winner")
        result = "1-0" if winner == "white" else "0-1" if winner == "black" else "½-½"
        games.append({
            "white": name(pw), "black": name(pb),
            "white_elo": pw.get("rating"), "black_elo": pb.get("rating"),
            "result": result, "speed": g.get("speed", ""),
            "date": _fmt_time(g["createdAt"] / 1000),
            "opening": g.get("opening", {}).get("name", ""),
            "pgn": g["pgn"],
        })
    return games


def chesscom_games(username, n=40):
    u = username.lower().strip()
    r = requests.get(f"https://api.chess.com/pub/player/{u}/games/archives", headers=UA, timeout=30)
    if r.status_code == 404:
        raise RuntimeError("Chess.com'da bu kullanıcı bulunamadı.")
    r.raise_for_status()
    archives = r.json().get("archives", [])
    games = []
    for url in reversed(archives):
        a = requests.get(url, headers=UA, timeout=30)
        a.raise_for_status()
        for g in reversed(a.json().get("games", [])):
            if g.get("rules") != "chess" or "pgn" not in g:
                continue
            w, b = g["white"], g["black"]
            if w.get("result") == "win":
                result = "1-0"
            elif b.get("result") == "win":
                result = "0-1"
            else:
                result = "½-½"
            games.append({
                "white": w.get("username"), "black": b.get("username"),
                "white_elo": w.get("rating"), "black_elo": b.get("rating"),
                "result": result, "speed": g.get("time_class", ""),
                "date": _fmt_time(g.get("end_time", 0)),
                "opening": "",
                "pgn": g["pgn"],
            })
            if len(games) >= n:
                return games
    return games
