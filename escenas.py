"""Escenografía de los retos narrados. Una composición 9:16 y una vista web por caso."""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
import random, math, os
from pathlib import Path
from casos import ABCD, CAT

W, H = 720, 1280
C = "#fff6e3"
G = "#f8c56d"
M = "#76f1d8"
P = "#ff785f"
I = "#131b2b"
B = "#10152b"
INK = {"ROJO": "#ff5051", "AZUL": "#4f9bff", "VERDE": "#69e682", "ROSA": "#ff9bde", "ORO": "#ffcf52"}
PALETTES = [
    ("#223b40", "#080f17", G),
    ("#332662", "#090a20", M),
    ("#4b2940", "#160f20", "#ffbe8e"),
    ("#153959", "#08101c", "#8ce4fc"),
    ("#244643", "#08151e", "#9df2c6"),
]


def palette(k):
    return PALETTES[list(CAT).index(k) % 5]


@lru_cache(maxsize=180)
def font(n, style="b"):
    name = {"b": "Sans-Bold", "r": "Sans", "m": "SansMono-Bold", "s": "Serif-Bold"}[style]
    return ImageFont.truetype(
        str(Path(os.getenv("RETO_FONT_DIR", "/usr/share/fonts/truetype/dejavu")) / f"DejaVu{name}.ttf"),
        n,
    )


class Stage:
    def __init__(self, img, scale=1):
        self.im = img
        self.z = scale
        self.d = ImageDraw.Draw(img)

    def xy(self, arr):
        return tuple(round(x * self.z) for x in arr)

    def txt(self, x, y, t, n=30, fill=C, width=605, style="b", a="mm"):
        t = str(t)
        n = int(n)
        while n > 10 and font(n * self.z, style).getlength(t) > width * self.z:
            n -= 1
        self.d.text(self.xy((x, y)), t, font=font(n * self.z, style), fill=fill, anchor=a)

    def box(self, x, y, w, h, fill, rad=12, line=None, lw=1):
        self.d.rounded_rectangle(
            self.xy((x, y, x + w, y + h)),
            rad * self.z,
            fill=fill,
            outline=line,
            width=max(1, int(lw * self.z)),
        )

    def circ(self, x, y, r, fill, line=None, lw=1):
        self.d.ellipse(
            self.xy((x - r, y - r, x + r, y + r)),
            fill=fill,
            outline=line,
            width=max(1, int(lw * self.z)),
        )

    def path(self, pts, col, w=2):
        self.d.line([self.xy(p) for p in pts], fill=col, width=round(w * self.z), joint="curve")

    def poly(self, pts, col, line=None):
        self.d.polygon([self.xy(p) for p in pts], fill=col, outline=line)

    def star(self, x, y, n, col=G, r=0.45, points=5):
        self.poly(
            [
                (
                    x + n * (r if j % 2 else 1) * math.sin(j * math.pi / points),
                    y - n * (r if j % 2 else 1) * math.cos(j * math.pi / points),
                )
                for j in range(2 * points)
            ],
            col,
        )

    def arc(self, x, y, n, a, b, c, w):
        self.d.arc(self.xy((x - n, y - n, x + n, y + n)), a, b, fill=c, width=max(1, self.z * w))


def backdrop(k):
    top, bot, accent = palette(k)
    buf = Image.new("RGB", (144, 256))
    t = bytes.fromhex(top[1:])
    b = bytes.fromhex(bot[1:])
    for y in range(256):
        for x in range(144):
            v = math.exp(-(((x - 69) / 87) ** 2) - ((y - 68) / 95) ** 2)
            buf.putpixel((x, y), tuple(round(i + (j - i) * v) for i, j in zip(b, t)))
    return buf.resize((W * 2, H * 2), Image.Resampling.BICUBIC)


