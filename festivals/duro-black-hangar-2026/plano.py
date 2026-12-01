#!/usr/bin/env python3
"""Plano del Duro / Black Hangar (v3, 01-12-2026): passada de qualitat «per imprimir».
Coordenades = píxels del PDF tècnic (CFA 1.0) retallat i escalat a 2000 px d'ample (x est, y sud, ~7,8 px/m, nord amunt).
La geometria NO es mou: l'app georeferencia amb punts fixos (escenari 660,822 · entrada 1560,935 · acreditacions 1752,882 ·
sortida A3 1430,400 · box media 445,1200). Contingut decidit per en Pau (01-12): carpa, foodtrucks, entrada, sortida,
emergències, acreditacions, box media (una caseta), pòrtic de Can Guitet, estructures, bosc, carreteres i passarel·la.
Ús: python3 plano3.py <carpeta img del festival> <sortida.svg>"""
import base64, io, math, random, sys, pathlib
from fontTools import subset
from fontTools.ttLib import TTFont

IMG = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
VB = (300, 10, 1880, 1540)  # x, y, amplada, alçada (≈1,22 : 1)
X0, Y0, W, H = VB; X1, Y1 = X0 + W, Y0 + H

BG, INK, MUTED, RULE, RED = '#050608', '#f5f5f5', '#9a9ca2', '#2a2c31', '#ff2d3f'
FIELD = '#111215'       # terra del recinte (zona «encesa»)
FOREST = '#0a0b0d'      # massa d'arbres
CANOPY = '#1c1e22'      # copes
ROADC = '#16171a'       # asfalt
GRAVEL = '#1c1d21'      # camí de grava
DETAIL = '#6b6e75'      # estructures / detalls
CABIN = '#1f2125'

out, texts, defs = [], [], []
def add(s): out.append(s)
def f(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
def pts(P): return ' '.join(f'{f(x)},{f(y)}' for x, y in P)
def T(x, y, s, cls, anchor='start', rot=None):
    texts.append((cls, s))
    tr = f' transform="rotate({f(rot)} {f(x)} {f(y)})"' if rot is not None else ''
    a = '' if anchor == 'start' else f' text-anchor="{anchor}"'
    add(f'<text x="{f(x)}" y="{f(y)}" class="{cls}"{a}{tr}>{s}</text>')
def TP(pid, s, cls, off='50%', dy=0):
    texts.append((cls, s))
    add(f'<text class="{cls}" dy="{dy}"><textPath href="#{pid}" startOffset="{off}" text-anchor="middle">{s}</textPath></text>')
def smooth(P, closed=False):
    P = list(P)
    Q = ([P[-1]] + P + P[:2]) if closed else ([P[0]] + P + [P[-1]])
    d = f'M{f(P[0][0])},{f(P[0][1])}'
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i-1], Q[i], Q[i+1], Q[i+2]
        c1 = (p1[0] + (p2[0]-p0[0])/6, p1[1] + (p2[1]-p0[1])/6)
        c2 = (p2[0] - (p3[0]-p1[0])/6, p2[1] - (p3[1]-p1[1])/6)
        d += f' C{f(c1[0])},{f(c1[1])} {f(c2[0])},{f(c2[1])} {f(p2[0])},{f(p2[1])}'
    return d + (' Z' if closed else '')
def scallop(P, step=30, seed=1):
    """Vora de copes d'arbre: arcs petits al llarg d'un polígon tancat (sentit horari → bombats cap a fora)."""
    rnd = random.Random(seed); P = list(P) + [P[0]]; S = []
    for a, b in zip(P, P[1:]):
        n = max(1, round(math.dist(a, b) / step))
        S += [(a[0] + (b[0]-a[0])*k/n, a[1] + (b[1]-a[1])*k/n) for k in range(n)]
    d = f'M{f(S[0][0])},{f(S[0][1])}'
    for a, b in zip(S, S[1:] + [S[0]]):
        r = math.dist(a, b) * rnd.uniform(.55, .75)
        d += f' A{f(r)},{f(r)} 0 0 1 {f(b[0])},{f(b[1])}'
    return d + ' Z'

# =====================================================================  FONS
add(f'<rect x="{X0}" y="{Y0}" width="{W}" height="{H}" fill="{BG}"/>')
add(f'<rect x="{X0}" y="{Y0}" width="{W}" height="{H}" fill="url(#dots)"/>')

