"""Calendario reproducible de acertijos. Las pruebas se hacen al crear cada tablero."""

from datetime import date
from itertools import permutations, combinations, product
from math import comb, lcm
from fractions import Fraction
from random import Random
from functools import lru_cache

START = date(2026, 12, 13)
CAT = {
    # título, nivel, pregunta, texto para redes, etiqueta
    "caja": (
        "El último intento",
        3,
        "¿Qué código abre la caja?",
        "El diamante ha desaparecido. ¿Puedes reconstruir la clave con los intentos fallidos del ladrón?",
        "Detectives",
    ),
    "astro": (
        "El mapa perdido",
        2,
        "¿Cuál coincide al girarla, sin reflejos?",
        "Una constelación ha girado. Las otras esconden una trampa. ¿La ves sin girar el móvil?",
        "VisionEspacial",
    ),
    "cafe": (
        "La cuenta pendiente",
        1,
        "¿Cuánto cuesta el último pedido?",
        "Tres recibos, un precio borrado. ¿Cuánto dejarías en la mesa?",
        "CalculoMental",
    ),
    "museo": (
        "Turno de noche",
        2,
        "¿Quién se llevó el cuadro?",
        "Dos testimonios son ciertos. ¿A quién señala tu deducción?",
        "Misterio",
    ),
    "cubo": (
        "La sexta cara",
        2,
        "¿Qué cubo se puede montar?",
        "Dobla el papel con la cabeza. ¿Qué esquina encaja?",
        "RetoEspacial",
    ),
    "urna": (
        "Oro a ciegas",
        3,
        "¿Qué probabilidad hay de sacar dos de oro?",
        "Ya sabes que hay oro. ¿Cuánto cambia eso las probabilidades?",
        "Probabilidad",
    ),
    "ventana": (
        "Luces de madrugada",
        1,
        "¿Qué ventana acaba de encenderse?",
        "Una luz ha cambiado de ventana. ¿Dónde está ahora?",
        "MemoriaVisual",
    ),
    "cine": (
        "Fila de estreno",
        2,
        "¿Quién tiene la butaca marcada?",
        "Las entradas están mezcladas. ¿A quién le toca la butaca marcada?",
        "Logica",
    ),
    "tinta": (
        "No leas tan rápido",
        0,
        "¿Cuántas palabras coinciden con su tinta?",
        "Tu cerebro va a leer antes de mirar. ¿Cuántas coinciden?",
        "Atencion",
    ),
    "puente": (
        "El último tren",
        3,
        "¿Cuánto tardan como mínimo?",
        "Solo hay una linterna y el tren no espera. ¿Qué plan ahorra más tiempo?",
        "Estrategia",
    ),
    "isla": (
        "Aguas sin brújula",
        2,
        "¿En qué isla terminas?",
        "El barco gira y la referencia cambia. ¿Dónde has desembarcado?",
        "Orientacion",
    ),
    "cintas": (
        "A caballo entre dos",
        1,
        "¿Qué palabra cruza la separación?",
        "El mensaje está escondido entre dos palabras. ¿Lo ves?",
        "JuegoDePalabras",
    ),
    "metro": (
        "Cambio de línea",
        2,
        "¿Cuándo coincidirán las salidas?",
        "Dos líneas que salen a distinta hora. ¿Cuándo comparten andén?",
        "Ingenio",
    ),
    "balanza": (
        "El peso del secreto",
        1,
        "¿Cuántas bolas equilibran la última?",
        "Las balanzas están equilibradas. ¿Qué pondrías en la última?",
        "Matematicas",
    ),
    "ruta": (
        "La llave sumergida",
        3,
        "¿Cuál es el peaje mínimo?",
        "Antes de ir al cofre necesitas la llave. ¿Cuánto cuesta tu ruta?",
        "Estrategia",
    ),
    "carrera": (
        "La foto de meta",
        2,
        "¿Quién completó el recorrido en menos tiempo?",
        "Llegar antes y tardar menos son cosas distintas. ¿Quién gana?",
        "CalculoMental",
    ),
    "puertas": (
        "La única salida",
        2,
        "¿Qué puerta abrirías?",
        "Una mentira en cada pareja. ¿Qué puerta eliges?",
        "Deduccion",
    ),
    "fichas": (
        "La última ficha",
        0,
        "¿Cuántas quitas en tu primer turno?",
        "Si te llevas la última, pierdes. Tú empiezas. ¿Qué haces?",
        "Estrategia",
    ),
    "serie": (
        "La máquina de saltos",
        2,
        "¿Qué número falta?",
        "Dos operaciones se turnan. ¿Puedes reconstruir la última?",
        "Patrones",
    ),
    "espejo": (
        "Al otro lado",
        1,
        "¿A qué hora llegas?",
        "Solo tienes el reflejo del reloj y un trayecto por delante. ¿A qué hora llegas?",
        "PensamientoLateral",
    ),
}
LEVELS = ["FÁCIL", "MEDIO", "DIFÍCIL", "MUY DIFÍCIL"]
ABCD = "ABCD"


