#!/usr/bin/env python3
"""Plano del Duro / Black Hangar (v2, 01-12-2026). Redisseny tipus «carta aeronàutica» amb la marca Black Hangar.
Coordenades = píxels del PDF tècnic (CFA 1.0) retallat i escalat a 2000 px d'ample (x est, y sud, ~7,8 px/m, nord amunt).
La geometria NO es mou: l'app georeferencia amb punts fixos (escenari, entrada, acreditacions, sortida A3, box media).
Ús: python3 plano2.py <carpeta img del festival> <sortida.svg>"""
import base64, io, math, sys, pathlib
from fontTools import subset
from fontTools.ttLib import TTFont

IMG = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
VB = (300, 15, 1830, 1525)  # x, y, amplada, alçada (1,2 : 1)
X0, Y0, W, H = VB; X1, Y1 = X0 + W, Y0 + H

BG, INK, MUTED, RULE = '#050608', '#f5f5f5', '#9a9ca2', '#2a2c31'
FIELD, TENT, OUT_, RED = '#121317', '#0b0c0e', '#08090b', '#ff2d3f'
CANOPY = '#1b1d21'

out = []
def add(s): out.append(s)
def pts(P): return ' '.join(f'{x:.0f},{y:.0f}' for x, y in P)
def f(v): return f'{v:.1f}'.rstrip('0').rstrip('.')
texts = []
def T(x, y, s, cls, anchor='start', rot=None, extra=''):
    texts.append((cls, s))
    tr = f' transform="rotate({f(rot)} {f(x)} {f(y)})"' if rot is not None else ''
    a = '' if anchor == 'start' else f' text-anchor="{anchor}"'
    add(f'<text x="{f(x)}" y="{f(y)}" class="{cls}"{a}{tr}{extra}>{s}</text>')
def smooth(P, closed=False):
    """Catmull-Rom → Bézier: camins i vores orgàniques."""
    P = list(P); n = len(P)
    if closed: Q = [P[-1]] + P + P[:2]
    else: Q = [P[0]] + P + [P[-1]]
    d = f'M{f(P[0][0])},{f(P[0][1])}'
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i-1], Q[i], Q[i+1], Q[i+2]
        c1 = (p1[0] + (p2[0]-p0[0])/6, p1[1] + (p2[1]-p0[1])/6)
        c2 = (p2[0] - (p3[0]-p1[0])/6, p2[1] - (p3[1]-p1[1])/6)
        d += f' C{f(c1[0])},{f(c1[1])} {f(c2[0])},{f(c2[1])} {f(p2[0])},{f(p2[1])}'
    return d + (' Z' if closed else '')

# =====================================================================  FONS
add(f'<rect x="{X0}" y="{Y0}" width="{W}" height="{H}" fill="{BG}"/>')
add(f'<rect x="{X0}" y="{Y0}" width="{W}" height="{H}" fill="url(#dots)"/>')

# ---- Entorn (referència: satèl·lit). Tot molt apagat: el recinte és l'única zona «encesa».
# Franja d'arbres a l'oest i al nord (fora de la tanca)
WEST_TREES = [(560,20),(640,20),(700,90),(650,300),(600,470),(540,640),(500,760),(470,860),(420,930),(360,1010),(330,1060),(330,700),(420,420),(500,200)]
add(f'<path d="{smooth(WEST_TREES, True)}" fill="url(#canopy)" opacity=".9"/>')
NORTH_TREES = [(700,60),(900,40),(1100,35),(1230,45),(1260,80),(1100,70),(900,78),(740,95)]
add(f'<path d="{smooth(NORTH_TREES, True)}" fill="url(#canopy)" opacity=".7"/>')
# Bosc del sud que continua fora de la tanca
add(f'<path d="{smooth([(700,1290),(900,1420),(1100,1520),(1300,1520),(1420,1300),(1350,1250),(1250,1330),(1130,1470),(900,1360)], True)}" fill="url(#canopy)" opacity=".7"/>')

