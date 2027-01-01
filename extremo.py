"""Retos extremos reproducibles. Sin dependencias gráficas al comprobar la cola."""
from datetime import date
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations, permutations, product
from math import comb
from random import Random

START = date(2027, 1, 3)
NAMES = "Luz Max Eva Teo Sol Leo Ana Noa Ian Zoe Mia Pau".split()
LETTERS = "ABCD"


def essential(sets, universe, answer, minimum=2):
    """También debe cambiar la respuesta solicitada al retirar cualquier pista."""
    valid = universe.intersection(*sets)
    if len(valid) != 1:
        return None
    for i in range(len(sets)):
        partial = universe.intersection(*sets[:i], *sets[i+1:])
        if len({answer(x) for x in partial}) < minimum:
            return None
    return next(iter(valid))


def cine(r):
    # Cada entrada consta de dos relaciones. Todas tienen que ser necesarias.
    names = r.sample(NAMES, 7)
    positions = list(permutations(range(7)))
    universe = set(range(len(positions)))
    rules = []
    for a, b in combinations(range(7), 2):
        u, v = names[a], names[b]
        if b-a <= 4:
            text = (f"{u} junto a {v}" if b-a == 1 else
                    f"{b-a-1} entre {u} y {v}")
            rules.append((text, {i for i,p in enumerate(positions) if abs(p[a]-p[b]) == b-a}))
        rules.append((f"{u} a la izquierda de {v}",
                      {i for i,p in enumerate(positions) if p[a] < p[b]}))
    for _ in range(5000):
        group = r.sample(rules, 6)
        seat = r.randrange(1, 6)
        if not set(names).issubset(" ".join(t for t,_ in group).split()):
            continue
        if essential([s for _,s in group], universe, lambda i: positions[i].index(seat)) is not None:
            return (dict(names=sorted(names), order=names, seat=seat, rows=[t for t,_ in group]),
                    names[seat], "De izquierda a derecha, " + " · ".join(names) + ".")
    raise ValueError("No hay fila irreducible")


def museum(r):
    names = r.sample(NAMES, 4)
    states = {(c, t) for c in range(4) for t in combinations(range(4), 2)}
    for _ in range(3000):
        sets, rows = [], []
        targets = r.sample(range(4), 4)
        for i, c in enumerate(targets):
            w = r.choice([j for j in range(4) if j != i])
            guilty, honest, both = r.choices([True, False], k=3)
            claim = ("Fue " if guilty else "No fue ") + names[c]
            claim += (" y " if both else " o ") + names[w] + (" acierta" if honest else " miente")
            rows.append([names[i], claim])
            def consistent(s):
                a, b = (s[0] == c) == guilty, (w in s[1]) == honest
                return (i in s[1]) == ((a and b) if both else (a or b))
            sets.append({s for s in states if consistent(s)})
        if not any(" y " in row for _,row in rows) or not any(" o " in row for _,row in rows):
            continue
        result = essential(sets, states, lambda s: s[0])
        if result is not None:
            c, (a,b) = result
            return dict(rows=rows), names[c], f"Solo encaja que {names[a]} y {names[b]} digan la verdad."
    raise ValueError("Declaraciones ambiguas")


@lru_cache(maxsize=1)
def codes():
    return [(''.join(p), sum(1 << int(x) for x in p)) for p in permutations("0123456789", 5)]


def safe(r):
    space = codes()
    for _ in range(500):
        code, mask = r.choice(space)
        clues = []
        for g, m in r.sample(space, 60):
            hits = (mask & m).bit_count()
            right = sum(a == b for a,b in zip(code,g))
            if 2 <= hits <= 4 and right < hits and right <= 2:
                clues.append([g,hits,right])
            if len(clues) == 5:
                break
        if len(clues) != 5 or len(set(''.join(g for g,_,_ in clues))) != 10:
            continue
        rules = [(g, sum(1 << int(x) for x in g), h, n) for g,h,n in clues]
        def fits(s, m, rule):
            g, bits, h, n = rule
            return (m & bits).bit_count() == h and sum(a == b for a,b in zip(s,g)) == n
        candidates = space
        trace = []
        for rule in rules:
            candidates = [(s,m) for s,m in candidates if fits(s,m,rule)]
            trace.append(len(candidates))
            if len(candidates) == 1:
                break
        if len(trace) != 5 or trace[-1] != 1:
            continue
        # Cada fila debe descartar por sí sola al menos otras dos claves.
        for i in range(5):
            others = rules[:i] + rules[i+1:]
            count = 0
            for s,m in space:
                if all(fits(s,m,q) for q in others):
                    count += 1
                    if count >= 3:
                        break
            if count < 3:
                break
        else:
            return dict(clues=clues), code, "Claves posibles tras cada fila: " + " → ".join(map(str,trace)) + "."
    raise ValueError("Clave insuficientemente exigente")