def base(item, phase="solve"):
    if item.get("extreme"):
        from cartel import base as extreme_base
        return extreme_base(item)
    k = item["scene"]
    d = item["board"]
    accent = palette(k)[2]
    rng = random.Random(k)
    v = Stage(backdrop(k), 2)
    txt, box, circ, path = v.txt, v.box, v.circ, v.path
    if k == "astro":
        for _ in range(620):
            x, y = rng.randint(0, 719), rng.randint(0, 1279)
            circ(
                x, y, rng.choice([0.55, 0.65, 0.85, 1.3]), rng.choice(["#645f97", "#797ab6", "#4a4878"])
            )
        for x, y, n in [
            (118, 337, 8),
            (587, 426, 12),
            (153, 468, 6),
            (635, 283, 4),
            (73, 848, 6),
            (604, 930, 6),
            (147, 1010, 7),
        ]:
            v.star(x, y, n, "#a899e8", 0.23, 4)
        for x in (4, 716):
            for r in (160, 179, 187):
                v.arc(x, 375, r, 0, 360, "#373261", 1)
    else:
        if k == "caja":
            for y in range(930, 1280, 38):
                path([(0, y), (720, y)], "#1b302f", 0.7)
            for x in range(8, 720, 38):
                path([(x, 930), (x, 1280)], "#1b302f", 0.7)
        for i in range(2500):
            x = rng.randint(0, W)
            y = rng.randint(0, H)
            circ(x, y, 0.5, "#385052" if k == "caja" else "#41384d")
    # El margen inferior queda libre para los controles de los reproductores.
    circ(73, 119, 17, None, accent, 3)
    path([(73, 119), (73, 108)], accent, 3)
    path([(67, 96), (79, 96)], accent, 4)
    path([(86, 105), (91, 100)], accent, 3)
    txt(105, 119, "PÍLLALO EN 30", 20, C, 280, "b", "lm")
    w = font(16).getlength(item["difficulty"]) + 33
    box(650 - w, 100, w, 38, accent, 19)
    txt(650 - w / 2, 119, item["difficulty"], 16, I)
    txt(351, 200, item["label"].upper(), 50, C, 610)
    txt(351, 259, item["prompt"], 29, accent, 602)

    def pane(x, y, w, h, color="#121c2d", edge="#4b5474", rad=18):
        box(x + 3, y + 6, w, h, "#080f1c", rad)
        box(x, y, w, h, color, rad, edge, 2)

    def label(x, y, t, col=accent):
        circ(x, y, 21, col)
        txt(x, y, t, 24, I, 38)

    def line(y, t, n=27, c=C, width=538):
        txt(350, y, t, n, c, width)

    def code(x, y, s, bright=False):
        for j, z in enumerate(s):
            a = x + j * 55
            box(a, y, 47, 51, "#20363b", 7, "#507377")
            txt(a + 23, y + 24, z, 37, M if bright else C, 42, "m")

    if k == "caja":
        # Caja de acero, rueda con estrías, diamante tallado y banda policial
        pane(66, 320, 568, 182, "#23373c", "#607a79")
        for a in (82, 618):
            for b in (336, 484):
                circ(a, b, 5, "#95a7a5")
                path([(a - 3, b), (a + 3, b)], I, 2)
        box(91, 337, 520, 146, "#12272c", 14, "#4c6464", 3)
        circ(187, 410, 62, "#142126", "#79918c", 4)
        for j in range(40):
            a = math.tau * j / 40
            path(
                [(187 + r * math.cos(a), 410 + r * math.sin(a)) for r in (49 if j % 5 else 43, 54)],
                G if j % 5 == 0 else "#bdc8b7",
                2,
            )
        circ(187, 410, 34, "#46605e", "#adc3bb", 3)
        circ(187, 410, 24, "#1e3437", "#607877", 2)
        path([(187, 410), (201, 394)], C, 4)
        v.poly([(179, 340), (195, 340), (187, 352)], P)
        txt(374, 363, "ACCESO BLOQUEADO", 16, P, 220, "m")
        code(295, 383, "???", True)
        txt(374, 458, "3 CIFRAS DISTINTAS", 15, C, 236, "m")
        points = [
            (485, 400),
            (505, 378),
            (552, 378),
            (572, 400),
            (529, 448),
            (512, 400),
            (546, 400),
            (529, 378),
        ]
        for idx, col in [
            ([0, 5, 4], "#68989d"),
            ([5, 6, 4], "#a4e0df"),
            ([6, 3, 4], "#3b838e"),
            ([0, 1, 7, 5], "#e9ffff"),
            ([7, 2, 3, 6], "#89bcce"),
            ([5, 7, 6], "#c5effa"),
        ]:
            v.poly([points[i] for i in idx], col, "#f1ffff")
        v.star(564, 378, 13, C, 0.22, 4)
        pane(66, 530, 568, 393, "#f8eaca", "#ffefcd", 9)
        box(282, 517, 138, 26, "#b9a17c", 2)
        for x, t in [(189, "INTENTO"), (382, "ACERTADAS"), (541, "EN SU SITIO")]:
            txt(x, 576, t, 19, "#73372b", 150, "m")
        for j, (s, n, p) in enumerate(d["clues"]):
            y = 621 + j * 60
            path([(89, y - 29), (609, y - 29)], "#c8b893", 1)
            txt(191, y, s[0] + " " + s[1] + " " + s[2], 33, I, 160, "m")
            txt(381, y, n, 31, I, 100, "m")
            txt(542, y, p, 31, I, 100, "m")
        line(895, "«Acertadas» incluye las que están en su sitio.", 19, "#774339", 526)
    elif k == "astro":

        def sky(x, y, w, h, points, tag=""):
            pane(x, y, w, h, "#141431", "#726999" if tag else "#dbbd79", 22)
            if tag:
                label(x + 32, y + 33, tag, "#cbc0ff")
            cx = x + w / 2 + (12 if tag else 0)
            cy = y + h / 2
            size = 36.5 if tag else 43
            for _ in range(56):
                circ(rng.randint(x + 13, x + w - 13), rng.randint(y + 14, y + h - 14), 0.9, "#514970")
            pts = [(cx + u * size, cy + z * size) for u, z in points]
            path(pts, "#303860", 8)
            path(pts, "#abbff3", 3.3)
            for a, b in pts[1:-1]:
                circ(a, b, 7, "#474b82")
                circ(a, b, 4.6, "#effaff")
            a, b = pts[0]
            v.star(a, b, 15, "#ffcf64")
            a, b = pts[-1]
            circ(a, b, 8, "#101334", M, 3)

        sky(216, 299, 268, 237, d["ref"])
        for x, dr in ((135, 1), (565, -1)):
            v.arc(x, 409, 44, -75, 207, "#b1a4e6", 3)
            v.poly([(x - 44, 379), (x - 25, 389), (x - 41, 400)], "#b1a4e6")
        for i, p in enumerate(d["forms"]):
            sky(63 + 293 * (i % 2), 553 + 205 * (i // 2), 283, 192, p, ABCD[i])
    elif k in ("museo", "puertas"):
        line(
            345, "Solo dos dicen la verdad" if k == "museo" else "Una verdad por pareja de carteles", 30
        )
        for j, (a, b) in enumerate(d["rows"]):
            y = 430 + 116 * j + (22 if j >= 2 and k == "puertas" else 0)
            pane(65, y - 47, 568, 94, "#152239", "#536380")
            box(80, y - 32, 131, 64, accent, 11)
            txt(145, y, a, 25, I, 116)
            txt(422, y, b, 31, C, 379)
        line(905, "Un solo culpable" if k == "museo" else "Parejas 1A + 1B   /   2A + 2B", 24, accent)
    elif k == "cubo":

        def face(x, y, n):
            box(x - 40, y - 40, 80, 80, C, 6)
            txt(x, y, n, 42, I)

        for (x, y), n in zip(
            [(300, 347), (216, 431), (300, 431), (384, 431), (468, 431), (300, 515)], d["net"]
        ):
            face(x, y, n)
        for i, (top, front, right) in enumerate(d["cubes"]):
            x, y = 218 + 285 * (i % 2), 667 + 187 * (i // 2)
            pane(x - 155, y - 90, 268, 174)
            label(x - 122, y - 55, ABCD[i])
            for pts, co in [
                ([(0, 0), (-61, -32), (0, -64), (61, -32)], C),
                ([(0, 0), (-61, -32), (-61, 36), (0, 69)], "#9dd5cf"),
                ([(0, 0), (61, -32), (61, 36), (0, 69)], "#6cb0be"),
            ]:
                v.poly([(x + u, y + w) for u, w in pts], co, B)
            for a, b, n in [(0, -32, top), (-30, 18, front), (30, 18, right)]:
                txt(x + a, y + b, n, 28, I)
    elif k in ("ventana", "isla", "tinta"):
        line(
            345,
            {
                "ventana": "Memoriza las luces" if phase == "look" else "¿Dónde hay una luz nueva?",
                "isla": "Avanza primero. Luego gira 90° y avanza.",
                "tinta": "La palabra y su color deben coincidir.",
            }[k],
            23,
        )
        for i in range(16):
            x = 161 + 126 * (i % 4)
            y = 450 + 105 * (i // 4)
            if i < 4 and k != "tinta":
                txt(x, 385, ABCD[i], 22)
            if not i % 4 and k != "tinta":
                txt(72, y, i // 4 + 1, 22)
            if k == "isla":
                box(x - 59, y - 49, 118, 98, "#163453", 10, "#306389")
                if i == d["start"]:
                    txt(x, y, "↑→↓←"[d["face"]], 59, G)
                else:
                    circ(x, y, 27, "#ddc27d", "#ffe4a0", 3)
                    circ(x - 4, y - 4, 17, "#558d65")
                    circ(x + 3, y - 9, 11, "#74b272")
            elif k == "ventana":
                lit = i in d["lit" if phase == "look" else "new"] and phase != "mask"
                box(x - 53, y - 44, 106, 88, "#f9d171" if lit else "#111729", 9, "#8c94ad", 3)
                path([(x, y - 44), (x, y + 44)], "#454352", 5)
                path([(x - 53, y), (x + 53, y)], "#454352", 5)
            else:
                box(x - 60, y - 45, 120, 90, "#101524", 9)
                s, t = d["ink"][i]
                txt(x, y, s, 26, INK[t], 111)
        if k == "isla":
            line(
                862,
                "     ".join(
                    ("↑" if i == 0 else "D" if a == 1 else "I") + " " + str(n)
                    for i, (a, n) in enumerate(d["steps"])
                ),
                30,
                accent,
            )
            line(916, "I = izquierda    D = derecha    •    Responde A1–D4", 20)
        elif k == "ventana":
            line(894, "Responde con la letra y el número de la casilla", 24, accent)
        else:
            line(894, "Cuenta solo las 16 casillas", 25, accent)
    elif k == "cine":
        line(343, "  ·  ".join(d["names"]), 26, accent)
        for i in range(5):
            x = 126 + 112 * i
            box(x - 45, 407, 90, 110, accent if i == d["seat"] else "#a64057", 18)
            box(x - 50, 490, 100, 39, "#763046", 13)
            txt(x, 454, "?" if i == d["seat"] else str(i + 1), 32, I if i == d["seat"] else C)
        for j, t in enumerate(d["rows"]):
            pane(68, 579 + j * 109, 565, 92)
            line(625 + j * 109, t, 27, C, 526)
        line(935, "Izquierda y derecha según ves la pantalla", 20, accent)
    elif k == "puente":
        line(350, "Cada persona tarda…", 25, accent)
        path([(68, 571), (631, 571)], G, 6)
        for j, t in enumerate(d["times"]):
            x = 139 + 140 * j
            circ(x, 441, 21, accent)
            box(x - 24, 470, 48, 53, accent, 15)
            for a in (-1, 1):
                path([(x, 502), (x + a * 19, 559)], accent, 13)
            txt(x, 616, str(t) + " min", 25)
        pane(72, 681, 554, 228)
        for j, t in enumerate(
            [
                "Cruzan una o dos personas.",
                "La linterna va y vuelve con ellas.",
                "En pareja cuenta el tiempo mayor.",
            ]
        ):
            line(732 + 62 * j, t, 26, accent if j == 2 else C, 515)
    elif k == "urna":
        a, b = d["balls"]
        pane(74, 332, 552, 302)
        for i, (n, co) in enumerate(((a, G), (b, "#98a9c5"))):
            for j in range(n):
                x = 350 + (j - (n - 1) / 2) * 61
                y = 399 + 100 * i
                circ(x, y, 26, co)
                circ(x - 7, y - 10, 6, C)
        line(585, f"{a} de oro    ·    {b} de plata", 28)
        line(702, "Sacas dos al azar, sin devolverlas.", 26)
        line(751, "Al menos una es de oro.", 27, accent)
        for i, t in enumerate(item["choices"]):
            x, y = 209 + i % 2 * 276, 828 + i // 2 * 87
            pane(x - 127, y - 32, 251, 68)
            label(x - 89, y, ABCD[i])
            txt(x + 24, y, t, 29)
    elif k in ("metro", "carrera"):
        metro = k == "metro"
        line(343, "Ahora son las " + d["now"] if metro else "Cronometraje individual", 29, accent)
        pane(62, 398, 576, 418)
        for x, t in zip(
            (169, 345, 534), ("TREN", "SALIÓ", "CADA") if metro else ("CICLISTA", "SALIDA", "META")
        ):
            txt(x, 448, t, 23, accent, 155, "m")
        for j, row in enumerate(d["rows"]):
            y = 532 + j * (159 if metro else 78)
            path([(89, y - 38), (611, y - 38)], "#425474", 2)
            for x, t in zip((169, 345, 534), row):
                txt(x, y, t, 31, C, 155, "m")
        line(
            887, "Salen con frecuencia constante." if metro else "Todos recorren la misma distancia.", 25
        )
    elif k == "espejo":
        x, y = 350, 567
        circ(x, y, 213, C, accent, 8)
        circ(x, y, 196, None, I, 2)
        for i in range(60):
            a = i * math.tau / 60
            path(
                [(x + j * math.sin(a), y - j * math.cos(a)) for j in (187, 165 if not i % 5 else 179)],
                I,
                5 if not i % 5 else 2,
            )
        for h, m, col, w in [(d["clock"] / 720, 115, I, 16), (d["clock"] / 60, 154, "#b64626", 9)]:
            path([(x, y), (x + m * math.sin(h * math.tau), y - m * math.cos(h * math.tau))], col, w)
        circ(x, y, 12, G, I, 3)
        line(851, "REFLEJO   ·   " + str(d["travel"]) + " MIN DE VIAJE", 25, accent)
        line(904, "Responde en formato de 12 horas.", 23)
    elif k == "ruta":
        pts = [(350, 365), (175, 507), (525, 507), (350, 624), (175, 745), (525, 745), (350, 885)]
        for a, b, t in d["edges"]:
            x, y = pts[a]
            u, w = pts[b]
            path([(x, y), (u, w)], "#97a3cb", 5)
            circ((x + u) / 2, (y + w) / 2, 21, C)
            txt((x + u) / 2, (y + w) / 2, t, 23, I)
        for j, (x, y) in enumerate(pts):
            circ(x, y, 41, accent if j in (0, 3, 6) else "#202e4c", C, 2)
            txt(
                x,
                y,
                ["SALIDA", "A", "B", "LLAVE", "C", "D", "COFRE"][j],
                20,
                I if j in (0, 3, 6) else C,
                69,
            )
        line(956, "Sin repetir nodos. Tramos en ambos sentidos.", 21)
    elif k == "cafe":
        pane(80, 338, 540, 561, "#fbebd2", "#e4bf93")
        line(396, "CAFÉ  DE  LA  PLAZA", 27, "#733d35")
        for j, (s, n) in enumerate(
            zip(
                ["Café + tarta", "Tarta + té", "2 cafés + té", "Café + 2 tartas + té"],
                d["bills"] + ["?"],
            )
        ):
            y = 495 + j * 103
            path([(103, y - 51), (594, y - 51)], "#d2ac8a", 2)
            txt(118, y, s, 26, I, 361, "b", "lm")
            txt(539, y, str(n) + " €", 29, "#ae372b", 106, "m")
        line(858, "Todos los productos mantienen su precio.", 19, "#703530", 482)
    elif k == "balanza":
        x, y, z = d["weights"]
        for j, (left, right) in enumerate([("B", "o" * x), ("T", "B" * y + "o" * z), ("TB", "?")]):
            h = 399 + j * 191
            for at, s in [(205, left), (493, right)]:
                for i, u in enumerate(s):
                    a = at + (i - (len(s) - 1) / 2) * 33
                    if u == "B":
                        box(a - 14, h - 16, 28, 32, G, 3)
                    if u == "T":
                        v.poly([(a - 19, h + 16), (a, h - 22), (a + 19, h + 16)], M)
                    if u == "o":
                        circ(a, h + 2, 14, P)
                    if u == "?":
                        txt(a, h - 3, u, 42)
                path([(at - 110, h + 26), (at + 110, h + 26)], C, 5)
            path([(194, h + 36), (505, h + 36)], "#9eb0ca", 5)
            v.poly([(323, h + 78), (350, h + 37), (377, h + 78)], C)
        line(922, "Responde en bolas rojas", 27, accent)
    elif k == "fichas":
        line(361, str(d["qty"]) + " FICHAS", 37, accent)
        for j in range(d["qty"]):
            x = 135 + 61 * (j % 8)
            y = 454 + j // 8 * 64
            circ(x, y, 25, "#bc7549", C, 2)
            circ(x, y, 18, G)
        pane(71, 719, 558, 206)
        for j, t in enumerate(
            [
                "Tú empiezas. Retira 1, 2 o 3.",
                "Tu rival también juega perfecto.",
                "Pierde quien retire la última.",
            ]
        ):
            line(765 + 57 * j, t, 26, accent if j == 2 else C)
    elif k == "serie":
        for j, n in enumerate(d["seq"] + ["?"]):
            x = 191 + 158 * (j % 3)
            y = 409 + 133 * (j // 3)
            if j == 6:
                x = 350
            pane(x - 65, y - 50, 130, 100)
            txt(x, y, n, 37, accent if j == 6 else C, 114, "m")
        line(797, "Alterna × 2 con una suma.", 29, accent)
        line(854, "Lo que sumas aumenta siempre lo mismo.", 23)
        line(910, "Lee cada fila de izquierda a derecha.", 21)
    elif k == "cintas":
        for j, (s, n) in enumerate(zip(d["pair"], d["take"])):
            y = 435 + j * 218
            pane(70, y - 84, 560, 175)
            line(y - 21, s, 55, accent, 509)
            line(y + 44, ("Últimas " if not j else "Primeras ") + str(n) + " letras", 22)
        n = sum(d["take"])
        for j in range(n):
            box(322 + (j - (n - 1) / 2) * 72, 818, 56, 68, None, 9, accent, 2)
    else:
        raise KeyError(k)
    txt(350, 1156, "@pillaloen30", 22, "#abb5c7", 340, "m")
    return v.im.resize((W, H), Image.Resampling.LANCZOS)