# Camí Mas Moreneta (carretera de l'est) i el camí d'accés
ROAD = [(1500,20),(1545,220),(1600,430),(1665,620),(1745,780),(1830,900),(1940,1010),(2060,1100),(2160,1160)]
add(f'<path d="{smooth(ROAD)}" fill="none" stroke="#17181c" stroke-width="64" stroke-linecap="butt"/>')
add(f'<path d="{smooth(ROAD)}" fill="none" stroke="{RULE}" stroke-width="1.6" stroke-dasharray="18 16"/>')
add(f'<path d="M1815,1040 C1770,1110 1745,1250 1760,1540" fill="none" stroke="#141519" stroke-width="40"/>')  # Carrer Can Tabola
T(1578, 300, 'CAMÍ MAS MORENETA', 'road', 'middle', rot=73)
# Pasarel·la Circuit Porta 6 (sobre la carretera)
add('<g transform="translate(1905 952) rotate(-45)"><rect x="-85" y="-14" width="170" height="30" fill="#0d0e11" stroke="#4a4d54" stroke-width="2"/>'
    '<path d="M-85,0 H85" stroke="#2f3237" stroke-width="2" stroke-dasharray="6 8"/></g>')
T(2025, 1030, 'PASARELA', 'tech', 'middle'); T(2025, 1052, 'CIRCUIT · PORTA 6', 'tech', 'middle')

# =====================================================================  RECINTE
FENCE = [(660,330),(740,110),(1000,90),(1215,85),(1255,110),(1340,290),(1385,320),(1445,425),(1475,480),(1545,615),
         (1575,690),(1650,700),(1720,830),(1610,905),(1520,965),(1460,1020),(1405,1075),(1250,1290),(1125,1500),
         (700,1270),(510,1130),(385,1050),(440,900),(500,840),(525,720),(615,540)]
add(f'<polygon points="{pts(FENCE)}" fill="{FIELD}"/>')
add(f'<clipPath id="rc"><polygon points="{pts(FENCE)}"/></clipPath>')
# Bosc dins la tanca (sud): massa d'arbres
FOREST = [(530,1100),(610,1020),(665,962),(760,935),(840,905),(900,890),(1000,866),(1100,862),(1130,900),(1250,1000),
          (1300,1032),(1345,1060),(1405,1075),(1250,1290),(1125,1500),(700,1270),(510,1130)]