def bill(row, prices):
    return sum(a*b for a,b in zip(row, prices))


def cafe(r):
    # Cuatro incógnitas, tres tickets e integridad de precios.
    goods = r.sample(["Té", "Pan", "Flan", "Café", "Zumo", "Tarta", "Agua", "Pera"], 4)
    prices = list(permutations(range(1,13),4))
    rows = [p for p in product(range(4),repeat=4) if 5 <= sum(p) <= 8 and p.count(0) == 1]
    for _ in range(100):
        p = r.choice(prices)
        receipts = r.sample(rows, 3)
        if any(sum(col) < 2 for col in zip(*receipts)):
            continue
        due = r.sample([1,2,3,4], 4)
        bills = [bill(x,p) for x in receipts]
        sets = [{v for v in prices if bill(x,v) == total} for x,total in zip(receipts,bills)]
        if essential(sets, set(prices), lambda v: bill(due,v), 4) is not None:
            return (dict(goods=goods, rows=[list(q) for q in receipts]+[due], bills=bills),
                    str(bill(due,p)), " · ".join(f"{g} {v} €" for g,v in zip(goods,p)) + ".")
    raise ValueError("Cuenta ambigua")


def routes(node=0, path=(0,)):
    if node == 15:
        yield path
        return
    for dest in (node-4, node+4, node-1, node+1):
        if 0 <= dest < 16 and dest not in path and (abs(dest-node)==4 or node//4==dest//4):
            yield from routes(dest, path+(dest,))


def route(r):
    edges = [(i,j) for i in range(16) for j in (i+1,i+4)
             if j < 16 and (j-i==4 or j//4==i//4)]
    paths = [(p, [tuple(sorted(e)) for e in zip(p,p[1:])],
              sum(b-a != c-b for a,b,c in zip(p,p[1:],p[2:]))) for p in routes()]
    for _ in range(3000):
        key = r.choice([2,3,6,7,8,9,12,13])
        toll = r.randint(2,5)
        weights = {e:r.randint(1,9) for e in edges}
        scores = []
        for p,steps,bends in paths:
            raw = sum(weights[e] for e in steps)
            scores.append((raw + toll*bends,raw,bends,p))
        valid = sorted(q for q in scores if key in q[-1])
        cost,raw,turns,path = valid[0]
        if not (1 <= valid[1][0]-cost <= 2 and turns >= 3 and
                min(scores)[0] < cost and min(q[1] for q in valid) < raw):
            continue
        moves = ''.join({1:"→", -1:"←", 4:"↓",-4:"↑"}[b-a] for a,b in zip(path,path[1:]))
        return (dict(key=key, toll=toll, edges=[[a,b,w] for (a,b),w in weights.items()]),
                str(cost), f"{moves} · {raw} de peajes y {turns} giros de {toll}.")
    raise ValueError("Sin ruta ajustada")


def crossing(times, bans):
    last = (1 << len(times))-1
    queue = [(0,0,0,())]
    visited = set()
    while queue:
        cost,mask,side,path = heappop(queue)
        if mask == last:
            return cost,path
        if (mask,side) in visited:
            continue
        visited.add((mask,side))
        people = [i for i in range(len(times)) if (mask >> i) & 1 == side]
        for n in (1,2):
            for team in combinations(people,n):
                if team in bans:
                    continue
                new = mask ^ sum(1 << i for i in team)
                heappush(queue, (cost+max(times[i] for i in team),new,1-side,path+(team,)))


def bridge(r):
    for _ in range(200):
        times = sorted(r.sample(range(1,25), 6))
        bans = r.sample(list(combinations(range(6),2)),2)
        cost,path = crossing(times,bans)
        if any(crossing(times,[pair])[0] >= cost for pair in bans):
            continue
        letters = 'ABCDEF'
        pair = lambda team: ''.join(letters[i] for i in team)
        plan = ' '.join(('←' if i%2 else '→') + pair(t) for i,t in enumerate(path))
        return dict(times=times,bans=list(map(pair,bans))),str(cost),plan
    raise ValueError("Restricciones redundantes")


@lru_cache(maxsize=8192)
def winning(state, previous):
    if not sum(state):
        return True  # el adversario acaba de retirar la última
    return bool(moves(state,previous))


def moves(state, previous):
    result = []
    for i,n in enumerate(state):
        for take in range(1,min(3,n)+1):
            if take == previous and max(state) > 1:
                continue
            after = list(state)
            after[i] -= take
            if not winning(tuple(sorted(after)),take):
                result.append((i,take))
    return result


@lru_cache(maxsize=1)
def pile_bank():
    bank = [list(p) for p in permutations(range(3,14),3)
            if sum(p) >= 20 and len(moves(p,0)) == 1]
    Random(52347).shuffle(bank)
    return bank


def tokens(cycle):
    bank = pile_bank()
    piles = bank[cycle % len(bank)].copy()
    (i,n), = moves(piles,0)
    left = piles.copy()
    left[i] -= n
    return (dict(piles=piles), LETTERS[i]+str(n),
            "Quedan " + " · ".join(map(str,left)) + f". Sin repetir {n}, el rival no tiene jugada ganadora.")


@lru_cache(maxsize=1)
def urn_bank():
    def both(x,y):
        return Fraction(comb(x,2),comb(x+y,2))

    bank = []
    for a,b,c,d in permutations(range(2,11),4):
        if abs(a/(a+b)-c/(c+d)) < .18 or a+b == c+d or a < c:
            continue
        good = both(a,b)+both(c,d)
        possible = 2-both(b,a)-both(d,c)
        prob = good / possible
        if 30 <= prob.denominator <= 450 and prob.numerator >= 11:
            bank.append(([a,b,c,d],good/2,possible/2))
    Random(5253).shuffle(bank)
    return bank


def urn(cycle):
    bank = urn_bank()
    counts,good,possible = bank[cycle % len(bank)]
    return dict(counts=counts.copy()), str(good/possible), (
        f"P(dos de oro) = {good}. P(al menos una) = {possible}. Divide ambas probabilidades.")


def spin(rings, n):
    return [sorted((p+n)%12 for p in row) for row in rings]


def stars(r):
    while True:
        ref = [sorted(r.sample(range(12),4)) for _ in range(3)]
        if all(len({tuple(spin([row],n)[0]) for n in range(12)}) == 12 for row in ref):
            break
    forms = []
    turns = r.sample([2,3,4,5,7,8,9,10],4)
    correct = r.randrange(4)
    wrong = r.sample(range(3),3)
    for i,n in enumerate(turns):
        form = spin(ref,n)
        if i != correct:
            j = wrong.pop()
            form[j] = spin([form[j]],r.choice([1,-1]))[0]
        forms.append(form)
    return (dict(ref=ref,forms=forms), LETTERS[correct],
            f"Gira los tres anillos juntos {30*turns[correct]}° en sentido horario.")


# Vecinos de cada cara en el orden superior, derecha, inferior e izquierda
# de la red desplegada. En cada vista las flechas se mueven con el cubo.
NEIGHBORS = [(4,3,2,1),(0,2,5,4),(0,3,5,1),(0,4,5,2),(0,1,5,3),(2,3,4,1)]


def views(arrows):
    for front, ring in enumerate(NEIGHBORS):
        for i,top in enumerate(ring):
            right = ring[(i+1)%4]
            yield [[face,(arrows[face]-NEIGHBORS[face].index(up))%4]
                   for face,up in [(top,NEIGHBORS[top][(NEIGHBORS[top].index(front)+2)%4]),(front,top),(right,top)]]


def cube(r):
    arrows = r.choices(range(4),k=6)
    valid = list(views(arrows))
    forms = r.sample(valid,4)
    correct = r.randrange(4)
    wrong = r.sample(range(3),3)
    for i,form in enumerate(forms):
        if i != correct:
            face = form[wrong.pop()]
            face[1] = (face[1]+r.choice([1,3]))%4
    labels = r.sample("123456",6)
    note = "Arriba, frente y derecha: " + " · ".join(labels[f]+"↑→↓←"[a] for f,a in forms[correct]) + "."
    return dict(labels=labels,arrows=arrows,forms=forms), LETTERS[correct],note


# El guion grabado de cada escena sigue siendo válido. Las condiciones
# adicionales permanecen visibles durante los treinta segundos completos.
CATALOG = {
    "cine": (cine, "Fila fantasma", "¿Quién ocupa la butaca marcada?",
             "Tres entradas rotas, siete butacas. Cada entrada conserva dos pistas. ¿A quién le toca el asiento marcado?", "Deduccion"),
    "ruta": (route, "Peaje de medianoche", "¿Cuánto cuesta la ruta más barata?",
             "Un giro puede costar más que un desvío. Recoge la llave y llega al cofre por el mínimo coste.", "Estrategia"),
    "caja": (safe, "La quinta cifra", "¿Qué clave abre la caja?",
             "Cinco intentos, cinco cifras y una única clave. ¿Qué código abre la caja?", "Logica"),
    "astro": (stars, "Órbita falsa", "¿Qué mapa conserva las tres órbitas?",
              "En tres mapas hay un anillo desfasado. ¿Cuál puedes superponer al original con un solo giro?", "VisionEspacial"),
    "museo": (museum, "La coartada", "¿Quién robó el cuadro?",
              "Solo dos testigos dicen la verdad y unos hablan de otros. ¿Quién se llevó el cuadro?", "Misterio"),
    "cafe": (cafe, "La cuenta oculta", "¿Cuánto cuesta el pedido final?",
             "Cuatro precios distintos ocultos en tres recibos. ¿Cuánto hay que pagar por el último pedido?", "Ingenio"),
    "fichas": (tokens, "Última jugada", "¿De qué fila quitas y cuántas?",
               "Tres filas, nueve jugadas y una sola victoria segura. ¿Qué fichas retiras para ganar?", "Estrategia"),
    "cubo": (cube, "El dado imposible", "¿Qué cubo conserva las tres flechas?",
             "Las caras encajan en los cuatro cubos. Tres tienen una flecha mal orientada. ¿Cuál es el auténtico?", "VisionEspacial"),
    "puente": (bridge, "El último tren", "¿En cuántos minutos cruzan todos?",
               "Seis viajeros, una linterna y dos parejas que no pueden cruzar juntas. ¿Cuál es el tiempo mínimo?", "Estrategia"),
    "urna": (urn, "Oro a ciegas", "¿Qué probabilidad hay de dos oros?",
             "Una moneda decide la urna. Saber que salió oro cambia las probabilidades. ¿Cuánto exactamente?", "Probabilidad"),
}


def edition(day):
    delta = (day-START).days
    cycle, index = divmod(delta, len(CATALOG))
    order = list(CATALOG)
    # Alternar familias y evitar repeticiones cercanas entre bloques.
    if cycle:
        for i in (0,5):
            part = order[i:i+5]
            Random(1348*cycle+i).shuffle(part)
            order[i:i+5] = part
    k = order[index]
    build,title,prompt,caption,tag = CATALOG[k]
    if k in ("urna", "fichas"):
        board,answer,note = build(cycle)
    else:
        rng = Random(day.toordinal())
        for attempt in range(4):
            try:
                board,answer,note = build(rng)
                break
            except ValueError:
                if attempt == 3:
                    raise
    choices = []
    if k in ("astro","cubo"):
        choices = list(LETTERS)
    elif k == "cine":
        choices = board["names"]
    elif k == "museo":
        choices = [row[0] for row in board["rows"]]
    return dict(type="story", extreme=True, scene=k, voice=k, cycle=cycle,
                label=title, prompt=prompt, opening=caption, tag=tag, board=board,
                choices=choices, solution=answer, explanation=note,
                difficulty="EXTREMO", show_solution=(delta+cycle)%5 == 0)
