"""Datos del reto diario y empaquetado de GitHub Pages."""

import argparse
import json
import random
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIRST_DAY = date(2026, 11, 29)
SHAPES = ("diamond", "circle", "triangle", "cross")
COLORS = ("#c3adff", "#bfff75", "#ff9f91", "#9be5ff")
LABELS = ("rombo", "círculo", "triángulo", "cruz")


def coordinates(index, columns=4):
    return f"{chr(ord('A') + index % columns)}{index // columns + 1}"


def first_challenge(day, rng):
    answer = rng.randrange(16)
    symbol, different = rng.choice((
        ("diamond", "tilted-diamond"), ("triangle", "down-triangle"),
    ))
    return {
        "number": 1, "date": day.isoformat(), "type": "odd",
        "label": "BUSCA EL INTRUSO", "title": ["UNO NO", "ENCAJA"],
        "prompt": "¿En qué casilla está?", "answer": answer,
        "solution": coordinates(answer), "choices": [],
        "symbols": [different if index == answer else symbol for index in range(16)],
    }


def challenge(day):
    number = max(1, (day - FIRST_DAY).days + 1)
    rng = random.Random(day.toordinal())
    if number == 1:
        return first_challenge(day, rng)

    data = {"number": number, "date": day.isoformat(), "difficulty": "DIFÍCIL"}
    if number % 3 == 1:
        base, intruder, neighbors = rng.choice((
            ("68", "86", ("66", "88", "89")), ("89", "98", ("88", "99", "96")),
            ("69", "96", ("66", "99", "98")), ("53", "35", ("55", "33", "38")),
            ("23", "32", ("22", "33", "37")),
        ))
        symbols = [base] * 17 + [value for value in neighbors for _ in range(6)]
        rng.shuffle(symbols)
        answer = rng.randrange(36)
        symbols.insert(answer, intruder)
        cell = coordinates(answer, 6)
        return data | {
            "type": "odd", "columns": 6, "label": f"BUSCA EL {intruder}", "title": ["BUSCA EL", intruder],
            "prompt": f"Hay un solo {intruder}. ¿En qué casilla?", "answer": answer, "solution": f"{cell} · {intruder}",
            "choices": [], "symbols": symbols,
            "hint": "REVISA UNA FILA CADA VEZ",
            "voice": [f"Busca el {intruder}. Parece fácil, pero hay truco. ¿Puedes adivinarlo?", "Revisa una fila cada vez.", "Ahí está. ¿Cuánto has tardado?"],
        }

    if number % 3 == 2:
        first, second = rng.sample(range(12, 29), 2)
        step_a, step_b = rng.sample(range(3, 9), 2)
        direction = rng.choice((-1, 1))
        left = [first + i * step_a for i in range(4)]
        right = [second + i * step_b * direction for i in range(4)]
        if right[-1] < 0:
            right = [value + 20 for value in right]
        items = [value for pair in zip(left, right) for value in pair][:-1]
        correct = right[-1]
        alternatives = {correct}
        for value in (left[-1] + step_a, right[-2] + step_b, correct + step_a, correct - 2, correct + 2):
            if len(alternatives) == 4:
                break
            if value >= 0:
                alternatives.add(value)
        choices = sorted(alternatives)
        rng.shuffle(choices)
        answer = choices.index(correct)
        step = step_b * direction
        return data | {
            "type": "sequence", "columns": 4, "label": "DESCIFRA EL PATRÓN", "title": ["ROMPE EL", "PATRÓN"],
            "prompt": "¿Qué número va en el hueco?", "answer": answer, "solution": f"{'ABCD'[answer]} · {correct}",
            "choices": list(map(str, choices)), "symbols": list(map(str, items)),
            "hint": "LEE UNA CASILLA SÍ Y OTRA NO", "explanation": f"IMPAR +{step_a}  /  PAR {step:+d}",
            "voice": ["¿Qué número falta? Parece una serie, pero hay truco. ¿Puedes deducirlo?", "Prueba a leer una casilla sí y otra no.", "Eran dos series. ¿Viste el patrón?"],
        }

    symbols = [rng.choice(SHAPES) for _ in range(25)]
    answer = rng.randrange(len(symbols))
    after = symbols.copy()
    after[answer] = rng.choice([symbol for symbol in SHAPES if symbol != symbols[answer]])
    return data | {
        "type": "memory", "columns": 5, "label": "DETECTA EL CAMBIO", "title": ["FIJA LA", "IMAGEN"],
        "prompt": "¿Qué casilla cambió?", "answer": answer, "solution": coordinates(answer, 5),
        "choices": [], "symbols": symbols, "after": after, "look_seconds": 5,
        "hint": "CAMBIÓ UNA SOLA FIGURA", "explanation": f"{LABELS[SHAPES.index(symbols[answer])]} → {LABELS[SHAPES.index(after[answer])]}",
        "voice": ["Cinco segundos. Parece fácil, pero hay truco. ¿Puedes adivinarlo?", "Solo ha cambiado una. Busca la casilla.", "Ahí cambió la figura. ¿La tenías?"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--preview", action="store_true", help="Generar también una imagen fija")
    parser.add_argument("--voice-model", type=Path, help="Modelo ONNX local de Piper")
    args = parser.parse_args()
    from render import render_video

    item = challenge(args.date)
    args.output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "site", args.output, dirs_exist_ok=True)
    media = args.output / "videos"
    media.mkdir(exist_ok=True)
    filename = f"reto-{args.date}.mp4"
    item["narrated"] = bool(args.voice_model and item.get("voice"))
    render_video(item, media / filename, args.preview, args.voice_model)
    item["video"] = f"./videos/{filename}"
    (args.output / "reto.json").write_text(
        json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    main()