# ---- Entorn (satèl·lit com a referència visual): arbres, Camí Mas Moreneta, Carrer Can Tabola, passarel·la
TREES_W = [(330,560),(420,330),(520,130),(560,25),(655,25),(700,100),(650,300),(600,470),(540,640),(500,760),(470,860),(415,940),(355,1010),(318,1030)]
TREES_N = [(735,95),(745,62),(900,44),(1060,36),(1205,40),(1250,70),(1212,78),(1000,84),(760,104)]
TREES_S = [(700,1290),(1125,1520),(1250,1555),(1330,1555),(1420,1310),(1330,1270),(1250,1300),(1130,1480)]
for P, sd in ((TREES_W, 3), (TREES_N, 4), (TREES_S, 5)):
    d = scallop(P, 34, sd)
    add(f'<path d="{d}" fill="{FOREST}"/><path d="{d}" fill="url(#canopy)"/><path d="{d}" fill="none" stroke="{RULE}" stroke-width="2"/>')

ROAD = [(1495,10),(1545,220),(1600,430),(1665,620),(1745,780),(1830,900),(1940,1010),(2060,1100),(2200,1170)]
TABOLA = [(1952,1078),(1900,1150),(1870,1300),(1880,1560)]
defs.append(f'<path id="road" d="{smooth(ROAD)}"/><path id="tabola" d="{smooth(TABOLA)}"/>')
for P, w in ((ROAD, 66), (TABOLA, 40)):
    add(f'<path d="{smooth(P)}" fill="none" stroke="{RULE}" stroke-width="{w+4}"/>')
    add(f'<path d="{smooth(P)}" fill="none" stroke="{ROADC}" stroke-width="{w}"/>')
add(f'<path d="{smooth(ROAD)}" fill="none" stroke="#34363c" stroke-width="2" stroke-dasharray="20 18"/>')
TP('road', 'CAMÍ MAS MORENETA', 'road', '13%', 6)
TP('road', 'CAMÍ MAS MORENETA', 'road', '52%', 6)
# Pasarel·la Circuit · Porta 6 (creua el Camí)
add('<g transform="translate(1986 1048) rotate(-53)">'
    f'<rect x="-92" y="-15" width="184" height="30" fill="{BG}" stroke="{DETAIL}" stroke-width="2.5"/>'
    f'<path d="M-92,-7 H92 M-92,7 H92" stroke="#3a3d44" stroke-width="1.5"/>'
    f'<rect x="-104" y="-20" width="12" height="40" fill="{DETAIL}"/><rect x="92" y="-20" width="12" height="40" fill="{DETAIL}"/></g>')

# =====================================================================  RECINTE
# (01-12, v9) Tanca redibuixada amb trams rectes (CAD + satèl·lit). Eix del lloc: AX = -5,8° (el mur de Can Guitet,
# la tanca nord, els foodtrucks i la caseta del box media hi van alineats). Tram oest paral·lel a la carpa.
AX = -5.8
EA = (math.cos(math.radians(AX)), math.sin(math.radians(AX)))       # «est» del lloc
NA = (EA[1], -EA[0])                                                   # «nord» del lloc
def along(P, d, t): return (P[0] + d[0]*t, P[1] + d[1]*t)
_C1, _C2, _R = (790, 500), (670, 812), 148
_L = math.dist(_C1, _C2); _u = ((_C2[0]-_C1[0])/_L, (_C2[1]-_C1[1])/_L); _p = (-_u[1], _u[0])
W_TOP = (_C1[0] + _p[0]*(_R+40) - _u[0]*110, _C1[1] + _p[1]*(_R+40) - _u[1]*110)   # tram oest = carpa + 40 px
W_BOT = (_C2[0] + _p[0]*(_R+40) - _u[0]*67, _C2[1] + _p[1]*(_R+40) - _u[1]*67)
NW = (740, 110); NE = along(NW, EA, 465)
_diag = lambda x: 1500 - (1125 - x) * 0.5574                           # tanca sud (diagonal del CAD)
# cantonada SO: la diagonal sud del CAD es troba amb el tram oest (sense la butxaca vella del box media)
_wd = ((W_BOT[0]-385)/math.dist(W_BOT, (385,1050)), (W_BOT[1]-1050)/math.dist(W_BOT, (385,1050)))
_k = next(k/10 for k in range(0, 2000) if 1050 - _wd[1]*k/10 >= _diag(385 - _wd[0]*k/10))
SW_X = (385 - _wd[0]*_k, 1050 - _wd[1]*_k)
FENCE = [NW, NE, (1255,98), (1340,285), (1385,322), (1575,690), (1722,832), (1612,898), (1405,1075), (1250,1290),
         (1125,1500), SW_X, W_BOT, W_TOP]
