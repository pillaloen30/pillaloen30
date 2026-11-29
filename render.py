"""Renderiza un vídeo vertical con gráficos y audio originales."""

import math
import os
import shutil
import subprocess
import tempfile
import wave
from array import array
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from reto import COLORS, SHAPES

WIDTH, HEIGHT = 720, 1280
FPS, DURATION, REVEAL = 30, 30, 25
AUDIO_RATE = 44100
COUNTDOWN_TICKS = tuple(REVEAL - remaining for remaining in (5, 4, 3, 2, 1.5, 1, 2/3, 1/3))
INK = "#17142a"
WHITE = "#f9f5ff"
MUTED = "#c9bee7"
LIME = "#d5ff73"
CORAL = "#ffa78f"


@lru_cache(maxsize=None)
def font(size, weight="bold"):
    fonts = {
        "bold": "DejaVuSans-Bold.ttf",
        "normal": "DejaVuSans.ttf",
        "mono": "DejaVuSansMono-Bold.ttf",
    }
    base = Path(os.getenv("RETO_FONT_DIR", "/usr/share/fonts/truetype/dejavu"))
    return ImageFont.truetype(str(base / fonts[weight]), size)


def write(draw, text, position, size, color=WHITE, weight="bold", anchor="lt"):
    draw.text(position, text, font=font(size, weight), fill=color, anchor=anchor)


def fitted(draw, text, position, size, width, color=WHITE, weight="bold"):
    while font(size, weight).getlength(text) > width:
        size -= 1
    write(draw, text, position, size, color, weight)


def question(item, verb):
    action = "deducirlo" if item["type"] == "sequence" else "adivinarlo"
    return f"¿{verb} {action}?"


def symbol(draw, name, x, y, size, color):
    if name.isdecimal():
        write(draw, name, (x, y), size + 6, color, "mono", "mm")
    elif name == "circle":
        draw.ellipse((x - size, y - size, x + size, y + size), fill=color)
    elif name == "diamond":
        draw.polygon([(x, y-size), (x+size, y), (x, y+size), (x-size, y)], fill=color)
    elif name == "tilted-diamond":
        corners = [(x+math.cos(angle)*size, y+math.sin(angle)*size)
                   for angle in (math.pi/7, math.pi*9/14, math.pi*8/7, math.pi*23/14)]
        draw.polygon(corners, fill=color)
    elif name == "down-triangle":
        draw.polygon([(x, y+size), (x+size, y-size*.78), (x-size, y-size*.78)], fill=color)
    elif name == "triangle":
        draw.polygon([(x, y-size), (x+size, y+size*.78), (x-size, y+size*.78)], fill=color)
    else:
        n = size / 3
        draw.rounded_rectangle((x - n, y - size, x + n, y + size), int(n / 2), fill=color)
        draw.rounded_rectangle((x - size, y - n, x + size, y + n), int(n / 2), fill=color)


