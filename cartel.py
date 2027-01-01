"""Escenografía vertical de la edición extrema. El recorte 34,292–669,968 es jugable."""
import math
from PIL import Image
from escenas import Stage, font

WHITE = "#FFFBEF"
LIME = "#D2FF59"
INK = "#11101F"
PANEL = "#211F38"
LINE = "#514F70"
MUTED = "#C7C4DA"
CORAL = "#FF785C"
PALETTES = {
    "cine": ("#77243F", "#FF856E"), "ruta": ("#0D514B", "#65F6D0"),
    "caja": ("#333279", "#B6A1FF"), "astro": ("#253661", "#83DAFF"),
    "museo": ("#66321C", "#FFBB64"), "cafe": ("#6C254D", "#FF98CB"),
    "fichas": ("#254E38", "#A9F692"), "cubo": ("#333779", "#B7B2FF"),
    "puente": ("#164666", "#72E3FF"), "urna": ("#68441B", "#FFCB64"),
}
CX = 341


def backdrop(k):
    import numpy as np
    y,x = np.mgrid[0:1280,0:720]
    shade = np.array(bytes_to_rgb(PALETTES[k][0]))
    dark = np.array([12,11,26])
    fog = np.exp(-((x-250)/510)**2-((y-280)/440)**2)
    rays = (np.cos(24*np.arctan2(y-440,x-350)) > .68)*.08
    grain = np.random.default_rng(42).normal(0,2,(1280,720))
    pixels = dark+(shade-dark)*((.9+rays)*fog)[:,:,None]+grain[:,:,None]
    return Image.fromarray(pixels.clip(0,255).astype('uint8')).resize((1440,2560))


def bytes_to_rgb(c):
    return tuple(bytes.fromhex(c[1:]))


def label(v,x,y,text,n,color=WHITE,width=520,style="b"):
    v.txt(x,y,text,n,color,width,style,"lm")


def base(it):
    k = it["scene"]
    v = Stage(backdrop(k),2)
    accent = PALETTES[k][1]
    v.circ(76,110,23,LIME)
    v.poly([(79,92),(65,112),(75,112),(72,128),(88,106),(79,106)],INK)
    label(v,110,110,"PÍLLALO EN 30",23,WHITE)
    v.box(481,91,144,38,INK,7)
    v.txt(553,110,"EXTREMO",21,accent,130,"m")
    v.txt(CX,187,it["label"].upper(),61,WHITE,583)
    v.txt(CX,249,it["prompt"],32,accent,578)
    v.box(43,297,596,663,INK,28,LINE,1)
    DRAW[k](v,it["board"],accent)
    return v.im.resize((720,1280),Image.Resampling.LANCZOS)


def cine(v,b,a):
    v.path([(86,322),(596,322)],a,3)
    for i in range(7):
        x = 101+80*i
        selected = i == b["seat"]
        seat = LIME if selected else "#BB3647"
        v.box(x-30,352,60,67,seat,14)
        v.box(x-35,398,70,23,seat,8,INK,3)
        v.box(x-26,420,52,5,"#621E31",2)
        v.txt(x,376,"?" if selected else str(i+1),31,INK if selected else WHITE,56)
    v.txt(CX,462,"«A la izquierda» no exige estar al lado.",24,WHITE,536)
    for j in range(3):
        y = 493+135*j
        v.box(65,y,552,117,WHITE,11)
        v.box(65,y,70,117,a,11)
        v.box(110,y,26,117,a,0)
        for t in range(6,113,11):
            v.path([(136,y+t),(136,y+t+5)],INK,2)
        for t in [y,y+117]:
            v.circ(136,t,9,INK)
        for t in [0,1]:
            v.circ(92+17*t,y+43,10,INK)
            v.circ(92+17*t,y+43,4,a)
        v.box(82,y+54,37,25,INK,4)
        v.poly([(121,y+61),(129,y+54),(129,y+78),(121,y+72)],INK)
        for t in range(2):
            label(v,155,y+34+48*t,b["rows"][2*j+t],27,INK,443)
    v.txt(CX,919,"«Entre» indica cuántas personas hay en medio.",22,MUTED,544)