# Obertures (portes): (índex del tram, des de, fins a) en px al llarg del tram
GAPS = {4: (40, 124), 7: (8, 130)}                                     # sortida A3 · entrada A1–A2
def fence_path():
    d, n = '', len(FENCE)
    for i in range(n):
        a, b = FENCE[i], FENCE[(i + 1) % n]
        if i in GAPS:
            L_ = math.dist(a, b); g0, g1 = GAPS[i]
            q0 = (a[0] + (b[0]-a[0])*g0/L_, a[1] + (b[1]-a[1])*g0/L_); q1 = (a[0] + (b[0]-a[0])*g1/L_, a[1] + (b[1]-a[1])*g1/L_)
            d += f' L{f(q0[0])},{f(q0[1])} M{f(q1[0])},{f(q1[1])}'
        d += f' L{f(b[0])},{f(b[1])}'
    return f'M{f(FENCE[0][0])},{f(FENCE[0][1])}' + d
defs.append(f'<clipPath id="rc"><polygon points="{pts(FENCE)}"/></clipPath>')
add(f'<polygon points="{pts(FENCE)}" fill="{FIELD}"/>')
add(f'<polygon points="{pts(FENCE)}" fill="url(#ground)"/>')
# Camí de grava (diagonal SO → porta A3 → Camí Mas Moreneta): sota el bosc, que se l'empassa al sud-oest
GRAV = [(560,1075),(610,1040),(720,968),(845,888),(960,800),(1110,690),(1290,555),(1440,425),(1520,365),(1585,330)]
defs.append(f'<path id="grav" d="{smooth(GRAV)}"/>')
for clip in (' clip-path="url(#rc)"', ' clip-path="url(#stub)"'):
    add(f'<g{clip}><path d="{smooth(GRAV)}" fill="none" stroke="#25272c" stroke-width="44"/>'
        f'<path d="{smooth(GRAV)}" fill="none" stroke="{GRAVEL}" stroke-width="40"/>'
        f'<path d="{smooth(GRAV)}" fill="none" stroke="url(#grit)" stroke-width="36"/></g>')
defs.append('<clipPath id="stub"><polygon points="1447,400 1470,470 1640,380 1560,280"/></clipPath>')
# Bosc dins la tanca (sud): vora de copes
FOREST_IN = [(395,975),(480,985),(560,1018),(640,990),(720,958),(800,925),(900,893),(1000,868),(1100,862),(1140,905),(1230,985),
             (1300,1030),(1350,1062),(1420,1080),(1330,1300),(1150,1560),(640,1300),(360,1110)]
fd = scallop(FOREST_IN, 32, 9)
# (01-12, en Pau) clariana en triangle dins el bosc, just darrere (sud) de la punta de la carpa: hi ha el box media
CLEAR = [(530,1080), (720,958), (630,1215)]   # base sobre la vora del bosc (camí de grava), punta al sud
defs.append(f'<clipPath id="noclear"><path clip-rule="evenodd" d="M{X0},{Y0} H{X1} V{Y1} H{X0} Z M{pts(CLEAR).replace(" ", " L")} Z"/></clipPath>')
add(f'<g clip-path="url(#rc)"><g clip-path="url(#noclear)"><path d="{fd}" fill="{FOREST}"/><path d="{fd}" fill="url(#canopy)"/>'
    f'<path d="{fd}" fill="none" stroke="#33363c" stroke-width="2.2"/></g>'
    f'<path d="M{pts(CLEAR).replace(" ", " L")} Z" fill="{FIELD}"/><path d="M{pts(CLEAR).replace(" ", " L")} Z" fill="url(#ground)"/>'
    f'<path d="M{pts(CLEAR).replace(" ", " L")} Z" fill="none" stroke="#33363c" stroke-width="2.2" stroke-linejoin="round"/></g>')
T(960, 1205, 'BOSQUE', 'zone', 'middle')

TP('grav', 'CAMINO DE GRAVA', 'grav', '50%', 5)

