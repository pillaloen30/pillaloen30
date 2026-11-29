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


def coordinates(index):
    return f"{'ABCD'[index % 4]}{index // 4 + 1}"


def challenge(day):
    day_index = (day - FIRST_DAY).days
    number = max(1, day_index + 1)
    randomizer = random.Random(day.toordinal())
    mode = number % 3
    if mode == 1:
        answer = randomizer.randrange(16)
        symbol, different = randomizer.choice((
            ("diamond", "tilted-diamond"), ("triangle", "down-triangle"),
        ))
        return {
            "number": number, "date": day.isoformat(), "type": "odd",
            "label": "BUSCA EL INTRUSO", "title": ["UNO NO", "ENCAJA"],
            "prompt": "¿En qué casilla está?", "answer": answer,
            "solution": coordinates(answer), "choices": [],
            "symbols": [different if index == answer else symbol for index in range(16)],
        }

    if mode == 2:
        pattern = randomizer.sample(SHAPES, 3)
        items = [pattern[index % len(pattern)] for index in range(5)]
        choices = randomizer.sample(SHAPES, len(SHAPES))
        answer = choices.index(pattern[2])
        return {
            "number": number, "date": day.isoformat(), "type": "sequence",
            "label": "COMPLETA LA SERIE", "title": ["¿CUÁL", "SIGUE?"],
            "prompt": "Elige A, B, C o D.", "answer": answer,
            "solution": f"{'ABCD'[answer]} · {LABELS[SHAPES.index(pattern[2])]}",
            "choices": choices, "symbols": items,
        }

    items = [randomizer.choice(SHAPES) for _ in range(16)]
    target = randomizer.randrange(16)
    answer = SHAPES.index(items[target])
    return {
        "number": number, "date": day.isoformat(), "type": "memory",
        "label": "PRUEBA DE MEMORIA", "title": ["FIJA LA", "IMAGEN"],
        "prompt": f"¿Qué símbolo había en {coordinates(target)}?", "answer": answer,
        "solution": f"{'ABCD'[answer]} · {LABELS[answer]}",
        "choices": list(SHAPES), "symbols": items, "target": target,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--preview", action="store_true", help="Generar también una imagen fija")
    args = parser.parse_args()
    from render import render_video

    item = challenge(args.date)
    args.output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "site", args.output, dirs_exist_ok=True)
    media = args.output / "videos"
    media.mkdir(exist_ok=True)
    filename = f"reto-{args.date}.mp4"
    render_video(item, media / filename, args.preview)
    item["video"] = f"./videos/{filename}"
    (args.output / "reto.json").write_text(
        json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    main()
