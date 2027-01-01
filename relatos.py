"""Vídeo narrado, treinta segundos de juego y cierre. No usa servicios externos."""

from pathlib import Path
from zipfile import ZipFile
import math, subprocess as sp, json, hashlib, tempfile, wave
from functools import lru_cache

AUDIO = Path(__file__).with_suffix(".zip")
SR = 48000
FPS = 24
VERSION = "relatos-a2-comentarios-2"
LETRAS = "ABCD"
TITULOS = {
    "caja": [
        "Han robado el diamante.",
        "El ladrón dejó algo atrás…",
        "Cinco intentos fallidos.",
        "Cada pista es exacta.",
        "¿Cuál es la clave?",
    ],
    "caja2": [
        "¡Ha saltado la alarma!",
        "Estos son los intentos.",
        "Cuenta los aciertos.",
        "¿Cuántos están bien colocados?",
        "¿Qué código abre la caja?",
    ],
    "astro": [
        "Sin girar el móvil.",
        "Busca la misma figura.",
        "Giros sí. Reflejos no.",
        "¿A, B, C o D?",
    ],
    "urna": ["Dos bolas al azar.", "Hay al menos una dorada.", "¿Y si las dos son de oro?"],
    "puente": [
        "El tren está a punto de salir.",
        "Dos personas como máximo.",
        "Cuenta también las vueltas.",
    ],
    "cubo": ["Dobla la plantilla.", "Mira las tres caras de la esquina.", "Solo un cubo es posible."],
    "cafe": ["Han borrado los precios.", "Solo quedan los recibos.", "¿Cuánto pagarías?"],
    "museo": ["Ha desaparecido un cuadro.", "Solo hay un culpable.", "Dos declaraciones son ciertas."],
    "ruta": ["¿Ves el camino más barato?", "Cada tramo tiene un peaje.", "Primero, pasa por la llave."],
    "fichas": ["Tú empiezas.", "Retira una, dos o tres.", "La última pierde."],
    "ventana": ["Memoriza las ventanas.", "Se van a apagar las luces…", "¿Dónde aparece la nueva luz?"],
    "espejo": ["Hay un espejo de por medio.", "Descifra la hora real.", "Suma lo que tardas en llegar."],
    "cintas": ["Una palabra oculta.", "Une el final con el principio.", "No cambies ninguna letra."],
    "cine": ["Han mezclado las entradas.", "Cinco personas, cinco butacas.", "¿Quién se sienta aquí?"],
    "metro": ["Dos trenes, dos frecuencias.", "Fíjate en las últimas salidas.", "¿Cuándo coincidirán?"],
    "puertas": ["Solo hay una salida.", "Una mentira en cada pareja.", "¿Qué puerta eliges?"],
    "isla": [
        "El tesoro está en una isla.",
        "Avanza siguiendo la flecha.",
        "Gira desde la posición del barco.",
    ],
    "tinta": ["No te fíes de la lectura.", "Mira el color de la tinta.", "¿Cuántas coinciden?"],
    "serie": ["Hay una regla.", "Dos operaciones se alternan.", "¿Qué número falta?"],
    "balanza": [
        "Piezas iguales, pesos iguales.",
        "Las dos están en equilibrio.",
        "¿Cuántas bolas necesitas?",
    ],
    "carrera": [
        "Salieron a distintas horas.",
        "Fíjate en el tiempo de cada uno.",
        "¿Quién tardó menos?",
    ],
}


def tracks(item):
    k = item["scene"]
    i = item["cycle"]
    intro = "caja2" if k == "caja" and i % 2 else k
    return intro, "comentarios"


@lru_cache(maxsize=1)
def comment_track():
    """Montaje de las tomas originales A2, con un fundido de 6 ms entre sílabas."""
    import numpy as np

    # «¡Tiempo! ¿Lo has pillado?» + «Deja» + «lo en los comentarios y sígueme para más retos».
    question = load("fin4")[:round(1.747*SR)]
    verb = load("fin3")[round(1.65*SR):round(2.099*SR)]
    rest = load("fin2")[round(2.925*SR):]
    n = round(.006*SR)
    blend = np.linspace(0, 1, n)
    join = verb[-n:]*(1-blend) + rest[:n]*blend
    return np.concatenate((question, verb[:-n], join, rest[n:])).astype("float32")