# (01-12, en Pau) Sense recorregut a peu

# Tanca: la línia més forta del plànol
add(f'<path d="{fence_path()}" fill="none" stroke="{INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="square"/>')

# =====================================================================  PÒRTIC DE CAN GUITET (fita)
# (01-12, en Pau: «la casa és com una línia»). Del satèl·lit: un mur llarg i prim gairebé est-oest i un tros curt
# cap al nord a l'extrem est (una L). L'arbre gran és al SO. Res més.
W0 = (960, 552); W1 = along(W0, EA, 135); WN = along(W1, NA, 23)   # mur (O → E) i retorn nord, sobre l'eix
for (cx, cy, r, sd) in ((986, 694, 46, 4),):
    P = [(cx + r*math.cos(t), cy + r*math.sin(t)) for t in [k*math.pi/4 for k in range(8)]]
    td = scallop(P, 18, sd)
    add(f'<path d="{td}" fill="{FOREST}" stroke="#33363c" stroke-width="2"/><path d="{td}" fill="url(#canopy)"/>')
add(f'<polyline points="{pts([W0, W1, WN])}" fill="none" stroke="#dcdee2" stroke-width="10" stroke-linejoin="miter" stroke-linecap="square"/>')
T(1050, 504, 'CAN GUITET', 'lmk', 'middle')

# =====================================================================  CARPA (heroi)
C1, C2, R = (790, 500), (670, 812), 148
ax = (C2[0]-C1[0], C2[1]-C1[1]); L = math.hypot(*ax); u = (ax[0]/L, ax[1]/L); p = (-u[1], u[0])
def at(c, a, b): return (c[0] + u[0]*a + p[0]*b, c[1] + u[1]*a + p[1]*b)
ang = math.degrees(math.atan2(u[1], u[0]))
def tentpath(r):
    A1, A2, B1, B2 = at(C1, 0, r), at(C2, 0, r), at(C2, 0, -r), at(C1, 0, -r)
    return (f'M{f(A1[0])},{f(A1[1])} L{f(A2[0])},{f(A2[1])} A{f(r)},{f(r)} 0 0 0 {f(B1[0])},{f(B1[1])} '
            f'L{f(B2[0])},{f(B2[1])} A{f(r)},{f(r)} 0 0 0 {f(A1[0])},{f(A1[1])} Z')
tent = tentpath(R)
add(f'<path d="{tentpath(R+18)}" fill="none" stroke="{RULE}" stroke-width="2"/>')   # perímetre de vents
add(f'<path d="{tent}" fill="{BG}"/>')
add(f'<clipPath id="tc"><path d="{tent}"/></clipPath><g clip-path="url(#tc)" stroke="#5a5d64" fill="none" stroke-width="1.6">')
for k in range(0, 9):
    a = k * L / 8; P1, P2 = at(C1, a, -R), at(C1, a, R)
    add(f'<line x1="{f(P1[0])}" y1="{f(P1[1])}" x2="{f(P2[0])}" y2="{f(P2[1])}"/>')
for b in (-R*.66, -R*.33, 0, R*.33, R*.66):
    P1, P2 = at(C1, 0, b), at(C2, 0, b); add(f'<line x1="{f(P1[0])}" y1="{f(P1[1])}" x2="{f(P2[0])}" y2="{f(P2[1])}"/>')
for C, base in ((C1, ang + 270), (C2, ang + 90)):
    for k in range(1, 8):
        t = math.radians(base - 180 * k / 8)
        add(f'<line x1="{C[0]}" y1="{C[1]}" x2="{f(C[0]+R*math.cos(t))}" y2="{f(C[1]+R*math.sin(t))}"/>')
    for rr in (R*.4, R*.72):
        s = 1 if C is C1 else -1
        a1, b1 = at(C, 0, s*rr), at(C, 0, -s*rr)
        add(f'<path d="M{f(a1[0])},{f(a1[1])} A{f(rr)},{f(rr)} 0 0 0 {f(b1[0])},{f(b1[1])}"/>')
add('</g>')
add(f'<path d="{tent}" fill="none" stroke="{INK}" stroke-width="7"/>')
for txt, a, cls in (('BLACK', L/2 - 14, 'hangar'), ('HANGAR', L/2 + 40, 'hangar'), ('CARPA 40 × 85 M', L/2 + 78, 'tag')):
    q = at(C1, a, 0); T(q[0], q[1], txt, cls, 'middle', rot=ang - 90)

