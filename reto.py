"""Datos del reto diario y empaquetado de GitHub Pages."""

import argparse
import hashlib
import re
import unicodedata
import json
import random
import shutil
from datetime import date
from pathlib import Path

COMMENT_PROMPT = "Déjalo en los comentarios."
ROOT = Path(__file__).resolve().parent
FIRST_DAY = date(2026, 11, 29)
HARDER_FROM = date(2026, 12, 4)
SHAPES = ("diamond", "circle", "triangle", "cross")
COLORS = ("#c3adff", "#bfff75", "#ff9f91", "#9be5ff")
LABELS = ("rombo", "círculo", "triángulo", "cruz")
DIGIT_NAMES = ("cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve")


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
    import extremo
    if day >= extremo.START:
        return dict(extremo.edition(day), number=number, date=day.isoformat())
    from casos import START, story
    if day >= START:
        return dict(story(day), number=number, date=day.isoformat())
    return legacy_challenge(day)

def legacy_challenge(day):
    number = max(1, (day - FIRST_DAY).days + 1)
    rng = random.Random(day.toordinal())
    if number == 1:
        return first_challenge(day, rng)

    data = {"number": number, "date": day.isoformat(), "difficulty": "DIFÍCIL"}
    harder = day >= HARDER_FROM
    if harder:
        data["show_solution"] = False

    if number % 3 == 1:
        if harder:
            intruder, neighbors = rng.choice((
                ("686", ("688", "666", "689", "886", "696", "680")),
                ("969", ("966", "999", "968", "669", "989", "960")),
                ("383", ("388", "333", "385", "883", "353", "380")),
                ("858", ("855", "888", "853", "558", "838", "856")),
                ("328", ("323", "326", "338", "828", "388", "320")),
            ))
            symbols = (list(neighbors) * 8)[:47]
            hint = "FIJA EL ORDEN DE LAS CIFRAS"
            spoken_hint = "Fíjate en el orden de las cifras."
        else:
            base, intruder, neighbors = rng.choice((
                ("68", "86", ("66", "88", "89")), ("89", "98", ("88", "99", "96")),
                ("69", "96", ("66", "99", "98")), ("53", "35", ("55", "33", "38")),
                ("23", "32", ("22", "33", "37")),
            ))
            symbols = [base] * 17 + [value for value in neighbors for _ in range(6)]
            hint = "REVISA UNA FILA CADA VEZ"
            spoken_hint = "Revisa una fila cada vez."
        rng.shuffle(symbols)
        answer = rng.randrange(len(symbols) + 1)
        symbols.insert(answer, intruder)
        cell = coordinates(answer, 6)
        spoken_number = ", ".join(DIGIT_NAMES[int(digit)] for digit in intruder)
        return data | {
            "type": "odd", "columns": 6, "label": f"BUSCA EL {intruder}", "title": ["BUSCA EL", intruder],
            "prompt": f"Hay un solo {intruder}. ¿En qué casilla?", "answer": answer, "solution": f"{cell} · {intruder}",
            "choices": [], "symbols": symbols,
            "hint": hint,
            "voice": [f"Busca este número: {spoken_number}. Parece fácil, pero hay truco.", spoken_hint],
        }

    if number % 3 == 2:
        first, second = rng.sample(range(12, 29), 2)
        step_a, step_b = rng.sample(range(3, 9), 2)
        direction = rng.choice((-1, 1))
        if harder:
            growth_a, growth_b = rng.sample(range(2, 5), 2)
            if direction < 0:
                second += 30
            left = [first + i*step_a + i*(i-1)//2*growth_a for i in range(4)]
            right = [second + direction*(i*step_b + i*(i-1)//2*growth_b) for i in range(4)]
            correct = right[-1]
            choices = [correct, correct-direction*growth_b, correct+direction*growth_b, correct-direction]
            jumps = [f"{direction * (step_b + n*growth_b):+d}" for n in range(3)]
            explanation = "PARES: " + ", ".join(jumps)
            hint = "LOS SALTOS TAMBIÉN CAMBIAN"
            spoken_hint = "Fíjate en cómo cambian los saltos."
        else:
            left = [first + i * step_a for i in range(4)]
            right = [second + i * step_b * direction for i in range(4)]
            if right[-1] < 0:
                right = [value + 20 for value in right]
            correct = right[-1]
            alternatives = {correct}
            for value in (left[-1] + step_a, right[-2] + step_b, correct + step_a, correct - 2, correct + 2):
                if len(alternatives) == 4:
                    break
                if value >= 0:
                    alternatives.add(value)
            choices = sorted(alternatives)
            explanation = f"IMPAR +{step_a}  /  PAR {step_b * direction:+d}"
            hint = "LEE UNA CASILLA SÍ Y OTRA NO"
            spoken_hint = "Prueba a leer una casilla sí y otra no."
        items = [value for pair in zip(left, right) for value in pair][:-1]
        rng.shuffle(choices)
        answer = choices.index(correct)
        return data | {
            "type": "sequence", "columns": 4, "label": "DESCIFRA EL PATRÓN", "title": ["ROMPE EL", "PATRÓN"],
            "prompt": "¿Qué número va en el hueco?", "answer": answer, "solution": f"{'ABCD'[answer]} · {correct}",
            "choices": list(map(str, choices)), "symbols": list(map(str, items)),
            "hint": hint, "explanation": explanation,
            "voice": ["Los números siguen una regla, pero hay truco.", spoken_hint],
        }

    columns, look_seconds = (6, 4) if harder else (5, 5)
    symbols = [rng.choice(SHAPES) for _ in range(columns**2)]
    answer = rng.randrange(len(symbols))
    after = symbols.copy()
    after[answer] = rng.choice([symbol for symbol in SHAPES if symbol != symbols[answer]])
    return data | {
        "type": "memory", "columns": columns, "label": "DETECTA EL CAMBIO", "title": ["FIJA LA", "IMAGEN"],
        "prompt": "¿Qué casilla cambió?", "answer": answer, "solution": coordinates(answer, columns),
        "choices": [], "symbols": symbols, "after": after, "look_seconds": look_seconds,
        "hint": "CAMBIÓ UNA SOLA FIGURA", "explanation": f"{LABELS[SHAPES.index(symbols[answer])]} → {LABELS[SHAPES.index(after[answer])]}",
        "voice": [
            f"{'Cuatro' if harder else 'Cinco'} segundos para memorizarlo, pero hay truco.",
            "Solo ha cambiado una figura.",
        ],
    }


def public_item(item):
    """Publicar las pistas y un comprobante, nunca la respuesta o el razonamiento."""
    public = {k:v for k,v in item.items() if k not in ("solution","answer","explanation","board")}
    if item["type"] == "story":
        value = str(item["solution"])
        # En las historias las pistas están en el WebP, no en el JSON.
        if not public["choices"] and item["scene"] == "cine":
            public["choices"] = item["board"]["names"]
        elif not public["choices"] and item["scene"] == "carrera":
            public["choices"] = [row[0] for row in item["board"]["rows"]]
    else:
        value = str(item["answer"])
    value = unicodedata.normalize("NFD",value.lower())
    value = re.sub(r"[\u0300-\u036f\s€]", "", value)
    value = re.sub(r"^0(?=\d:)", "", value)
    public["check"] = hashlib.sha256((item["date"]+"|"+value).encode()).hexdigest()
    return public


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--preview", action="store_true", help="Generar también una imagen fija")
    parser.add_argument("--voice-model", type=Path, help="Modelo ONNX para recrear fechas anteriores a A2")
    args = parser.parse_args()

    item = challenge(args.date)
    args.output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "site", args.output, dirs_exist_ok=True)
    media = args.output / "videos"
    media.mkdir(exist_ok=True)
    filename = f"reto-{args.date}.mp4"
    if item["type"] == "story":
        from relatos import render, VERSION
        from web_reto import install
        item["voice_version"] = VERSION
        render(item, media / filename, args.preview)
        item["narrated"] = True
        install(args.output)
    else:
        from render import render_video
        if item.get("voice") and args.date >= HARDER_FROM:
            from voz_a2 import VERSION
            item["voice_version"] = VERSION
        item["narrated"] = bool(item.get("voice") and (item.get("voice_version") or args.voice_model))
        render_video(item, media / filename, args.preview, args.voice_model)
    item["video"] = f"./videos/{filename}"
    (args.output / "reto.json").write_text(
        json.dumps(public_item(item), ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    main()