def closing_overlay(v, elapsed, x, accent):
    from escenas import C, I
    from reto import COMMENT_PROMPT

    if elapsed < 1.94:
        v.txt(x, 1031, "¡Tiempo!" if elapsed < .93 else "¿Lo has pillado?", 39, accent, 557)
    else:
        v.box(x-280, 985, 560, 69, accent, 21)
        v.txt(x, 1019, COMMENT_PROMPT, 34, I, 530)
        if elapsed >= 3.42:
            v.txt(x, 1084, "Sígueme para más retos", 26, C, 530)


@lru_cache(maxsize=32)
def load(k):
    import numpy as np

    if k == "comentarios":
        return comment_track()
    with ZipFile(AUDIO) as z:
        a = z.read(k + ".ogg")
        if hashlib.sha256(a).hexdigest() != json.loads(z.read("ficha.json"))[k]["sha256"]:
            raise ValueError(f"Toma alterada: {k}")
    raw = sp.check_output(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-ac",
            "1",
            "-ar",
            str(SR),
            "-f",
            "f32le",
            "pipe:1",
        ],
        input=a,
    )
    y = np.frombuffer(raw, "<f4").copy()
    if not 2.5 < len(y) / SR < 25 or np.max(np.abs(y)) < 0.08:
        raise ValueError(k)
    y *= min(0.85 / np.max(np.abs(y)), 0.14 / np.std(y))
    y[:128] *= np.linspace(0, 1, 128)
    y[-144:] *= np.linspace(1, 0, 144)
    return y


def mix(it, a, b, path):
    import numpy as np

    # Tiempo redondeado a fotogramas. La locución final queda fuera de los 30 s.
    start = math.ceil((len(a) / SR + 0.48) * FPS)
    stop = start + 30 * FPS
    count = stop + math.ceil((len(b) / SR + 0.42) * FPS)
    n = SR // FPS
    y = np.zeros(count * n)

    def tone(t, hz, vol, decay=0.08, dur=0.35):
        j = round(t * SR)
        u = np.arange(min(round(dur * SR), len(y) - j)) / SR
        y[j : j + len(u)] += (
            vol
            * np.exp(-u / decay)
            * np.minimum(1, u * 1900)
            * np.sin(2 * np.pi * u * hz)
            * np.minimum(1, (dur - u) * 33)
        )

    notes = [146.832, 220, 293.665, 329.628, 349.228, 293.665, 220, 196]
    if it["scene"] in ("astro", "isla", "ventana", "cubo"):
        notes = [164.81, 246.94, 369.99, 293.66, 329.63, 493.88, 293.66, 246.94]
    elif it["difficulty"] in ("MEDIO", "FÁCIL"):
        notes = [196, 246.94, 293.66, 349.23, 392, 293.66, 246.94, 329.63]
    for i in range(math.ceil(stop / FPS * 2)):
        t = i * 0.5
        if t >= stop / FPS - 1:
            break
        v = 0.011 if t < start / FPS else 0.019
        tone(t, notes[(i + it["cycle"]) % 8], v, 0.27, 1.3)
        if i % 4 == 0:
            tone(t, notes[i % 8] / 2, 1.23 * v, 0.45, 1.6)
    for i in range(30):
        t = start / FPS + i
        late = max(0, i - 24)
        tone(t, 720 if not late else 930 + late * 61, 0.053 + 0.018 * late, 0.034)
        tone(t, 1610, 0.032 + late * 0.008, 0.01)
        if i >= 27:
            tone(t + 0.5, 1100, 0.105, 0.034)
    for t, h in [(0, 880), (0.12, 1320)]:
        tone(stop / FPS + t, h, 0.092, 0.11)
    y[4800 : 4800 + len(a)] += a
    j = stop * n + round(0.15 * SR)
    y[j : j + len(b)] += b
    peak = max(abs(y.min()), y.max())
    if not np.isfinite(peak) or peak > 1.01:
        raise ValueError("Revisar niveles")
    y *= min(1.0, 0.90 / peak)
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, SR, 0, "NONE", "not compressed"))
        w.writeframes((y * 32767).astype("<i2").tobytes())
    return start, stop, count


def meter(v, y, t, energy, accent, seconds=None):
    from escenas import C, G, P

    color = accent
    if seconds is not None:
        color = P if seconds <= 4 else G if seconds <= 10 else accent
        v.circ(350, y, 52, None, "#414858", 6)
        v.arc(350, y, 52, -90, -90 + 360 * seconds / 30, color, 6)
        v.txt(350, y, f"{math.ceil(seconds):02d}", 42, C, 86, "m")
    for j in range(42):
        x = 104 + j * 12
        if seconds is not None and abs(x - 350) < 68:
            continue
        on = seconds is None or j / 42 < seconds / 30
        h = 4 + round(
            (5 + energy * 16) * (0.5 + 0.5 * math.sin(4 * t + j * 0.55) * math.sin(10 * t - j * 0.87))
        )
        v.box(x - 3, y - h, 6, 2 * h, color if on else "#414858", 3)