# =====================================================================  ESTRUCTURES I CASETES
def truss(x, y, w, h, rot):
    n = max(2, round(h / w)); s = h / n
    d = ''.join(f'M{-w/2},{f(-h/2+i*s)} L{w/2},{f(-h/2+(i+1)*s)} M{w/2},{f(-h/2+i*s)} L{-w/2},{f(-h/2+(i+1)*s)} ' for i in range(n))
    add(f'<g transform="translate({x} {y}) rotate({rot})"><rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="{FIELD}" stroke="{DETAIL}" stroke-width="2.5"/>'
        f'<path d="{d}" stroke="{DETAIL}" stroke-width="1.5" fill="none"/></g>')
# estructures paral·leles al tram de tanca que acompanyen (NO: tanca oest-nord; centre: tram de l'entrada)
_dn = (FENCE[0][0]-FENCE[-1][0], FENCE[0][1]-FENCE[-1][1]); _ln = math.hypot(*_dn); _dn = (_dn[0]/_ln, _dn[1]/_ln)
_mid = ((FENCE[0][0]+FENCE[-1][0])/2, (FENCE[0][1]+FENCE[-1][1])/2)
_tc = (_mid[0] - _dn[1]*34, _mid[1] + _dn[0]*34)
truss(f(_tc[0]), f(_tc[1]), 36, 200, f(math.degrees(math.atan2(_dn[0], -_dn[1]))))
_de = (FENCE[8][0]-FENCE[7][0], FENCE[8][1]-FENCE[7][1])
truss(1260, 822, 42, 216, f(math.degrees(math.atan2(_de[0], -_de[1]))))
def cabin(x, y, w, h, rot, sw=2.5):
    add(f'<rect x="{f(x-w/2)}" y="{f(y-h/2)}" width="{w}" height="{h}" fill="{CABIN}" stroke="{INK}" stroke-width="{sw}" transform="rotate({rot} {x} {y})"/>')
# foodtrucks: vista de dalt (caixa + cabina + finestreta de servei cap al recinte)
for k in range(4):   # en fila sobre l'eix, a 40 px de la tanca nord
    x, y = along(along(NW, EA, 150 + k*76), NA, -40)
    add(f'<g transform="translate({f(x)} {f(y)}) rotate({AX})"><rect x="-30" y="-13" width="40" height="26" fill="{CABIN}" stroke="{INK}" stroke-width="2.5"/>'
        f'<path d="M13,-11 H23 L29,-6 V6 L23,11 H13 Z" fill="{CABIN}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
        f'<path d="M23,-8 V8" stroke="{INK}" stroke-width="2"/><path d="M-24,13 H2" stroke="{INK}" stroke-width="5"/></g>')
# (01-12, en Pau) Sense les casetes del costat de les ambulàncies
# zona d'ambulàncies (fora de la tanca): calaix vermell net amb ratllat
add(f'<g transform="translate(1556 528) rotate(71)"><rect x="-50" y="-26" width="100" height="52" fill="url(#rhatch)" stroke="{RED}" stroke-width="3"/></g>')  # paral·lela al Camí
# acreditacions
cabin(1752, 882, 72, 28, 55)   # entre la tanca i el Camí, paral·lela al Camí
# box media: una caseta, alineada amb la tanca
BOXM = (610, 1095)   # caseta box media (punt GPS d'en Pau)
cabin(BOXM[0], BOXM[1], 72, 36, AX, 3)   # a la clariana, sobre l'eix del lloc
# (01-12, en Pau) Sense barres de porta a l'entrada i la sortida: només la icona