def pill(draw, rect, fill):
    draw.rounded_rectangle(rect, (rect[3] - rect[1]) // 2, fill=fill)


def background():
    picture = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(picture)
    for y in range(HEIGHT):
        blend = y / HEIGHT
        draw.line((0, y, WIDTH, y), fill=(int(41-18*blend), int(31-12*blend), int(69-25*blend)))
    for y in range(18, HEIGHT, 23):
        for x in range(15, WIDTH, 23):
            draw.point((x, y), fill="#624f83")
    for scale in (0, 26, 52, 78, 104):
        draw.arc((474-scale, 6-scale, 888+scale, 422+scale), 94, 266, fill="#554274", width=2)
    return picture


def grid(draw, item, phase):
    columns = item.get("columns", 4)
    advanced = bool(item.get("after"))
    memory = item["type"] == "memory"
    reveal = phase == "answer"
    hidden = phase == "mask" or (memory and not advanced and phase == "solve")
    symbols = item["symbols"] if phase == "look" or not advanced else item["after"]
    rows = len(symbols) // columns
    step_x = 492 // columns
    step_y = min(103, 406 // rows)
    for index, name in enumerate(symbols):
        x = 79 + (index % columns) * step_x
        y = 469 + (index // columns) * step_y
        box = (x, y, x + step_x - 8, y + step_y - 8)
        center_x = x + (step_x - 8) // 2
        center_y = y + step_y // 2 + 4
        highlight = reveal and (item["type"] == "odd" or advanced) and index == item["answer"]
        target = memory and not advanced and (hidden or reveal) and index == item["target"]
        fill = "#e0ff9e" if highlight else "#292341"
        draw.rounded_rectangle(box, 15, fill=fill, outline=LIME if target else "#635481", width=3 if target else 1)
        write(draw, f"{chr(ord('A') + index % columns)}{index // columns + 1}", (x+7, y+6), 11,
              "#473b31" if highlight else "#a797cf", "mono")
        if hidden and target:
            write(draw, "?", (center_x, center_y), 35, LIME, anchor="mm")
        if not hidden:
            color = INK if highlight else "#c4b2ff"
            if memory and not highlight:
                color = COLORS[SHAPES.index(name)]
            symbol(draw, name, center_x, center_y, 22 if name.isdecimal() else 17, color)


def options(draw, item, reveal, y):
    for index, name in enumerate(item["choices"]):
        x = 104 + index*117
        active = reveal and index == item["answer"]
        draw.rounded_rectangle((x, y, x+103, y+67), 14, fill=LIME if active else "#292341",
                               outline="#635481")
        write(draw, "ABCD"[index], (x+12, y+29), 15, INK if active else MUTED, "mono")
        color = WHITE if name.isdecimal() else COLORS[SHAPES.index(name)]
        symbol(draw, name, x+63, y+34, 24 if name.isdecimal() else 16, INK if active else color)


def sequence(draw, item, reveal):
    slots = len(item["symbols"]) + 1
    columns = 4 if slots == 8 else 6
    step = 492 // columns
    for i in range(slots):
        px = 79 + (i % columns) * step
        py = 500 + (i // columns) * 105
        center = px + (step - 10) // 2
        draw.rounded_rectangle((px, py, px+step-10, py+85), 16, fill="#25203b", outline="#6a568b")
        if i == slots - 1:
            value = item["choices"][item["answer"]] if reveal else "?"
            write(draw, value, (center, py+45), 37, LIME if reveal else CORAL, "mono", "mm")
        else:
            name = item["symbols"][i]
            color = WHITE if name.isdecimal() else COLORS[SHAPES.index(name)]
            symbol(draw, name, center, py+45, 29 if name.isdecimal() else 21, color)
    options(draw, item, reveal, 748)


def poster(base, item, phase):
    picture = base.copy()
    draw = ImageDraw.Draw(picture)
    x = 51
    reveal = phase == "answer"
    memory = item["type"] == "memory"
    hidden = memory and phase in ("solve", "mask")

    pill(draw, (x, 136, x+226, 178), LIME)
    write(draw, "PÍLLALO EN 30", (x+18, 149), 22, INK, "mono")
    write(draw, f"RETO {item['number']:03d}", (x, 201), 17, "#d3c0fc", "mono")
    if "difficulty" in item:
        write(draw, item["difficulty"], (479, 151), 18, LIME, "mono")
    memory_title = ["¿QUÉ", "CAMBIÓ?"] if item.get("after") else ["¿QUÉ HABÍA", "EN ESA CASILLA?"]
    lines = ["LA", "SOLUCIÓN"] if reveal else memory_title if hidden else item["title"]
    for index, line in enumerate(lines):
        fitted(draw, line, (x, 239 + index*74), 79, 542, LIME if index else WHITE)

    draw.rounded_rectangle((61, 429, 615, 953), 31, fill="#161223", outline="#574573", width=2)
    draw.rounded_rectangle((x, 416, 605, 940), 31, fill="#3e3159", outline="#9a80ce", width=2)
    prompt = "Memoriza el tablero." if memory and phase == "look" else item["prompt"]
    if reveal:
        prompt = f"Respuesta  ·  {item['solution']}"
    write(draw, prompt, (x+27, 438), 20, LIME if reveal else WHITE)
    if item["type"] == "sequence":
        sequence(draw, item, reveal)
    else:
        grid(draw, item, phase)
        if memory and item["choices"] and (hidden or reveal):
            options(draw, item, reveal, 866)
    detail = item.get("explanation") if reveal else "MIRA BIEN TODAS LAS CASILLAS" if phase == "look" else None
    if detail:
        fitted(draw, detail.upper(), (x+27, 899), 19, 493, "#d5c1ff", "mono")
    return picture


def video_frame(posters, item, second):
    look_seconds = item.get("look_seconds", 6)
    if second >= REVEAL:
        phase = "answer"
    elif item["type"] == "memory" and second < look_seconds:
        phase = "look"
    elif item.get("after") and second < look_seconds + .55:
        phase = "mask"
    else:
        phase = "solve"
    picture = posters[phase].copy()
    draw = ImageDraw.Draw(picture)
    if phase == "answer":
        write(draw, "¡TIEMPO!", (52, 968), 56, LIME)
        fitted(draw, question(item, "Pudiste"), (54, 1043), 29, 545, WHITE)
        return picture
    rest = max(0, math.ceil(REVEAL - second))
    if phase == "look":
        rest = math.ceil(look_seconds-second)
    color = CORAL if rest <= 5 else LIME
    if COUNTDOWN_TICKS[0] <= second < REVEAL:
        last_tick = max(tick for tick in COUNTDOWN_TICKS if tick <= second)
        if second - last_tick < .095:
            color = WHITE
    write(draw, f"{rest:02d}", (52, 966), 64, color, "mono")
    if phase == "look":
        cue = "PARA MEMORIZAR"
    elif rest <= 5:
        cue = "PARA LA SOLUCIÓN"
    elif item.get("hint") and (second >= 10 or item.get("after")):
        cue = item["hint"]
    elif rest <= 14:
        cue = "¿YA LO TIENES?"
    else:
        cue = "SEGUNDOS"
    fitted(draw, cue, (150, 990), 21, 442, MUTED, "mono")
    remaining = look_seconds-second if phase == "look" else REVEAL-second
    bar_width = round(545 * remaining / (look_seconds if phase == "look" else REVEAL))
    pill(draw, (54, 1053, 599, 1065), "#4d3d6b")
    if bar_width > 4:
        pill(draw, (54, 1053, 54+bar_width, 1065), color)
    return picture


def clock_track(rate):
    start = COUNTDOWN_TICKS[0]
    track = array("f", [0]) * round((REVEAL-start)*rate)
    for index, tick in enumerate(COUNTDOWN_TICKS):
        progress = index / (len(COUNTDOWN_TICKS)-1)
        offset = round((tick-start)*rate)
        gain = .17 + .22 * progress
        pitch = 930 + 490 * progress
        for sample in range(round(.16*rate)):
            t = sample/rate
            envelope = min(1, t/.004) * math.exp(-t*28)
            tone = .78 * math.sin(math.tau*pitch*t) + .22 * math.sin(math.tau*pitch*1.8*t)
            track[offset+sample] += gain * envelope * tone
    return track


def soundtrack(path, narration):
    rate = AUDIO_RATE
    samples = array("h")
    notes = (130.81, 155.56, 196.00, 233.08)
    clock = clock_track(rate)
    clock_start = round(COUNTDOWN_TICKS[0]*rate)
    cut = REVEAL*rate
    voice_timeline = [0.0] * (rate * DURATION)
    for offset, sample_data in narration:
        start = round(offset * rate)
        peak = max(map(abs, sample_data), default=1) or 1
        for index, voice_sample in enumerate(sample_data[:len(voice_timeline) - start]):
            voice_timeline[start + index] = .58 * voice_sample / peak
    for index in range(rate * DURATION):
        t = index / rate
        signal = 0.0
        if index < cut:
            beat = t % .5
            base = notes[int(t * 2) % len(notes)]
            groove = .12 * math.exp(-beat*10) * math.sin(math.tau*base*beat)
            click = .035 * math.exp(-beat*38) * math.sin(math.tau*640*beat)
            signal = (groove + click) * (.52 if narration else 1)
            signal *= min(1, (REVEAL-t)*45)
        if clock_start <= index < cut:
            signal = signal * .30 + clock[index-clock_start]
        if REVEAL <= t < REVEAL+.2:
            pos = t - REVEAL
            signal += .15 * math.exp(-pos*23) * math.sin(math.tau*294*pos)
        signal = min(.96, max(-.96, signal + voice_timeline[index]))
        samples.append(round(32767 * signal * min(1, (DURATION-t)*3)))
    import sys
    if sys.byteorder == "big":
        samples.byteswap()
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())


def raise_question_pitch(samples):
    """Eleva el tono de la última parte audible de la pregunta."""
    peak = max(map(abs, samples), default=0)
    if not peak:
        return samples
    threshold = max(1, peak * .025)
    voiced_end = next(i for i in range(len(samples)-1, -1, -1) if abs(samples[i]) >= threshold)
    start = max(0, voiced_end-round(.44*AUDIO_RATE))
    stop = min(len(samples)-1, voiced_end+round(.03*AUDIO_RATE))
    if stop <= start:
        return samples

    result = samples[:start]
    position = float(start)
    while position < stop:
        index = int(position)
        fraction = position-index
        result.append(round(samples[index] * (1-fraction) + samples[index+1] * fraction))
        progress = min(1, (position-start) / max(1, voiced_end-start))
        # La pendiente comienza suavemente y sube dos semitonos y medio.
        position += 2 ** (2.5 * progress * progress / 12)
    result.extend(samples[stop:])
    return result


def slow_deducirlo_ending(encoder, samples):
    """Alarga el «cirlo» de la voz de Piper conservando su entonación."""
    peak = max(map(abs, samples), default=0)
    if not peak:
        return samples
    threshold = max(1, peak * .025)
    end = next(i for i in range(len(samples)-1, -1, -1) if abs(samples[i]) >= threshold)
    start = max(0, end-round(.34*AUDIO_RATE))
    stop = min(len(samples), end+round(.035*AUDIO_RATE))
    tempo = .68
    tail = samples[start:stop]
    pcm = subprocess.check_output([
        encoder, "-v", "error", "-f", "s16le", "-ar", str(AUDIO_RATE), "-ac", "1", "-i", "pipe:0",
        "-af", f"apad=pad_dur=0.08,atempo={tempo}", "-f", "s16le", "pipe:1",
    ], input=tail.tobytes())
    stretched = array("h")
    stretched.frombytes(pcm)
    del stretched[round(len(tail)/tempo):]
    blend = min(round(.015*AUDIO_RATE), len(tail), len(stretched))
    for index in range(blend):
        weight = index/blend
        stretched[index] = round(tail[index]*(1-weight) + stretched[index]*weight)
    return samples[:start] + stretched + samples[stop:]


def synthesize(encoder, model, item, workspace):
    from piper import PiperVoice, SynthesisConfig

    voice = PiperVoice.load(str(model))
    audio = workspace / "narration.wav"

    def speech(sentence, length_scale):
        with wave.open(str(audio), "wb") as output:
            voice.synthesize_wav(sentence, output, syn_config=SynthesisConfig(length_scale=length_scale))
        pcm = subprocess.check_output([
            encoder, "-v", "error", "-i", str(audio), "-ac", "1", "-ar", str(AUDIO_RATE), "-f", "s16le", "-",
        ])
        samples = array("h")
        samples.frombytes(pcm)
        return samples

    def spoken_question(verb):
        samples = raise_question_pitch(speech(question(item, verb), 1.20))
        if item["type"] == "sequence":
            samples = slow_deducirlo_ending(encoder, samples)
        return samples

    middle = item.get("look_seconds", 0) + .6 if item.get("after") else 10.3
    opening, hint = item["voice"]
    introduction = speech(opening, .93)
    first_question = spoken_question("Puedes")
    stop = speech("¡Tiempo!", 1.25)
    final_question = spoken_question("Pudiste")
    first_pause_end = .15 + len(introduction)/AUDIO_RATE + .24
    after_question = first_pause_end + len(first_question)/AUDIO_RATE + .18
    after_stop = REVEAL + len(stop)/AUDIO_RATE + .25
    return [
        (.15, introduction), (first_pause_end, first_question),
        (max(middle, after_question), speech(hint, .93)),
        (REVEAL, stop), (after_stop, final_question),
    ]


def render_video(item, output, preview=False, voice_model=None):
    encoder = shutil.which("ffmpeg")
    if not encoder:
        raise SystemExit("Instala FFmpeg y comprueba que ffmpeg está en el PATH.")
    base = background()
    posters = {phase: poster(base, item, phase) for phase in ("look", "mask", "solve", "answer")}
    if preview:
        phase = "look" if item["type"] == "memory" else "solve"
        video_frame(posters, item, 0).save(output.with_suffix(".png"))
    with tempfile.TemporaryDirectory() as workspace:
        workspace = Path(workspace)
        audio = workspace / "audio.wav"
        narration = synthesize(encoder, voice_model, item, workspace) if item["narrated"] else []
        soundtrack(audio, narration)
        command = [
            encoder, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
            "-i", str(audio), "-vf", "scale=1080:1920:flags=lanczos",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
            "-crf", "20", "-threads", "4", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", "-t", str(DURATION), str(output),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
            for frame in range(FPS * DURATION):
                process.stdin.write(video_frame(posters, item, frame / FPS).tobytes())
            process.stdin.close()
            if process.wait():
                raise RuntimeError("FFmpeg no pudo crear el vídeo.")
