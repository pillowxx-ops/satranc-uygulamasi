"""Ses efektleri: ilk çalıştırmada WAV dosyalarını kendisi üretir (harici dosya/telif yok)."""
import math
import random
import struct
import wave

import chess
from PySide6.QtCore import QUrl
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from paths import ASSETS

SOUNDS = ASSETS / "sounds"
RATE = 44100
VERSION = "1"  # ses tasarımı değişirse artır -> dosyalar yeniden üretilir


def _env(t, attack, decay):
    return min(1.0, t / attack) * math.exp(-t / decay) if attack else math.exp(-t / decay)


def _knock(dur, freqs, decay, noise=0.35, seed=1):
    """Ahşap vuruş: hızla sönen birkaç sinüs + kısa gürültü patlaması."""
    rnd = random.Random(seed)
    out = []
    lp = 0.0
    for i in range(int(dur * RATE)):
        t = i / RATE
        s = sum(a * math.sin(2 * math.pi * f * t) for f, a in freqs) * _env(t, 0.0008, decay)
        lp += 0.25 * (rnd.uniform(-1, 1) - lp)  # yumuşatılmış gürültü
        s += noise * lp * math.exp(-t / 0.004)
        out.append(s)
    return out


def _tone(freq, dur, decay=0.25, attack=0.008, harmonics=((1, 1.0), (2, 0.25), (3, 0.08))):
    out = []
    for i in range(int(dur * RATE)):
        t = i / RATE
        s = sum(a * math.sin(2 * math.pi * freq * h * t) for h, a in harmonics)
        out.append(s * _env(t, attack, decay))
    return out


def _mix(parts, total):
    buf = [0.0] * int(total * RATE)
    for start, samples, gain in parts:
        off = int(start * RATE)
        for i, v in enumerate(samples):
            if off + i < len(buf):
                buf[off + i] += v * gain
    return buf


def _write(name, samples, peak=0.7):
    m = max(1e-9, max(abs(v) for v in samples))
    n = int(0.003 * RATE)  # tıkırtı olmasın diye sonu yumuşat
    for i in range(1, n + 1):
        samples[-i] *= (i - 1) / n
    data = b"".join(struct.pack("<h", int(v / m * peak * 32767)) for v in samples)
    with wave.open(str(SOUNDS / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data)


def generate():
    SOUNDS.mkdir(parents=True, exist_ok=True)
    C5, E5, G5, C6, E6, G6 = 523.25, 659.25, 783.99, 1046.5, 1318.5, 1568.0
    _write("move", _knock(0.09, [(420, 1.0), (980, 0.5), (1650, 0.25)], 0.014), 0.55)
    cap = _knock(0.11, [(300, 1.0), (760, 0.6), (1300, 0.3)], 0.018, noise=0.5, seed=2)
    _write("capture", _mix([(0, cap, 1.0), (0.035, _knock(0.08, [(520, 1), (1200, 0.4)], 0.012, seed=3), 0.7)],
                           0.15), 0.7)
    _write("check", _mix([(0, _knock(0.09, [(420, 1.0), (980, 0.5)], 0.014), 1.0),
                          (0.02, _tone(1760, 0.25, decay=0.07, harmonics=((1, 1), (2.76, 0.3))), 0.45)],
                         0.27), 0.6)
    _write("wrong", _mix([(0, _tone(233, 0.18, 0.09, harmonics=((1, 1), (3, 0.3), (5, 0.12))), 1.0),
                          (0.13, _tone(196, 0.26, 0.12, harmonics=((1, 1), (3, 0.3), (5, 0.12))), 1.0)],
                         0.4), 0.5)
    _write("solved", _mix([(i * 0.075, _tone(f, 0.5, 0.18), 1.0)
                           for i, f in enumerate((C5, E5, G5, C6))], 0.8), 0.5)
    _write("levelup", _mix([(i * 0.09, _tone(f, 0.6, 0.2), 1.0) for i, f in enumerate((C5, E5, G5))] +
                           [(0.3, _tone(f, 1.1, 0.45), 0.8) for f in (C6, E6, G6)], 1.45), 0.5)
    (SOUNDS / "version.txt").write_text(VERSION)


SETS = {
    "lichess-sfx": "Lichess — SFX",
    "lichess-piano": "Lichess — Piyano",
    "lichess-nes": "Lichess — NES",
    "lichess-futuristic": "Lichess — Fütüristik",
    "builtin": "Uygulamanın kendi sesleri",
}
LICHESS_FILES = {"move": "Move", "capture": "Capture", "check": "Check", "wrong": "LowTime",
                 "solved": "Victory", "levelup": "Tournament1st"}


def available_sets():
    return {k: v for k, v in SETS.items()
            if k == "builtin" or (SOUNDS / k / "Move.mp3").exists()}


class SoundPlayer:
    NAMES = ("move", "capture", "check", "wrong", "solved", "levelup")

    def __init__(self, store):
        self.store = store
        v = SOUNDS / "version.txt"
        if not v.exists() or v.read_text().strip() != VERSION:
            generate()
        self.effects = {}
        self.load_set(self.sound_set)

    @property
    def sound_set(self):
        avail = available_sets()
        s = self.store.get("sound_set", "lichess-sfx")
        return s if s in avail else ("lichess-sfx" if "lichess-sfx" in avail else "builtin")

    def set_sound_set(self, key):
        self.store.set("sound_set", key)
        self.load_set(key)

    def load_set(self, key):
        for p, _ in self.effects.values():
            p.stop()
        self.effects = {}
        for n in self.NAMES:
            path = SOUNDS / f"{n}.wav" if key == "builtin" else SOUNDS / key / f"{LICHESS_FILES[n]}.mp3"
            player, out = QMediaPlayer(), QAudioOutput()
            player.setAudioOutput(out)
            player.setSource(QUrl.fromLocalFile(str(path)))
            self.effects[n] = (player, out)
        self.apply_volume()

    @property
    def enabled(self):
        return self.store.get("sound", "1") == "1"

    @property
    def volume(self):
        return int(self.store.get("volume", "70"))

    def set_enabled(self, on):
        self.store.set("sound", "1" if on else "0")

    def set_volume(self, v):
        self.store.set("volume", int(v))
        self.apply_volume()

    def apply_volume(self):
        for _, out in self.effects.values():
            out.setVolume(self.volume / 100)

    def play(self, name):
        if self.enabled and name in self.effects:
            player, _ = self.effects[name]
            player.setPosition(0)
            player.play()

    def play_move(self, board_before, move):
        """Hamleye uygun sesi çal (taş alma / şah / normal)."""
        if board_before.is_capture(move):
            name = "capture"
        else:
            name = "move"
        after = board_before.copy(stack=False)
        after.push(move)
        if after.is_check():
            name = "check"
        self.play(name)
