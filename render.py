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


def symbol(draw, name, x, y, size, color):
    if name == "circle":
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


def grid(draw, item, reveal, hidden):
    for index, name in enumerate(item["symbols"]):
        x = 104 + (index % 4) * 117
        y = 469 + (index // 4) * 102
        box = (x, y, x + 103, y + 88)
        highlight = reveal and item["type"] == "odd" and index == item["answer"]
        target = item["type"] == "memory" and (hidden or reveal) and index == item["target"]
        fill = "#e0ff9e" if highlight else "#292341"
        draw.rounded_rectangle(box, 15, fill=fill, outline=LIME if target else "#635481", width=3 if target else 1)
        write(draw, f"{'ABCD'[index % 4]}{index // 4 + 1}", (x+9, y+8), 11,
              "#473b31" if highlight else "#a797cf", "mono")
        if hidden and target:
            write(draw, "?", (x+52, y+49), 35, LIME, anchor="mm")
        if not hidden:
            color = INK if highlight else "#c4b2ff"
            if item["type"] == "memory":
                color = COLORS[SHAPES.index(name)]
            symbol(draw, name, x+52, y+49, 20, color)


def options(draw, item, reveal, y):
    for index, name in enumerate(item["choices"]):
        x = 104 + index*117
        active = reveal and index == item["answer"]
        draw.rounded_rectangle((x, y, x+103, y+67), 14, fill=LIME if active else "#292341",
                               outline="#635481")
        write(draw, "ABCD"[index], (x+12, y+29), 15, INK if active else MUTED, "mono")
        symbol(draw, name, x+63, y+34, 16, INK if active else COLORS[SHAPES.index(name)])


def poster(base, item, phase):
    picture = base.copy()
    draw = ImageDraw.Draw(picture)
    x = 51
    reveal = phase == "answer"
    memory = item["type"] == "memory"
    hidden = memory and phase == "solve"

    pill(draw, (x, 136, x+226, 178), LIME)
    write(draw, "PÍLLALO EN 30", (x+18, 149), 22, INK, "mono")
    write(draw, f"RETO {item['number']:03d}", (x, 201), 17, "#d3c0fc", "mono")
    lines = ["AHÍ", "ESTABA."] if reveal else ["¿QUÉ HABÍA", "EN ESA CASILLA?"] if hidden else item["title"]
    for index, line in enumerate(lines):
        write(draw, line, (x, 239 + index*74), 67 if hidden else 83, LIME if index else WHITE)

    draw.rounded_rectangle((61, 429, 615, 953), 31, fill="#161223", outline="#574573", width=2)
    draw.rounded_rectangle((x, 416, 605, 940), 31, fill="#3e3159", outline="#9a80ce", width=2)
    prompt = "Memoriza el tablero." if memory and phase == "look" else item["prompt"]
    if reveal:
        prompt = f"Respuesta  ·  {item['solution']}"
    write(draw, prompt, (x+27, 438), 20, LIME if reveal else WHITE)
    if item["type"] == "sequence":
        for index in range(6):
            px, py = 79+index*82, 561
            draw.rounded_rectangle((px, py, px+72, py+104), 16, fill="#25203b", outline="#6a568b")
            if index == len(item["symbols"]):
                write(draw, "?", (px+36, py+52), 37, CORAL, anchor="mm")
            else:
                name = item["symbols"][index]
                symbol(draw, name, px+36, py+52, 21, COLORS[SHAPES.index(name)])
        options(draw, item, reveal, 734)
    else:
        grid(draw, item, reveal, hidden)
        if memory and (hidden or reveal):
            options(draw, item, reveal, 866)
        else:
            write(draw, "A  ·  B  ·  C  ·  D" if not memory else "MIRA BIEN TODAS LAS CASILLAS",
                  (x+27, 889), 16, "#d5c1ff", "mono")
    return picture


def video_frame(posters, item, second):
    if second >= REVEAL:
        phase = "answer"
    elif item["type"] == "memory" and second < 6:
        phase = "look"
    else:
        phase = "solve"
    picture = posters[phase].copy()
    draw = ImageDraw.Draw(picture)
    if phase == "answer":
        write(draw, "¿Lo pillaste?", (52, 984), 39, LIME)
        write(draw, "Comenta tu tiempo  ↓", (54, 1044), 25, WHITE)
        return picture
    rest = max(0, math.ceil(REVEAL - second))
    if phase == "look":
        rest = math.ceil(6-second)
    color = CORAL if rest <= 5 else LIME
    write(draw, f"{rest:02d}", (52, 966), 64, color, "mono")
    if phase == "look":
        cue = "PARA MEMORIZAR"
    elif rest <= 5:
        cue = "PARA LA SOLUCIÓN"
    elif rest <= 14:
        cue = "¿YA LO TIENES?"
    else:
        cue = "SEGUNDOS"
    write(draw, cue, (162, 990), 21, MUTED, "mono")
    remaining = 6-second if phase == "look" else REVEAL-second
    bar_width = round(545 * remaining / (6 if phase == "look" else REVEAL))
    pill(draw, (54, 1053, 599, 1065), "#4d3d6b")
    if bar_width > 4:
        pill(draw, (54, 1053, 54+bar_width, 1065), color)
    return picture


def soundtrack(path):
    rate = 44100
    samples = array("h")
    notes = (130.81, 155.56, 196.00, 233.08)
    for index in range(rate * DURATION):
        t = index / rate
        beat = t % .5
        base = notes[int(t * 2) % len(notes)]
        groove = .12 * math.exp(-beat*10) * math.sin(math.tau*base*beat)
        click = .035 * math.exp(-beat*38) * math.sin(math.tau*640*beat)
        signal = groove + click
        if 20 <= t < REVEAL:
            pos = t % 1
            signal += .10 * math.exp(-pos*28) * math.sin(math.tau*880*pos)
        if REVEAL <= t < REVEAL+1.5:
            pos = t - REVEAL
            signal += .18 * math.exp(-pos*3.5) * math.sin(math.tau*(523 if pos < .17 else 784)*pos)
        samples.append(round(32767 * signal * min(1, (DURATION-t)*3)))
    import sys
    if sys.byteorder == "big":
        samples.byteswap()
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())


def render_video(item, output, preview=False):
    encoder = shutil.which("ffmpeg")
    if not encoder:
        raise SystemExit("Instala FFmpeg y comprueba que ffmpeg está en el PATH.")
    base = background()
    posters = {phase: poster(base, item, phase) for phase in ("look", "solve", "answer")}
    if preview:
        phase = "look" if item["type"] == "memory" else "solve"
        video_frame(posters, item, 0).save(output.with_suffix(".png"))
    with tempfile.TemporaryDirectory() as workspace:
        audio = Path(workspace) / "audio.wav"
        soundtrack(audio)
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