# =====================================================================  PICTOGRAMES I ETIQUETES
ICON = {
    'in':   '<path d="M-14,0 H12 M3,-10 L13,0 L3,10" fill="none" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>',
    'out':  '<path d="M-5,-14 H-14 V14 H-5 M-4,0 H15 M7,-8 L15,0 L7,8" fill="none" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>',
    'cam':  '<rect x="-16" y="-10" width="22" height="20" rx="3"/><path d="M8,-3 L17,-9 V9 L8,3 Z"/>',
    'id':   '<rect x="-15" y="-11" width="30" height="22" rx="3" fill="none" stroke-width="3.5"/><circle cx="-5.5" cy="-2.5" r="4"/><path d="M3,-4 H9 M3,2 H9 M-12,8 C-10,2 -1,2 1,8" fill="none" stroke-width="2.8"/>',
    'food': '<path d="M-8,-15 V15 M-13,-15 V-6 a5,5 0 0 0 10,0 V-15 M8,15 V-15 C15,-10 15,-1 8,1" fill="none" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>',
    'cross':'<path d="M-5,-15 H5 V-5 H15 V5 H5 V15 H-5 V5 H-15 V-5 H-5 Z"/>',
}
RM = 34
RS = 27  # disc secundari (acreditacions)
def mk(x, y, ic, red=False, small=False):
    r = RS if small else RM; k = RS / RM if small else 1
    add(f'<g transform="translate({x} {y})"><circle r="{r+6}" fill="{BG}"/><circle r="{r}" fill="{RED if red else INK}"/>'
        f'<g fill="{BG}" stroke="{BG}" stroke-width="0" transform="scale({k:.3f})">{ICON[ic]}</g></g>')
def lab(x, y, label, sub, side='r', red=False, small=False):
    """Etiqueta a la dreta/esquerra d'un disc (x, y = centre del disc): sempre la mateixa línia de base."""
    r = RS if small else RM
    lx = x + r + 16 if side == 'r' else x - r - 16; an = 'start' if side == 'r' else 'end'
    T(lx, y + (4 if small else 6), label, ('lbl2' if small else 'lbl') + (' red' if red else ''), an)
    T(lx + (2 if side == 'r' else -2), y + (28 if small else 34), sub, 'sub', an)
def leader(P):
    add(f'<polyline points="{pts(P)}" fill="none" stroke="{INK}" stroke-width="2.5"/><circle cx="{P[-1][0]}" cy="{P[-1][1]}" r="6" fill="{INK}" stroke="{BG}" stroke-width="3"/>')

mk(842, 206, 'food'); lab(842, 206, 'FOODTRUCKS', 'COMIDA')
mk(1366, 400, 'out'); lab(1366, 400, 'SALIDA', 'PRINCIPAL · A3', 'l')
mk(1598, 996, 'in'); lab(1598, 996, 'ENTRADA', 'PRINCIPAL · A1–A2')
mk(1816, 870, 'id', small=True); lab(1816, 870, 'ACREDITACIONES', 'CASETA', small=True)
mk(1650, 512, 'cross', red=True); lab(1650, 512, 'EMERGENCIAS', 'AMBULANCIAS', red=True)
leader([(688,1095),(650,1095)])
mk(728, 1095, 'cam'); lab(728, 1095, 'BOX MEDIA', 'CASETA')
T(2098, 940, 'PASARELA', 'tag', 'middle'); T(2098, 962, 'PORTA 6', 'tag', 'middle')

# =====================================================================  MARC, CARTELA, LLEGENDA, NORD, ESCALA
def cross(x, y, s=14, w=2.5): add(f'<path d="M{x-s},{y} H{x+s} M{x},{y-s} V{y+s}" stroke="{INK}" stroke-width="{w}"/>')
add(f'<rect x="{X0+18}" y="{Y0+18}" width="{W-36}" height="{H-36}" fill="none" stroke="{RULE}" stroke-width="2"/>')
for cx in (X0+18, X1-18):
    for cy in (Y0+18, Y1-18): cross(cx, cy, 18)
for gx in range(400, X1-30, 100): add(f'<path d="M{gx},{Y0+18} v10 M{gx},{Y1-18} v-10" stroke="{RULE}" stroke-width="2"/>')
for gy in range(100, Y1-30, 100): add(f'<path d="M{X0+18},{gy} h10 M{X1-18},{gy} h-10" stroke="{RULE}" stroke-width="2"/>')

def panel(x, y, w, h):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{BG}" stroke="{RULE}" stroke-width="2"/>')
    for cx in (x, x + w):
        for cy in (y, y + h): cross(cx, cy, 11, 2)