add(f'<polygon points="{pts(FOREST)}" fill="{OUT_}"/>')
add(f'<polygon points="{pts(FOREST)}" fill="url(#canopy)"/>')
T(930, 1180, 'BOSQUE', 'zone', 'middle')
# Camí de grava (diagonal SO → porta est), referència del satèl·lit
GRAVEL = [(505,1112),(610,1040),(720,968),(845,888),(960,800),(1110,690),(1290,555),(1440,425),(1500,380)]
add(f'<g clip-path="url(#rc)"><path d="{smooth(GRAVEL)}" fill="none" stroke="#1b1c21" stroke-width="44" stroke-linecap="round"/></g>')
# Recorregut a peu des de l'entrada fins a la carpa
WALK = [(1545,945),(1440,905),(1300,880),(1180,858),(1040,840),(920,800)]
add(f'<path d="{smooth(WALK)}" fill="none" stroke="{MUTED}" stroke-width="5" stroke-dasharray="2 14" stroke-linecap="round" opacity=".9"/>')
add(f'<path d="M934,786 L912,803 L938,812" fill="none" stroke="{MUTED}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
# Tanca: línia neta + vores
add(f'<polygon points="{pts(FENCE)}" fill="none" stroke="{INK}" stroke-width="3" stroke-linejoin="round" opacity=".85"/>')
add(f'<polyline points="{pts(FOREST[:13])}" fill="none" stroke="{MUTED}" stroke-width="2" stroke-dasharray="8 8" opacity=".55"/>')

# Ruïna de Can Guitet (fita): murs en doble línia
add(f'<path d="M950,548 V482 H1104 V560 M966,548 V497 H1088 V560" fill="none" stroke="#3a3d44" stroke-width="5"/>')
T(1027, 590, 'CAN GUITET · RUINA', 'tech', 'middle')

# =====================================================================  CARPA (heroi)
C1, C2, R = (790, 500), (670, 812), 148
ax = (C2[0]-C1[0], C2[1]-C1[1]); L = math.hypot(*ax); u = (ax[0]/L, ax[1]/L); p = (-u[1], u[0])
def at(c, a, b): return (c[0] + u[0]*a + p[0]*b, c[1] + u[1]*a + p[1]*b)
ang = math.degrees(math.atan2(u[1], u[0]))
A1, A2, B1, B2 = at(C1, 0, R), at(C2, 0, R), at(C2, 0, -R), at(C1, 0, -R)
tent = f'M{f(A1[0])},{f(A1[1])} L{f(A2[0])},{f(A2[1])} A{R},{R} 0 0 0 {f(B1[0])},{f(B1[1])} L{f(B2[0])},{f(B2[1])} A{R},{R} 0 0 0 {f(A1[0])},{f(A1[1])} Z'
add(f'<path d="{tent}" fill="{TENT}"/>')
# estructura en filferro (com el logo): costelles, llargueres, cúpula geodèsica
add(f'<clipPath id="tc"><path d="{tent}"/></clipPath><g clip-path="url(#tc)" stroke="{INK}" fill="none" stroke-width="1.6" opacity=".34">')
for k in range(0, 9):
    a = k * L / 8; P1, P2 = at(C1, a, -R), at(C1, a, R)
    add(f'<line x1="{f(P1[0])}" y1="{f(P1[1])}" x2="{f(P2[0])}" y2="{f(P2[1])}"/>')
for b in (-R*.66, -R*.33, 0, R*.33, R*.66):
    P1, P2 = at(C1, 0, b), at(C2, 0, b); add(f'<line x1="{f(P1[0])}" y1="{f(P1[1])}" x2="{f(P2[0])}" y2="{f(P2[1])}"/>')
for k in range(1, 8):  # radis de la cúpula (mitja lluna nord)
    t = math.radians(ang + 180 + 90 - 180 * k / 8)
    add(f'<line x1="{C1[0]}" y1="{C1[1]}" x2="{f(C1[0]+R*math.cos(t))}" y2="{f(C1[1]+R*math.sin(t))}"/>')
for rr in (R*.38, R*.7):
    a1, b1 = at(C1, 0, rr), at(C1, 0, -rr)
    add(f'<path d="M{f(a1[0])},{f(a1[1])} A{f(rr)},{f(rr)} 0 0 0 {f(b1[0])},{f(b1[1])}"/>')
for k in range(1, 8):
    t = math.radians(ang + 90 - 180 * k / 8)
    add(f'<line x1="{C2[0]}" y1="{C2[1]}" x2="{f(C2[0]+R*math.cos(t))}" y2="{f(C2[1]+R*math.sin(t))}"/>')
add('</g>')
add(f'<path d="{tent}" fill="none" stroke="{INK}" stroke-width="6"/>')
# Escenari
S = [at(C2, -38, -132), at(C2, -38, 132), at(C2, 62, 118), at(C2, 62, -118)]
add(f'<polygon points="{pts(S)}" fill="{INK}"/>')
sc = at(C2, 12, 0)
T(sc[0] + 4, sc[1] + 12, 'ESCENARIO', 'stg', 'middle', rot=ang - 90)
# FOH
add(f'<rect x="{C1[0]-22}" y="{C1[1]-22}" width="44" height="44" fill="{BG}" stroke="{INK}" stroke-width="3" transform="rotate({f(ang-90)} {C1[0]} {C1[1]})"/>')
T(C1[0], C1[1] + 7, 'FOH', 'foh', 'middle')
T(C1[0], C1[1] + 48, 'LIMITADOR', 'tech', 'middle')
# Nom de la carpa al flanc est
for txt, a, cls in (('BLACK', 140, 'hangar'), ('HANGAR', 192, 'hangar'), ('CARPA 40 × 85 M', 226, 'tech')):
    q = at(C1, a, 0); T(q[0], q[1], txt, cls, 'middle', rot=ang - 90)

# =====================================================================  ESTRUCTURES I SERVEIS
def rbox(x, y, w, h, rot=0, fill=FIELD, stroke=INK, sw=2.5, op=1, extra=''):
    add(f'<rect x="{f(x-w/2)}" y="{f(y-h/2)}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" transform="rotate({rot} {x} {y})"{extra}/>')
def truss(x, y, w, h, rot):
    n = max(2, round(h / w)); s = h / n
    d = ''.join(f'M{-w/2},{-h/2+i*s:.1f} L{w/2},{-h/2+(i+1)*s:.1f} M{w/2},{-h/2+i*s:.1f} L{-w/2},{-h/2+(i+1)*s:.1f} ' for i in range(n))
    add(f'<g transform="translate({x} {y}) rotate({rot})" stroke="#5c5f66" fill="none" stroke-width="2">'
        f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" fill="{FIELD}"/><path d="{d}" stroke-width="1.4"/></g>')
# estructures (truss) sense etiqueta
truss(732, 222, 36, 236, 21); truss(1230, 530, 40, 80, 0); truss(1260, 822, 44, 216, 44)
# foodtrucks (camionetes)
for x in (885, 960, 1035, 1100):
    y = 112 - (x - 885) * .06
    add(f'<g transform="translate({x} {f(y)}) rotate(-4)"><rect x="-26" y="-13" width="38" height="26" fill="#1d1f24" stroke="{INK}" stroke-width="2.5"/>'
        f'<path d="M12,-9 H22 L28,-1 V13 H12 Z" fill="#1d1f24" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/></g>')
# producció: containers
rbox(1032, 459, 96, 20, -1, '#1d1f24'); rbox(1150, 515, 30, 50, 0, '#1d1f24')
# box media (casetes) dins el seu recinte
add(f'<polygon points="375,1062 470,1078 512,1150 470,1262 382,1250" fill="{FIELD}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round" opacity=".9"/>')
for (x, y, w, h, r) in ((418, 1128, 34, 92, 38), (458, 1142, 34, 92, 38), (440, 1208, 34, 80, 38), (478, 1222, 30, 60, 38)):
    rbox(x, y, w, h, r, '#1d1f24', sw=2)
# acreditacions, casetes (cashless 2), caseta recàrrega nord
rbox(1752, 882, 28, 74, -28, '#1d1f24'); rbox(1497, 512, 24, 60, -22, '#1d1f24'); rbox(1486, 570, 24, 60, -22, '#1d1f24')
rbox(1168, 96, 46, 22, 18, '#1d1f24')
# WC: blocs de cabines
def cabins(x, y, n, rot, cw=13):
    g = f'<g transform="translate({x} {y}) rotate({rot})">'
    g += f'<rect x="{-n*cw/2}" y="-9" width="{n*cw}" height="18" fill="#1d1f24" stroke="{INK}" stroke-width="2"/>'
    g += ''.join(f'<path d="M{-n*cw/2+i*cw},-9 V9" stroke="{INK}" stroke-width="1" opacity=".6"/>' for i in range(1, n))
    add(g + '</g>')
cabins(1262, 188, 8, -25); cabins(1288, 236, 8, -25); cabins(1240, 150, 5, -25)
cabins(1655, 742, 7, 58); cabins(1690, 800, 7, 58); cabins(1612, 715, 4, 10)
# lockers
for i in range(8):
    for j in range(2):
        if i > 5 and j: continue
        x, y = 1190 + i*27 + j*16, 936 + i*19 - j*24
        rbox(x, y, 15, 15, 45, 'none', MUTED, 2)
# ambulàncies: zona fora de la tanca
add(f'<rect x="1540" y="498" width="74" height="84" fill="none" stroke="{RED}" stroke-width="2.5" stroke-dasharray="7 6" transform="rotate(-22 1577 540)"/>')

# Sortides d'emergència (vermell) i portes principals (blanc)
EXITS = [('A5', (1215,85),(1255,100), (1238,72), 'middle'), ('A4', (1385,320),(1400,345), (1414,326), 'start'),
         ('B3', (812,915),(840,880), (812,936), 'middle'), ('A7', (925,905),(955,880), (968,878), 'start'),
         ('A8', (1280,1030),(1305,1035), (1292,1060), 'middle'), ('A9', (650,926),(700,946), (676,975), 'middle'),
         ('A10', (530,848),(545,888), (518,878), 'end'), ('B2', (518,1096),(545,1084), (552,1114), 'start'),
         ('B1', (385,1050),(400,1070), (376,1066), 'end'), ('B1', (384,1190),(408,1208), (374,1206), 'end'),
         ('', (690,1268),(775,1318), None, ''), ('', (1245,1270),(1220,1310), None, '')]
for code, a, b, lp, an in EXITS:
    add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{RED}" stroke-width="10" stroke-linecap="round"/>')
    if code: T(lp[0], lp[1], code, 'xcode', an)
# accessos d'emergència (vehicles i equips)
for a, b in (((1458,452),(1474,482)), ((1428,1052),(1447,1040))):
    add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{RED}" stroke-width="10" stroke-dasharray="6 5"/>')
T(1462, 1066, 'ACCESO EQUIPOS', 'xcode'); T(1462, 1086, 'EMERGENCIA', 'xcode')
# portes principals
for a, b in (((1430,400),(1452,433)), ((1515,968),(1560,940)), ((1572,926),(1610,905))):
    add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')

# Generadors (capa tècnica: es llegeix fent zoom)
def gen(x, y): add(f'<rect x="{x-8}" y="{y-8}" width="16" height="16" fill="{BG}" stroke="{MUTED}" stroke-width="2.5"/><path d="M{x+2},{y-6} L{x-3},{y+1} H{x+2} L{x-2},{y+6}" stroke="{INK}" stroke-width="1.6" fill="none"/>')
for (x, y) in ((1380,104),(1386,128),(461,940),(481,946),(448,968),(437,1000),(1467,1128),(1490,1148),(1117,600)):
    gen(x, y)
T(1404, 104, 'G2 · 60 kVA', 'tech'); T(1404, 132, 'G1 · 160 kVA', 'tech')
T(422, 900, 'kVA', 'tech', 'end'); T(422, 924, 'G3 200', 'tech', 'end'); T(422, 946, 'G5 250', 'tech', 'end')
T(422, 968, 'G4 500', 'tech', 'end'); T(418, 1006, 'G6 40', 'tech', 'end')
T(1510, 1124, 'G7 · 100 kVA', 'tech'); T(1510, 1170, 'G8 · 40 kVA', 'tech')
T(1137, 606, 'G9 · 40 kVA', 'tech')

# =====================================================================  PICTOGRAMES
ICON = {
    'in':   '<path d="M-12,0 H11 M3,-8 L11,0 L3,8" fill="none" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>',
    'out':  '<path d="M-6,-12 H-12 V12 H-6 M-3,0 H13 M6,-7 L13,0 L6,7" fill="none" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
    'wc':   '<text y="7" class="ico" text-anchor="middle">WC</text>',
    'eur':  '<text y="9" class="icoe" text-anchor="middle">€</text>',
    'lock': '<rect x="-10" y="-3" width="20" height="15" rx="2"/><path d="M-6,-3 V-7 a6,6 0 0 1 12,0 V-3" fill="none" stroke-width="3.5"/>',
    'drop': '<path d="M0,-15 C7,-5 11,0 11,5 a11,11 0 0 1 -22,0 C-11,0 -7,-5 0,-15 Z"/>',
    'cam':  '<rect x="-14" y="-9" width="20" height="18" rx="2.5"/><path d="M8,-3 L15,-8 V8 L8,3 Z"/>',
    'id':   '<rect x="-13" y="-10" width="26" height="20" rx="2.5" fill="none" stroke-width="3.2"/><circle cx="-4.5" cy="-2" r="3.6"/><path d="M3,-3 H8 M3,3 H8 M-10,7 C-8,2 -1,2 1,7" fill="none" stroke-width="2.4"/>',
    'food': '<path d="M-7,-13 V13 M-11,-13 V-5 a4,4 0 0 0 8,0 V-13 M7,13 V-13 C13,-9 13,-1 7,1" fill="none" stroke-width="3.2" stroke-linecap="round"/>',
    'cross':'<path d="M-4.5,-13 H4.5 V-4.5 H13 V4.5 H4.5 V13 H-4.5 V4.5 H-13 V-4.5 H-4.5 Z"/>',
    'box':  '<rect x="-12" y="-11" width="24" height="22" fill="none" stroke-width="3.4"/><path d="M-12,-3 H12 M-4,-11 V-3 M4,-11 V-3" stroke-width="3"/>',
}
R_M = 30
def mk(x, y, ic, red=False, r=R_M):
    c = RED if red else INK
    add(f'<g transform="translate({x} {y})"><circle r="{r+5}" fill="{BG}"/><circle r="{r}" fill="{c}"/><g fill="{BG}" stroke="{BG}" stroke-width="0">{ICON[ic]}</g></g>')
def lab(x, y, label, sub='', an='start', cls='lbl', subdy=30):
    T(x, y, label, cls, an)
    if sub: T(x, y + subdy, sub, 'sub', an)

# Entrada / sortida (amb fletxa de flux)
mk(1600, 990, 'in', r=36)
lab(1648, 1010, 'ENTRADA', 'PRINCIPAL · A1–A2')
mk(1498, 382, 'out', r=36)
lab(1546, 395, 'SALIDA', 'PRINCIPAL · A3')
mk(1752, 882, 'id')
lab(1792, 894, 'ACREDITACIONES', '', 'start', 'lbl3')
mk(950, 172, 'food'); lab(950, 258, 'FOODTRUCKS', '', 'middle')
mk(1188, 156, 'eur'); T(1144, 163, 'CASHLESS', 'sub', 'end')
mk(1436, 560, 'eur'); T(1436, 616, 'CASHLESS', 'sub', 'middle')
mk(1292, 226, 'wc'); mk(1658, 772, 'wc')
mk(1160, 888, 'drop'); lab(1116, 932, 'AGUA', 'GRATIS', 'end')
mk(1232, 1008, 'lock'); lab(1188, 1046, 'LOCKERS', '', 'end', 'lbl2')
mk(1028, 520, 'box'); lab(1062, 392, 'CONTAINERS', 'PRODUCCIÓN', 'middle', 'lbl2', 26)
mk(445, 1170, 'cam'); lab(372, 1312, 'BOX MEDIA', 'CASETAS', 'start')
mk(1577, 540, 'cross', red=True); lab(1622, 532, 'EMERGENCIAS', 'AMBULANCIAS', 'start', 'lbl2 red', 26)
T(1444, 462, 'ACCESO', 'xcode', 'end'); T(1444, 482, 'VEHÍCULOS', 'xcode', 'end')

# =====================================================================  CARTELA, LLEGENDA, NORD, ESCALA
def cross(x, y, s=14, c=INK, w=2): add(f'<path d="M{x-s},{y} H{x+s} M{x},{y-s} V{y+s}" stroke="{c}" stroke-width="{w}"/>')
# marc tipus carta
add(f'<rect x="{X0+18}" y="{Y0+18}" width="{W-36}" height="{H-36}" fill="none" stroke="{RULE}" stroke-width="2"/>')
for cx in (X0+18, X1-18):
    for cy in (Y0+18, Y1-18): cross(cx, cy, 16, INK, 2.5)
for gx in range(400, X1-20, 100):
    add(f'<path d="M{gx},{Y0+18} v10 M{gx},{Y1-18} v-10" stroke="{RULE}" stroke-width="2"/>')
for gy in range(100, Y1-20, 100):
    add(f'<path d="M{X0+18},{gy} h10 M{X1-18},{gy} h-10" stroke="{RULE}" stroke-width="2"/>')

# Títol (NE, sobre l'entorn apagat)
tx, ty = 1680, 58
add(f'<rect x="{tx-20}" y="{ty}" width="{X1-tx-18}" height="280" fill="{BG}"/>')
add(f'<path d="M{tx-20},{ty} V{ty+280}" stroke="{RULE}" stroke-width="2"/>')
T(tx, ty + 34, 'PLANO DEL RECINTO', 'kick')
T(tx - 3, ty + 104, 'EL PLANO', 'title')
add(f'<path d="M{tx},{ty+136} H{X1-56}" stroke="{INK}" stroke-width="3"/>')
T(tx, ty + 176, 'BLACK HANGAR × DURO', 'mono')
T(tx, ty + 206, 'CAN GUITET · MONTMELÓ', 'mono dimt')
T(tx, ty + 236, '5–6 DIC 2026 · 11–23 H', 'mono dimt')
cross(tx - 20, ty, 12); cross(tx - 20, ty + 280, 12)

# Llegenda (SE)
lx, ly, lw, lh = 1786, 1200, X1 - 1786 - 40, 300
add(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="{BG}" stroke="{RULE}" stroke-width="2"/>')
for cx in (lx, lx + lw):
    for cy in (ly, ly + lh): cross(cx, cy, 10)
T(lx + 24, ly + 40, 'LEYENDA', 'kick')
rows = [('line', RED, 'Salida emergencia'), ('gate', INK, 'Puerta principal'), ('walk', MUTED, 'Recorrido'),
        ('gen', '', 'Generador'), ('truss', '', 'Estructura'), ('fence', INK, 'Valla del recinto')]
for i, (k, c, s) in enumerate(rows):
    y = ly + 84 + i * 37; x = lx + 24
    if k == 'line': add(f'<line x1="{x}" y1="{y}" x2="{x+40}" y2="{y}" stroke="{RED}" stroke-width="10" stroke-linecap="round"/>')
    if k == 'gate': add(f'<line x1="{x}" y1="{y}" x2="{x+40}" y2="{y}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
    if k == 'walk': add(f'<line x1="{x}" y1="{y}" x2="{x+40}" y2="{y}" stroke="{MUTED}" stroke-width="5" stroke-dasharray="2 12" stroke-linecap="round"/>')
    if k == 'gen': gen(x + 20, y)
    if k == 'truss':
        add(f'<g transform="translate({x+20} {y})"><rect x="-20" y="-9" width="40" height="18" fill="none" stroke="#5c5f66" stroke-width="2"/><path d="M-20,-9 L0,9 L20,-9 M-20,9 L0,-9 L20,9" stroke="#5c5f66" stroke-width="1.4" fill="none"/></g>')
    if k == 'fence': add(f'<line x1="{x}" y1="{y}" x2="{x+40}" y2="{y}" stroke="{INK}" stroke-width="3"/>')
    T(x + 58, y + 8, s, 'leg')

# Nord + escala (SO, fora del recinte)
nx, ny = 400, 1440
add(f'<g transform="translate({nx} {ny})"><circle r="34" fill="none" stroke="{RULE}" stroke-width="2"/>'
    f'<path d="M0,-28 L11,10 L0,3 Z" fill="{INK}"/><path d="M0,-28 L-11,10 L0,3 Z" fill="{MUTED}"/></g>')
T(nx, ny - 46, 'N', 'kick', 'middle')
PXM = 7.8; sx, sy = 470, 1462
add(f'<path d="M{sx},{sy-10} V{sy} H{f(sx+50*PXM)} V{sy-10} M{f(sx+25*PXM)},{sy} V{sy-6}" fill="none" stroke="{INK}" stroke-width="2.5"/>')
add(f'<rect x="{sx}" y="{sy-4}" width="{f(25*PXM)}" height="4" fill="{INK}"/>')
T(sx, sy + 28, '0', 'tech'); T(sx + 25*PXM, sy + 28, '25', 'tech', 'middle'); T(sx + 50*PXM, sy + 28, '50 M', 'tech', 'middle')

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
mono = pick(('mono', 'sub', 'tech', 'xcode', 'kick', 'zone', 'road', 'ico', 'foh'))
nimb = pick(('lbl', 'lbl2', 'lbl3', 'leg', 'stg', 'icoe'))
anyb = pick(('title', 'hangar'))
css = (font('MartianMono.woff2', mono, 'M') + font('NimbusSanL-Bold.woff2', nimb, 'N') + font('Anybody.woff2', anyb, 'A') +
       f"""text{{fill:{INK}}}
.title{{font:900 66px 'A';font-stretch:118%;letter-spacing:0}}
.hangar{{font:900 46px 'A';font-stretch:112%;letter-spacing:3px}}
.stg{{font:700 35px 'N';fill:{BG};letter-spacing:1.5px}}
.lbl{{font:700 46px 'N';letter-spacing:.5px}}
.lbl2{{font:700 38px 'N';letter-spacing:.5px}}
.lbl3{{font:700 32px 'N';letter-spacing:.3px}}
.red{{fill:{RED}}}
.leg{{font:700 24px 'N'}}
.sub{{font:500 17px 'M';fill:{MUTED};letter-spacing:2px}}
.tech{{font:400 15px 'M';fill:{MUTED};letter-spacing:1px}}
.xcode{{font:700 14px 'M';fill:{RED};letter-spacing:1px}}
.kick{{font:700 17px 'M';letter-spacing:4px;fill:{INK}}}
.mono{{font:600 21px 'M';letter-spacing:3px}}
.dimt{{fill:{MUTED};font-weight:400}}
.zone{{font:500 26px 'M';fill:#3a3d44;letter-spacing:14px}}
.road{{font:500 15px 'M';fill:#4a4d54;letter-spacing:5px}}
.foh{{font:800 15px 'M';letter-spacing:1px}}
.ico{{font:800 17px 'M';fill:{BG}}}
.icoe{{font:700 30px 'N';fill:{BG}}}""")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0} {W} {H}" width="{W}" height="{H}">'
       f'<defs><style>{css}</style>'
       f'<pattern id="dots" width="25" height="25" patternUnits="userSpaceOnUse"><circle cx="12.5" cy="12.5" r="1.3" fill="#ffffff" opacity=".08"/></pattern>'
       f'<pattern id="canopy" width="60" height="52" patternUnits="userSpaceOnUse">'
       f'<circle cx="14" cy="14" r="11" fill="none" stroke="{CANOPY}" stroke-width="2.2"/><circle cx="44" cy="10" r="8" fill="none" stroke="{CANOPY}" stroke-width="2.2"/>'
       f'<circle cx="32" cy="36" r="12" fill="none" stroke="{CANOPY}" stroke-width="2.2"/><circle cx="56" cy="40" r="7" fill="none" stroke="{CANOPY}" stroke-width="2.2"/>'
       f'<circle cx="4" cy="44" r="6" fill="none" stroke="{CANOPY}" stroke-width="2.2"/></pattern>'
       f'</defs>' + ''.join(out) + '</svg>')
OUT.write_text(svg, encoding='utf-8')
print(OUT, len(svg) // 1024, 'KB')
print(f'viewBox {X0} {Y0} {W} {H}')
for n, (x, y) in {'escenario': (660, 822), 'entrada': (1560, 935), 'acreditaciones': (1752, 882), 'salida A3': (1430, 400), 'box media': (445, 1200)}.items():
    print(f'  {n:15s} fx={(x-X0)/W:.4f} fy={(y-Y0)/H:.4f}')