def route(v,b,a):
    v.txt(CX,338,f"Cada giro suma {b['toll']}   ·   No repitas nodos",27,WHITE,543)
    def pos(i):
        return 110+i%4*154, 410+i//4*147
    for i,j,cost in b["edges"]:
        x,y = pos(i)
        u,w = pos(j)
        v.path([(x,y),(u,w)],"#426668",9)
        v.path([(x,y),(u,w)],a,2)
        v.circ((x+u)/2,(y+w)/2,21,INK)
        v.txt((x+u)/2,(y+w)/2,cost,30,WHITE)
    for i in range(16):
        x,y = pos(i)
        if i == b["key"]:
            v.circ(x,y,31,LIME)
            v.circ(x-9,y-4,9,None,INK,5)
            v.path([(x,y-4),(x+18,y-4),(x+18,y+6)],INK,5)
            v.path([(x+10,y-4),(x+10,y+3)],INK,4)
        elif i == 15:
            v.box(x-29,y-23,58,46,a,8)
            v.path([(x-29,y-4),(x+29,y-4)],INK,4)
            v.box(x-6,y-9,12,16,INK,2)
        elif i == 0:
            v.circ(x,y,30,WHITE)
            v.poly([(x-11,y-15),(x+16,y),(x-11,y+15)],INK)
        else:
            v.circ(x,y,12,INK,a,4)
    v.txt(CX,923,"Inicio   →   Llave   →   Cofre",27,a)


def safe(v,b,a):
    v.txt(CX,341,"5 cifras distintas   ·   Puede empezar por 0",27,WHITE,548)
    for x,title in [(215,"INTENTO"),(437,"ACIERTOS"),(557,"EN SITIO")]:
        v.txt(x,405,title,21,MUTED,112,"m")
    for j,(g,h,n) in enumerate(b["clues"]):
        y = 467+80*j
        v.box(65,y-35,550,70,PANEL,11)
        for i,digit in enumerate(g):
            x = 97+59*i
            v.box(x-24,y-27,49,54,INK,7,LINE)
            v.txt(x,y,digit,40,WHITE,48,"m")
        for x,val,color in [(437,h,a),(557,n,LIME)]:
            v.txt(x,y,val,42,color,80,"m")
    v.txt(CX,867,"Aciertos = cifras de la clave",27,a)
    v.txt(CX,912,"Incluyen las que están en su sitio.",25,WHITE)