def overlay(im, it, k, frame, start, stop, a):
    import numpy as np
    from escenas import Stage, palette, C, I, M, G

    accent = palette(it["scene"])[2]
    v = Stage(im)
    t = frame / FPS
    if frame < start:
        n = int((t - 0.10) * SR)
        power = 0 if n < 0 or n >= len(a) else min(1, np.std(a[n : n + 2100]) * 4)
        subs = TITULOS[k]
        if it.get("extreme") and k == "cine":
            subs = [subs[0], "Siete personas, siete butacas.", subs[2]]
        cuts = {
            "caja": [0, 1.84, 5.08, 7.16, 10.36],
            "caja2": [0, 2.13, 4.52, 7.85, 10.12],
            "astro": [0, 1.96, 5.31, 8.48],
            "cine": [0, 1.93, 6.78],
            "cafe": [0, 3.8, 6.98],
            "ventana": [0, 1.95, 5.44],
            "tinta": [0, 2.50, 6.25],
            "cintas": [0, 1.55, 4.90],
            "espejo": [0, 2.16, 4.12],
            "ruta": [0, 2.49, 4.33],
            "puente": [0, 2.17, 6.32],
            "carrera": [0, 2.08, 7.66],
            "balanza": [0, 2.9, 5.53],
            "fichas": [0, 1.37, 5.76],
            "isla": [0, 2.23, 4.36],
            "metro": [0, 3.98, 7.17],
            "serie": [0, 2.06, 6.45],
            "puertas": [0, 3.48, 7.61],
            "museo": [0, 2.69, 5.75],
            "cubo": [0, 3.34, 6.61],
            "urna": [0, 2.09, 6.17],
        }
        i = max(
            i
            for i, s in enumerate(cuts.get(k, [start / FPS * i / len(subs) for i in range(len(subs))]))
            if t >= s
        )
        if it.get("extreme"):
            from cartel import overlay as extreme_overlay
            return extreme_overlay(v, it, t, start/FPS, stop/FPS, subs[i])
        v.txt(350, 1015, subs[i], 30, C, 585)
        meter(v, 1070, t, power, accent)
        if k.startswith("caja") and i in (2, 3):
            j = min(4, int(((t - (5.08 if k == "caja" else 4.52)) % 5.1) / 1.02))
            v.box(76, 597 + 60 * j, 6, 44, "#be412c", 2)
        if k == "astro" and i == 1:
            v.box(215, 298, 270, 239, None, 22, G, 3)
    elif it.get("extreme"):
        from cartel import overlay as extreme_overlay
        return extreme_overlay(v, it, t, start/FPS, stop/FPS)
    elif frame < stop:
        left = (stop - frame) / FPS
        meter(v, 1045, t, 0.34 + max(0, 6 - left) * 0.13, accent, left)
    else:
        closing_overlay(v, (frame-stop)/FPS, 350, accent)
    return im


def render(it, output, preview=False):
    from escenas import base

    k, end = tracks(it)
    a, b = load(k), load(end)
    frames = {"solve": base(it)}
    if k == "ventana":
        frames.update({mode: base(it, mode) for mode in ("look", "mask")})
    for mode, img in frames.items():
        img.crop((34, 292, 669, 968)).save(
            output.parent.parent / ("tablero-" + mode + ".webp"), lossless=True
        )
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "audio.wav"
        start, stop, count = mix(it, a, b, path)
        it["play_at"] = start / FPS
        it["seconds"] = count / FPS
        cmd = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "720x1280",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(path),
            "-vf",
            "scale=1080:1920:flags=lanczos",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-threads",
            "4",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            str(output),
        ]
        with sp.Popen(cmd, stdin=sp.PIPE) as proc:
            for i in range(count):
                mode = "solve"
                if k == "ventana" and i < start:
                    mode = "look" if i < start - 14 else "mask"
                im = overlay(frames[mode].copy(), it, k, i, start, stop, a)
                if preview and i == start:
                    im.save(output.with_suffix(".png"))
                proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Falló la creación del MP4")