def check(ok):
    if not ok:
        raise ValueError("El reto no tiene una solución única comprobada")


def hh(m):
    return f"{m//60%24:02d}:{m%60:02d}"


def coordinate(i):
    return ABCD[i % 4] + str(i // 4 + 1)


def score(code, trial):
    return len(set(code) & set(trial)), sum(x == y for x, y in zip(code, trial))


def unique(possible):
    values = list(possible)
    check(len(values) == 1)
    return values[0]


def rotate(p):
    return [[-y, x] for x, y in p]


def rotations(p):
    for i in range(4):
        yield p
        p = rotate(p)


def constellation(r):
    # La estrella y el anillo distinguen inicio y fin. Cada alternativa mide lo mismo.
    p = [[-2, -1], [-1, -2], [0, 0], [2, -1], [2, 1], [0, 2], [-1, 1], [-2, 2]]

    p[2] = [r.choice([-0.42, 0.42, 0]), r.choice([-0.4, 0, 0.4])]
    p[3][1] = r.choice([-1.5, -1, -0.5])
    p[6][1] = r.choice([0.6, 1, 1.3])
    if r.randrange(2):
        p.reverse()
    p = r.choice(list(rotations(p)))
    mirror = [[-x, y] for x, y in p]
    altered = [v[:] for v in p]
    c = next(i for i, (x, y) in enumerate(p) if max(abs(x), abs(y)) < 0.5)
    altered[c][0] += r.choice([-0.78, 0.78])
    if any((x - u) ** 2 + (y - v) ** 2 < 0.60 for (x, y), (u, v) in combinations(altered, 2)):
        return constellation(r)
    a = list(rotations(p))
    forms = [
        r.choice(a[1:]),
        r.choice(list(rotations(mirror))),
        r.choice(list(rotations(altered))),
        r.choice(list(rotations(mirror[::-1]))),
    ]
    r.shuffle(forms)
    return p, forms, unique(i for i, f in enumerate(forms) if f in a)


CODES = ["".join(p) for p in permutations("0123456789", 3)]


def safe(r):
    for _ in range(500):
        code = r.choice(CODES)
        valid = CODES
        clues = []
        for target in r.sample([(1, 0), (1, 1), (2, 0), (0, 0), (2, 1)], 5):
            for _ in range(140):
                g = r.choice(CODES)
                if score(code, g) != target:
                    continue
                new = [v for v in valid if score(v, g) == target]
                if len(new) >= len(valid) or (len(new) == 1 and len(clues) < 4):
                    continue
                valid = new
                clues.append([g, *target])
                break
        if len(clues) == 5 and valid == [code]:
            check(unique(v for v in CODES if all(score(v, g) == (n, k) for g, n, k in clues)) == code)
            return clues, code
    raise ValueError("Sin combinación")


def testimony(r, pairs):
    names = (
        list(ABCD)
        if pairs
        else r.sample(["Nora", "Álex", "Dani", "Leo", "Vera", "Eva", "Hugo", "Mara", "Teo", "Lía"], 4)
    )
    for _ in range(200):
        facts = []
        for i in range(4):
            choices = r.sample(range(4), r.choice([1, 1, 2]))
            positive = r.choice([False, True])
            s = " o ".join(names[q] for q in choices)
            if len(choices) == 2 and not positive:
                s = "Ni " + " ni ".join(names[q] for q in choices)
            elif not positive:
                s = "Descarta " + s if pairs else "No fue " + s
            elif not pairs:
                s = "Fue " + s
            else:
                s = "Salida por " + s
            facts.append([s, [int((j in choices) == positive) for j in range(4)]])
        if len(set(tuple(f[1]) for f in facts)) < 4:
            continue
        truth = list(zip(*(x[1] for x in facts)))

        def ok(t):
            return sum(t) == 2 and (not pairs or t[0] != t[1])

        sol = [i for i, t in enumerate(truth) if ok(t)]
        if len(sol) == 1 and (
            not pairs
            or all(sum(t[0] != t[1] for t in (l[j : j + 2] for l in truth)) >= 2 for j in [0, 2])
        ):
            i = sol[0]
            labels = ["1A", "1B", "2A", "2B"] if pairs else names
            return (
                [[labels[j], f[0]] for j, f in enumerate(facts)],
                names,
                i,
                "Verdad en " + " y ".join(labels[j] for j, t in enumerate(truth[i]) if t),
            )
    raise ValueError("Sin declaraciones")


def cross_time(times):
    @lru_cache(None)
    def cross(group):
        if len(group) <= 2:
            return max(group)
        best = 9999
        for a, b in combinations(group, 2):
            left = tuple(t for t in group if t not in (a, b))
            for back in set(times) - set(left):
                best = min(best, b + back + cross(tuple(sorted((*left, back)))))
        return best

    return cross(tuple(times))


def draw(pool, cycle, seed):
    # Recorre los tableros pequeños sin reposición, sin depender de un estado local.
    items = list(pool)
    Random(seed).shuffle(items)
    return items[cycle % len(items)]


def cinema(r):
    names = r.sample(
        ["Nora", "Iris", "Hugo", "Luz", "Leo", "Dani", "Teo", "Eva", "Sol", "Mara", "Max", "Ana"], 5
    )
    orders = list(permutations(names))
    clues = []

    def clue(text, condition):
        clues.append((text, {n for n, p in enumerate(orders) if condition(p)}))

    a, b, c, d, e = names
    clue(f"{a} y {e} ocupan los extremos", lambda p: {p[0], p[4]} == {a, e})
    for i, j in combinations(range(5), 2):
        u, v = names[i], names[j]
        if j == i + 1:
            clue(f"{u} va justo antes de {v}", lambda p: p.index(v) == p.index(u) + 1)
            clue(f"{v} se sienta junto a {u}", lambda p: abs(p.index(v) - p.index(u)) == 1)
        if j == i + 2:
            clue(f"Hay un sitio entre {u} y {v}", lambda p: abs(p.index(u) - p.index(v)) == 2)
            clue(f"{v} está dos sitios a la derecha de {u}", lambda p: p.index(v) == p.index(u) + 2)
        if j == i + 3:
            clue(f"Hay dos sitios entre {u} y {v}", lambda p: abs(p.index(u) - p.index(v)) == 3)
    # La fila completa debe ser única, y para identificar la butaca hacen falta las tres pistas.
    target = r.randint(1, 3)
    sets = list(combinations(clues, 3))
    r.shuffle(sets)
    for group in sets:
        x, y, z = [g[1] for g in group]
        if x & y & z != {0}:
            continue
        if any(len({orders[j][target] for j in sub}) < 2 for sub in (x & y, y & z, x & z)):
            continue
        check(orders[unique(x & y & z)] == tuple(names))
        rules = [g[0] for g in group]
        r.shuffle(rules)
        return dict(rows=rules, seat=target, names=sorted(names)), names[target], " · ".join(names)
    raise ValueError("Sin combinación de tres pistas")


def translated(k, r, cycle):
    d = {}
    options = None
    note = ""
    if k == "caja":
        d["clues"], ans = safe(r)
        note = "Tres cifras distintas, incluido el posible cero inicial."
    elif k == "astro":
        d["ref"], d["forms"], i = constellation(r)
        ans = ABCD[i]
        note = (
            "Giro de "
            + str(90 * list(rotations(d["ref"])).index(d["forms"][i]))
            + "° en sentido horario."
        )
    elif k in ("museo", "puertas"):
        d["rows"], options, i, note = testimony(r, k == "puertas")
        ans = options[i]
    elif k == "puente":
        a, b, c, h = sorted(r.sample(range(1, 16), 4))
        d["times"] = [a, b, c, h]
        ans = cross_time(d["times"])
        check(ans == min(a + 3 * b + h, 2 * a + b + c + h))
        note = "Minutos, contando los viajes de vuelta."
    elif k == "urna":
        a, b = draw(product(range(2, 8), range(2, 9)), cycle, 733)
        d["balls"] = [a, b]
        total = comb(a + b, 2) - comb(b, 2)
        ans = Fraction(comb(a, 2), total)
        check(ans == Fraction(a - 1, a - 1 + 2 * b))
        note = f"{comb(a,2)} parejas de oro entre {total} posibles."
        opts = [
            Fraction(a, a + b),
            Fraction(a - 1, a + b - 1),
            Fraction(comb(a, 2), comb(a + b, 2)),
            Fraction(1, 2),
            Fraction(a - 1, a + 2 * b),
        ]
        options = r.sample(sorted(set(opts) - {ans}), 3) + [ans]
        r.shuffle(options)
    elif k == "cubo":
        # Normales de la red desplegada. Arriba, frente y derecha deben conservar orientación.
        a, b, c, e, f, g = r.sample(range(1, 7), 6)
        d["net"] = [a, b, c, e, f, g]
        normal = {a: (0, 1, 0), b: (-1, 0, 0), c: (0, 0, 1), e: (1, 0, 0), f: (0, 0, -1), g: (0, -1, 0)}

        def det(t):
            (x, y, z), (u, v, w), (i, j, h) = [normal[q] for q in t]
            return x * (v * h - j * w) - y * (u * h - i * w) + z * (u * j - i * v)

        poss = list(permutations(range(1, 7), 3))
        good = [list(t) for t in poss if det(t) == 1]
        check(len(good) == 24)
        t = r.choice(good)
        forms = [
            t,
            [t[0], t[2], t[1]],
            list(r.choice([s for s in poss if det(s) == 0])),
            list(r.choice([s for s in poss if det(s) == -1 and set(s) != set(t)])),
        ]
        r.shuffle(forms)
        d["cubes"] = forms
        ans = ABCD[unique(i for i, x in enumerate(forms) if x in good)]
        note = f"Arriba {t[0]}, frente {t[1]} y derecha {t[2]}."
    elif k == "metro":
        a, b = r.sample([5, 6, 7, 8, 9, 10, 11, 12, 15], 2)
        t = r.randrange(7 * 60, 19 * 60)
        start = t + r.randint(11, 60)
        u, v = t - (t - start) % a, t - (t - start) % b
        if u == v or lcm(a, b) < 25:
            return translated(k, r, cycle)
        now = max(u, v)
        if now >= min(u + a, v + b):
            return translated(k, r, cycle)
        next_time = next(x for x in range(now + 1, now + 200) if (x - u) % a == (x - v) % b)
        if next_time - now < 16:
            return translated(k, r, cycle)
        ans = hh(next_time)
        d["rows"] = [["Línea A", hh(u), f"{a} min"], ["Línea B", hh(v), f"{b} min"]]
        d["now"] = hh(now)
        note = "Primera salida común posterior a las dos indicadas."
    elif k == "cine":
        d, ans, note = cinema(r)
    elif k == "tinta":
        words = ["ROJO", "AZUL", "VERDE", "ROSA", "ORO"]
        good = r.sample(range(16), r.randint(3, 10))
        d["ink"] = []
        for i in range(16):
            s = r.choice(words)
            t = s if i in good else r.choice([w for w in words if w != s])
            d["ink"].append([s, t])
        ans = sum(x == y for x, y in d["ink"])
        check(ans == len(good))
    elif k == "cafe":
        a, b, c = r.sample(range(2, 10), 3)
        u, v, w = a + b, b + c, 2 * a + c
        d["bills"] = [u, v, w]
        sol = unique(
            (i, j, h)
            for i, j, h in product(range(1, 21), repeat=3)
            if (i + j, j + h, 2 * i + h) == (u, v, w)
        )
        check(sol == (a, b, c))
        ans = a + 2 * b + c
        note = f"Café {a} €, tarta {b} €, té {c} €."
    elif k == "isla":
        dirs = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        while True:
            x, y = r.randrange(4), r.randrange(4)
            start = y * 4 + x
            face = r.randrange(4)
            f = face
            steps = []
            for j in range(5):
                turn = r.choice([-1, 1]) if j else 0
                f = (f + turn) % 4
                dx, dy = dirs[f]
                n = r.randint(1, 2)
                x += n * dx
                y += n * dy
                if not (0 <= x < 4 and 0 <= y < 4):
                    break
                steps.append([turn, n])
            if len(steps) == 5 and y * 4 + x != start:
                break
        d.update(start=start, face=face, steps=steps)
        ans = coordinate(y * 4 + x)
    elif k == "cintas":
        # La longitud de cada fragmento se muestra en el tablero.
        pairs = [
            ("barco", "pausa", 2, 2),
            ("paloma", "pasto", 2, 2),
            ("zapato", "mate", 2, 4),
            ("camino", "cheque", 2, 3),
            ("camisa", "lata", 2, 2),
            ("mantel", "arena", 3, 1),
            ("corona", "vela", 2, 2),
            ("piano", "taquilla", 2, 2),
            ("cocina", "tapa", 2, 2),
            ("amigo", "madre", 2, 2),
            ("abrigo", "tapa", 2, 2),
            ("ventana", "dado", 2, 2),
            ("paleta", "zapato", 2, 2),
            ("cuadro", "saco", 2, 2),
            ("tesoro", "paje", 2, 2),
            ("cola", "gozo", 2, 2),
            ("silla", "taza", 2, 2),
            ("plato", "maza", 2, 2),
            ("canto", "roca", 2, 2),
            ("pelo", "boina", 2, 2),
        ]
        a, b, u, v = pairs[cycle % len(pairs)]
        d.update(pair=[a.upper(), b.upper()], take=[u, v])
        ans = (a[-u:] + b[:v]).upper()
    elif k == "espejo":
        real = r.randrange(12 * 60 // 5) * 5
        travel = r.randint(13, 57)
        d.update(clock=(-real) % 720, travel=travel)
        t = (real + travel) % 720
        ans = f"{t//60 or 12}:{t%60:02d}"
        note = "Formato de doce horas."
    elif k == "fichas":
        n = draw((n for n in range(6, 33) if n % 4 != 1), cycle, 248)
        winning = [True]
        for j in range(1, n + 1):
            winning.append(any(not winning[j - t] for t in range(1, min(3, j) + 1)))
        ans = unique(t for t in (1, 2, 3) if not winning[n - t])
        check(ans == (n - 1) % 4)
        d["qty"] = n
        note = "Deja siempre un múltiplo de cuatro más una."
    elif k == "ventana":
        lit = sorted(r.sample(range(16), 7))
        i = r.choice([i for i in range(16) if i not in lit])
        new = sorted(r.sample(lit, 6) + [i])
        d.update(lit=lit, new=new)
        ans = coordinate(unique(set(new) - set(lit)))
    elif k == "carrera":
        names = r.sample(["Nora", "Eric", "Max", "Elia", "Andrés", "Vera", "Hugo", "Mara"], 4)
        base = r.randrange(8 * 60, 16 * 60)
        while True:
            times = r.sample(range(26, 42), 4)
            starts = [base + 4 * i for i in range(4)]
            ends = [i + j for i, j in zip(starts, times)]
            if len(set(ends)) == 4 and ends.index(min(ends)) != times.index(min(times)):
                break
        d["rows"] = [[n, hh(a), hh(b)] for n, a, b in zip(names, starts, ends)]
        ans = names[times.index(min(times))]
        note = f"{min(times)} minutos."
    elif k == "balanza":
        x, y, z = draw(product(range(2, 6), range(2, 5), range(1, 4)), cycle, 827)
        d["weights"] = [x, y, z]
        ans = y * x + z + x
        note = f"Cada caja pesa {x} bolas y cada cono, {x*y+z}."
    elif k == "ruta":
        edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (1, 4), (2, 5), (3, 4), (3, 5), (4, 6), (5, 6)]
        while True:
            costs = [r.randint(1, 9) for e in edges]

            def paths(v, seen, total):
                if v == 6:
                    if 3 in seen:
                        yield total
                    return
                for (a, b), c in zip(edges, costs):
                    if v in (a, b) and a + b - v not in seen:
                        yield from paths(a + b - v, seen + [a + b - v], total + c)

            values = sorted(paths(0, [0], 0))
            if values[0] != values[1]:
                break
        ans = values[0]
        d["edges"] = [[a, b, c] for (a, b), c in zip(edges, costs)]
    elif k == "serie":
        a = r.randint(1, 9)
        step = r.randint(2, 7)
        inc = r.randint(1, 4)
        seq = [a]
        for i in range(3):
            seq.extend([seq[-1] * 2, seq[-1] * 2 + step + i * inc])
        ans = seq.pop()
        d.update(seq=seq)
        note = f"Sumas de {step}, {step+inc} y {step+2*inc}."
    else:
        raise KeyError(k)
    return d, str(ans), [str(s) for s in options] if options else [], note


@lru_cache(maxsize=256)
def story(day):
    delta = (day - START).days
    cycle, idx = divmod(delta, len(CAT))
    # La permutación de cada bloque desplaza el orden sin amontonar formatos.
    keys = list(CAT)
    if cycle:
        for i in range(0, len(keys), 4):
            group = keys[i : i + 4]
            Random(cycle * 400 + i).shuffle(group)
            keys[i : i + 4] = group
    k = keys[idx]
    title, diff, prompt, caption, tag = CAT[k]
    data, ans, options, note = translated(k, Random(19281 + cycle * 137 + list(CAT).index(k)), cycle)
    return dict(
        type="story",
        scene=k,
        label=title,
        prompt=prompt,
        difficulty=LEVELS[diff],
        solution=ans,
        explanation=note,
        choices=options,
        board=data,
        show_solution=idx in (4, 9, 13, 18),
        voice=k,
        cycle=cycle,
        opening=caption,
        tag=tag,
    )