def stars(v,b,a):
    def disk(x,y,r,pattern):
        for j,row in enumerate(pattern):
            radius = r*(.40+.30*j)
            v.circ(x,y,radius,None,LINE,1.8)
            for i in range(12):
                angle = math.pi*i/6
                px,py = x+radius*math.sin(angle),y-radius*math.cos(angle)
                v.circ(px,py,8 if i in row else 2.8,[LIME,WHITE,a][j] if i in row else LINE)
        v.star(x,y,15,WHITE)
    disk(CX,430,105,b["ref"])
    for i,form in enumerate(b["forms"]):
        x,y = 201+280*(i%2),652+196*(i//2)
        disk(x,y,84,form)
        v.txt(x-105,y-67,"ABCD"[i],30,a)
    v.txt(141,425,"GIRO",25,WHITE,100)
    v.txt(536,425,"SIN ESPEJO",23,WHITE,141)


def museum(v,b,a):
    v.txt(CX,341,"Un culpable   ·   Dos frases ciertas",29,a,548)
    for i,(name,claim) in enumerate(b["rows"]):
        y = 434+117*i
        v.box(64,y-50,554,100,PANEL,14,LINE)
        v.circ(102,y,23,a)
        v.circ(102,y-6,8,INK)
        v.arc(102,y+15,14,180,360,INK,10)
        label(v,145,y-22,name.upper(),21,a)
        label(v,145,y+16,claim,28,WHITE,455)
    v.txt(CX,882,"«O» permite que ambas partes sean ciertas.",24,MUTED,544)
    v.txt(CX,923,"«Miente» = su frase completa es falsa.",24,MUTED,544)


def cafe(v,b,a):
    v.box(67,330,548,494,"#FFF4DB",7)
    for i in range(19):
        v.circ(83+28.6*i,824,8,INK)
    for i,word in enumerate(b["goods"]+["Total"]):
        v.txt(123+109*i,388,word,27,INK,99)
    for i,row in enumerate(b["rows"]):
        y = 474+91*i
        if i == 3:
            v.box(78,y-38,526,76,a,8)
        else:
            for x in range(84,594,15):
                v.path([(x,y-45),(x+7,y-45)],"#968C85",1)
        for j,n in enumerate(row+[str(b["bills"][i])+"€" if i!=3 else "?"]):
            v.txt(123+109*j,y,n if n else "–",37,INK if n or i==3 else "#887E70",98,"m")
    v.txt(CX,875,"Precios enteros distintos de 1 a 12 €.",27,WHITE,543)
    v.txt(CX,921,"Las columnas indican cantidades.",24,a,538)


def tokens(v,b,a):
    v.txt(CX,342,"Tú empiezas   ·   La última pierde",28,WHITE,540)
    for i,n in enumerate(b["piles"]):
        y = 440+i*115
        v.box(65,y-46,552,92,PANEL,12)
        v.txt(100,y,"ABC"[i],33,a)
        for j in range(n):
            x = 149+j*32
            v.box(x-12,y-27,24,54,"#498670",8)
            v.box(x-12,y-29,24,50,a,8)
            v.path([(x-6,y-19),(x-6,y+11)],WHITE,2)
        v.txt(578,y,n,28,WHITE)
    for i,txt in enumerate(["Quita 1, 2 o 3 de una sola fila.",
                            "No repitas la cantidad del rival",
                            "salvo que sea tu única opción.",
                            "Responde con fila y cantidad."]):
        v.txt(CX,767+i*49,txt,28,WHITE if i!=3 else a,542)


def bridge(v,b,a):
    v.txt(CX,344,"Todos a la izquierda   ·   Una linterna",26,WHITE,540)
    for i,t in enumerate(b["times"]):
        x = 118+i*89
        v.circ(x,441,34,a)
        v.txt(x,440,"ABCDEF"[i],33,INK)
        v.txt(x,512,t,34,WHITE)
    v.txt(CX,564,"MINUTOS POR PERSONA",20,MUTED,520,"m")
    for x in (100,582):
        v.box(x-7,607,14,100,a,3)
    v.path([(100,613),(171,651),(253,668),(341,675),(428,668),(510,651),(582,613)],a,3)
    for x in range(115,580,22):
        v.path([(x,675-59*((x-341)/241)**2),(x,698)],a,1)
    v.box(69,695,544,9,a,2)
    v.txt(CX,765,"Parejas prohibidas en ambos sentidos",25,WHITE,533)
    v.txt(CX,825,"    ×    ".join(b["bans"]),39,CORAL,520,"m")
    v.txt(CX,882,"Cruzan 1 o 2 con la linterna.",25,WHITE)
    v.txt(CX,922,"Cuenta el más lento de cada viaje.",25,MUTED,528)


def urn(v,b,a):
    v.txt(CX,352,"Cara → urna A     ·     Cruz → urna B",27,WHITE,540)
    for i in range(2):
        x = 210+i*262
        v.box(x-114,466,228,237,PANEL,62,LINE,3)
        v.box(x-84,431,168,56,a,14)
        v.txt(x,457,"AB"[i],31,INK)
        for j,color in enumerate([a,"#85BEFF"]):
            y = 552+j*81
            v.circ(x-48,y,26,color)
            v.circ(x-55,y-8,8,WHITE)
            v.txt(x+32,y,"×"+str(b["counts"][i*2+j]),32,WHITE)
    for i,t in enumerate(["Moneda justa. Saca dos de esa urna",
                          "al azar y sin devolver la primera.",
                          "Hay al menos una dorada.",
                          "Responde con una fracción."]):
        v.txt(CX,760+i*50,t,27,a if i==2 else WHITE,544)


def cube(v,b,a):
    # La identidad se codifica por color y letra. Solo importa la orientación
    # de la flecha. La letra se mantiene vertical para poder leerla.
    colors = [a,LIME,CORAL,"#61E3EA","#FFD67E","#FF94C8"]
    def tile(x,y,u,w,f,turn):
        def at(i,j):
            return x+u[0]*i+w[0]*j,y+u[1]*i+w[1]*j
        v.poly([at(-.5,-.5),at(.5,-.5),at(.5,.5),at(-.5,.5)],colors[f],INK)
        dx,dy = [(0,-1),(1,0),(0,1),(-1,0)][turn]
        v.poly([at(dx*l-dy*h,dy*l+dx*h) for l,h in
                [(.45,0),(.19,.15),(.19,-.15)]],INK)
        v.txt(*at(-dx*.11,-dy*.11),b["labels"][f],21,INK,34)
    for i,(col,row) in enumerate([(1,0),(0,1),(1,1),(2,1),(3,1),(1,2)]):
        tile(221+80*col,352+80*row,(79,0),(0,79),i,b["arrows"][i])
    v.txt(CX,588,"Números por fuera. Solo giran las flechas.",23,MUTED,540)
    for i,form in enumerate(b["forms"]):
        x,y = 218+270*(i%2),706+167*(i//2)
        u,w,z = (67,32),(-67,32),(0,78)
        tile(x,y-38,u,w,*form[0])
        tile(x-33.5,y+17,u,z,*form[1])
        tile(x+33.5,y+17,(67,-32),z,*form[2])
        v.txt(x-100,y-21,"ABCD"[i],31,a)


DRAW = dict(cine=cine,ruta=route,caja=safe,astro=stars,museo=museum,
            cafe=cafe,fichas=tokens,cubo=cube,puente=bridge,urna=urn)


def overlay(v,it,t,start,stop,subtitle=None):
    a = PALETTES[it["scene"]][1]
    if t < start:
        # La guía recorre las pruebas durante la voz, sin ocultarlas.
        if it["scene"] == "cine":
            j = min(2, int(t*3/start))
            v.box(60,488+j*135,562,127,None,16,LIME,3)
        else:
            y = 333 + 580*t/start
            for x in (51,629):
                v.box(x-3,y-20,6,40,a,3)
        v.txt(CX,1022,subtitle,31,WHITE,573)
        v.box(80,1071,522,5,PANEL,2)
        v.box(80,1071,round(522*t/start),5,a,2)
    elif t < stop:
        seconds = stop-t
        color = CORAL if seconds <= 5 else LIME if seconds <= 10 else a
        v.txt(111,1027,f"{math.ceil(seconds):02}",65,color,100,"m")
        for j in range(30):
            h = 47 if j%5==4 else 32
            v.box(178+15*j,1027-h/2,10,h,color if seconds>j else "#343048",3)
        v.path([(178,1066),(178+14.83*seconds,1066)],color,3)
    else:
        u = t-stop
        if it["show_solution"]:
            if it["scene"] == "cine":
                v.box(60,437,562,48,INK,6)
                for i,name in enumerate(it["board"]["order"]):
                    col = LIME if i == it["board"]["seat"] else WHITE
                    v.txt(101+i*80,462,name,26,col,74)
            v.txt(CX,1007,"Solución   " + it["solution"],35,LIME,565)
            if it["scene"] == "cine":
                v.txt(CX,1064,"¿Qué pista te dio la respuesta?",26,WHITE,562)
                return v.im
            words = it["explanation"].split()
            rows = [""]
            for word in words:
                candidate = (rows[-1]+" "+word).strip()
                if font(23).getlength(candidate) > 558:
                    rows.append(word)
                else:
                    rows[-1] = candidate
            for i,line in enumerate(rows):
                v.txt(CX,1055+i*32,line,23,WHITE,562)
        else:
            v.txt(CX,1018,"¡Tiempo!" if u < 1.4 else "¿Cómo lo has resuelto?",36,a,560)
            if u > 1.4:
                v.txt(CX,1072,"Comenta tu respuesta y sígueme",28,WHITE,563)
    return v.im