# Cartela (NE)
tx, ty, tw, th = 1706, 50, X1 - 1706 - 44, 318
panel(tx, ty, tw, th)
px = tx + 30
T(px, ty + 46, 'PLANO DEL RECINTO', 'kick')
T(px - 3, ty + 120, 'EL PLANO', 'title')
add(f'<rect x="{px}" y="{ty+142}" width="{tw-60}" height="4" fill="{INK}"/>')
for i, (k, v) in enumerate((('EVENTO', 'BLACK HANGAR × DURO'), ('LUGAR', 'CAN GUITET · MONTMELÓ'), ('FECHA', '5–6 DIC 2026'), ('HORARIO', '11:00 – 23:00'))):
    yy = ty + 186 + i * 32
    T(px, yy, k, 'meta k'); T(px + 104, yy, v, 'meta')

# Llegenda (SE)
lx, ly, lw, lh = 1604, 1336, X1 - 1604 - 44, 174
panel(lx, ly, lw, lh)
T(lx + 30, ly + 44, 'LEYENDA', 'kick')
rows = [('fence', 'Valla del recinto'),
        ('grav', 'Camino de grava'), ('forest', 'Bosque'), ('truss', 'Estructura')]
for i, (k, s) in enumerate(rows):
    col, row = i % 2, i // 2
    x = lx + 30 + col * 250; y = ly + 88 + row * 46
    if k == 'fence': add(f'<line x1="{x}" y1="{y}" x2="{x+38}" y2="{y}" stroke="{INK}" stroke-width="4"/>')
    if k == 'gate': add(f'<line x1="{x+4}" y1="{y}" x2="{x+34}" y2="{y}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
    if k == 'walk': add(f'<line x1="{x+3}" y1="{y}" x2="{x+38}" y2="{y}" stroke="{INK}" stroke-width="5" stroke-dasharray="0 15" stroke-linecap="round"/>')
    if k == 'grav': add(f'<rect x="{x}" y="{y-10}" width="38" height="20" fill="{GRAVEL}" stroke="#25272c" stroke-width="2"/><rect x="{x}" y="{y-8}" width="38" height="16" fill="url(#grit)"/>')
    if k == 'forest':
        d = scallop([(x, y-11), (x+38, y-11), (x+38, y+11), (x, y+11)], 12, 7)
        add(f'<path d="{d}" fill="{FOREST}" stroke="#33363c" stroke-width="2"/>')
    if k == 'truss':
        add(f'<g transform="translate({x+19} {y})"><rect x="-19" y="-10" width="38" height="20" fill="none" stroke="{DETAIL}" stroke-width="2.5"/><path d="M-19,-10 L0,10 L19,-10 M-19,10 L0,-10 L19,10" stroke="{DETAIL}" stroke-width="1.5" fill="none"/></g>')
    T(x + 52, y + 7, s, 'leg')

# Nord + escala (SO)
nx, ny = 380, 1462
add(f'<g transform="translate({nx} {ny})"><circle r="36" fill="{BG}" stroke="{RULE}" stroke-width="2"/>'
    f'<path d="M0,-28 L11,12 L0,5 Z" fill="{INK}"/><path d="M0,-28 L-11,12 L0,5 Z" fill="{MUTED}"/></g>')
T(nx, ny - 48, 'N', 'kick', 'middle')
PXM = 7.8; sx, sy = 450, 1470
for i in range(5):  # barra d'escala alternada, 10 m per tram
    add(f'<rect x="{f(sx+i*10*PXM)}" y="{sy-8}" width="{f(10*PXM)}" height="8" fill="{INK if i % 2 == 0 else BG}" stroke="{INK}" stroke-width="2"/>')
for m in (0, 10, 20, 30, 40, 50):
    T(sx + m*PXM, sy + 26, f'{m}' + (' M' if m == 50 else ''), 'tag', 'middle')

# =====================================================================  FONTS
def font(file, chars, name):
    ft = TTFont(IMG / file)
    o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['kern']; o.drop_tables += ['DSIG']
    s = subset.Subsetter(o); s.populate(text=''.join(chars) + ' '); s.subset(ft)
    b = io.BytesIO(); ft.flavor = 'woff2'; ft.save(b)
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2');font-weight:100 900;font-stretch:50% 150%}}"
by = {}
for cls, s in texts:
    for c in cls.split(): by.setdefault(c, set()).update(s)
pick = lambda ks: set().union(*(by.get(k, set()) for k in ks))
mono = pick(('sub', 'tag', 'kick', 'zone', 'road', 'grav', 'meta'))
nimb = pick(('lbl', 'lbl2', 'lmk', 'leg'))
anyb = pick(('title', 'hangar'))
HALO = f'paint-order:stroke;stroke:{BG};stroke-linejoin:round'
css = (font('MartianMono.woff2', mono, 'M') + font('NimbusSanL-Bold.woff2', nimb, 'N') + font('Anybody.woff2', anyb, 'A') +
       f"""text{{fill:{INK}}}
.title{{font:900 66px 'A';font-stretch:104%}}
.hangar{{font:900 48px 'A';font-stretch:112%;letter-spacing:3px;{HALO};stroke-width:12px}}
.lbl{{font:700 44px 'N';letter-spacing:.4px;{HALO};stroke-width:10px}}
.lbl2{{font:700 32px 'N';letter-spacing:.3px;{HALO};stroke-width:8px}}
.lmk{{font:700 30px 'N';letter-spacing:1px;{HALO};stroke-width:8px}}
.red{{fill:{RED}}}
.sub{{font:500 16px 'M';fill:{MUTED};letter-spacing:2.5px;{HALO};stroke-width:6px}}
.tag{{font:500 14px 'M';fill:{MUTED};letter-spacing:1.5px;{HALO};stroke-width:5px}}
.leg{{font:700 21px 'N'}}
.kick{{font:700 16px 'M';letter-spacing:5px}}
.meta{{font:500 16px 'M';letter-spacing:1px}}
.meta.k{{fill:{MUTED};font-weight:400}}
.zone{{font:500 26px 'M';fill:#4a4d54;letter-spacing:16px}}
.road{{font:500 15px 'M';fill:#8a8d94;letter-spacing:5px;paint-order:stroke;stroke:{ROADC};stroke-width:10px}}
.grav{{font:500 13px 'M';fill:#6b6e75;letter-spacing:5px;paint-order:stroke;stroke:{GRAVEL};stroke-width:8px}}""")

rnd = random.Random(7)
ground = ''.join(f'<circle cx="{rnd.uniform(0,140):.0f}" cy="{rnd.uniform(0,140):.0f}" r="{rnd.choice((1.1,1.4,1.8))}" fill="#212328"/>' for _ in range(40))
grit = ''.join(f'<circle cx="{rnd.uniform(0,40):.0f}" cy="{rnd.uniform(0,40):.0f}" r="1.2" fill="#2e3036"/>' for _ in range(9))
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0} {W} {H}" width="{W}" height="{H}">'
       f'<defs><style>{css}</style>' + ''.join(defs) +
       f'<pattern id="dots" width="25" height="25" patternUnits="userSpaceOnUse"><circle cx="12.5" cy="12.5" r="1.3" fill="#1b1c20"/></pattern>'
       f'<pattern id="ground" width="140" height="140" patternUnits="userSpaceOnUse">{ground}</pattern>'
       f'<pattern id="grit" width="40" height="40" patternUnits="userSpaceOnUse">{grit}</pattern>'
       f'<pattern id="hatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="{FIELD}"/><path d="M0,0 V12" stroke="#4a4d54" stroke-width="2"/></pattern>'
       f'<pattern id="rhatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="12" height="12" fill="#1a0b0e"/><path d="M0,0 V12" stroke="{RED}" stroke-width="2"/></pattern>'
       f'<pattern id="canopy" width="60" height="52" patternUnits="userSpaceOnUse">'
       f'<circle cx="14" cy="14" r="11" fill="none" stroke="{CANOPY}" stroke-width="2.2"/><circle cx="44" cy="10" r="8" fill="none" stroke="{CANOPY}" stroke-width="2.2"/>'
       f'<circle cx="32" cy="36" r="12" fill="none" stroke="{CANOPY}" stroke-width="2.2"/><circle cx="56" cy="40" r="7" fill="none" stroke="{CANOPY}" stroke-width="2.2"/>'
       f'<circle cx="4" cy="44" r="6" fill="none" stroke="{CANOPY}" stroke-width="2.2"/></pattern>'
       f'</defs>' + ''.join(out) + '</svg>')
OUT.write_text(svg, encoding='utf-8')
print(OUT, len(svg) // 1024, 'KB')
print(f'viewBox {X0} {Y0} {W} {H}')
for n, (x, y) in {'escenario': (660, 822), 'entrada': (1560, 935), 'acreditaciones': (1752, 882), 'salida A3': (1430, 400), 'box media': BOXM}.items():
    print(f'  {n:15s} fx={(x-X0)/W:.4f} fy={(y-Y0)/H:.4f}')
