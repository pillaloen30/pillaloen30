"""Locuciones sintéticas A2 Continua, indexadas en muestras de 48 kHz."""

from array import array
from functools import lru_cache
import hashlib
from pathlib import Path
import subprocess
import sys

VERSION = "a2-continua-01"
BANK = Path(__file__).with_suffix(".ogg")
DIGEST = "a9efc2c107b2672e67580756e013eb85d6c74d2059b8558b3b11eac833e9678f"
CLIPS = {
    "memoria": (0, 208800), "cambio": (215520, 84000),
    "serie": (306240, 177120), "saltos": (490080, 93648),
    "cifras": (590448, 85824),
    "final_memory": (682992, 217824), "final_sequence": (907536, 188544),
    "final_odd": (1102800, 228864),
    "969": (1338384, 284256), "686": (1629360, 284256),
    "383": (1920336, 269376), "328": (2196432, 286416),
    "858": (2489568, 284256),
}
# Tiempos medidos en los tres cierres: pregunta y llamada a participar.
CUES = {"memory": (.75, 1.66), "sequence": (.73, 2.10), "odd": (.68, 1.60)}


def parts(item):
    mode = item["type"]
    if mode == "odd":
        number = item["title"][-1]
        if number not in CLIPS or not number.isdigit() or item["symbols"].count(number) != 1:
            raise ValueError("El tablero no coincide con los números narrados por A2")
        return number, "cifras"
    if mode == "memory" and item["look_seconds"] == 4:
        return "memoria", "cambio"
    if mode == "sequence":
        return "serie", "saltos"
    raise ValueError("Falta la toma A2 para este formato de reto")


@lru_cache(maxsize=1)
def decode(encoder, rate):
    if hashlib.sha256(BANK.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("El banco A2 no está completo")
    pcm = subprocess.check_output([
        encoder, "-v", "error", "-i", str(BANK), "-ac", "1",
        "-ar", str(rate), "-f", "s16le", "-",
    ])
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder == "big":
        samples.byteswap()
    return samples


def narrate(encoder, item, rate, reveal, duration):
    bank = decode(encoder, rate)

    def clip(name):
        pos, count = CLIPS[name]
        start, length = round(pos * rate / 48000), round(count * rate / 48000)
        data = bank[start:start+length]
        if len(data) != length or max(map(abs, data), default=0) < 400:
            raise ValueError(f"Toma A2 incompleta: {name}")
        return data

    mode = item["type"]
    intro, hint = parts(item)
    middle = item["look_seconds"] + .6 if mode == "memory" else 10.3
    question, comments = CUES[mode]
    track = [(.10, clip(intro)), (middle, clip(hint)), (reveal, clip("final_" + mode))]
    for (start, data), end in zip(track, (middle, reveal, duration)):
        if start + len(data)/rate > end - .08:
            raise ValueError("La locución A2 se cortaría o se solaparía")
    return track, {"hint": middle, "question": reveal + question, "comments": reveal + comments}
