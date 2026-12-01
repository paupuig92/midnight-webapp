#!/usr/bin/env python3
"""Plànol del Duro / Black Hangar dibuixat a mà (01-12-2026) a partir del PDF tècnic (CFA 1.0, 1/600).
Coordenades = píxels del PDF retallat i escalat a 2000 px d'ample (x cap a l'est, y cap al sud; ~7,8 px per metre).
Genera un SVG amb les fonts del festival incrustades (només les lletres que surten): nítid amb qualsevol zoom.
Ús: python3 plano.py <carpeta img del festival> <sortida.svg>"""
import base64, io, math, sys, pathlib
from fontTools import subset
from fontTools.ttLib import TTFont

IMG = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2])
VB = (60, 0, 1890, 1560)  # x, y, amplada, alçada

BG, PANEL, INK, MUTED, RULE, LINE = '#050608', '#0f1013', '#f5f5f5', '#9a9ca2', '#2a2c31', '#3d4046'
RED, AMBER = '#ff2d3f', '#f2b200'

out = []
def add(s): out.append(s)
def pts(P): return ' '.join(f'{x:.0f},{y:.0f}' for x, y in P)
texts = []  # per saber quines lletres cal incrustar
def T(x, y, s, cls, anchor='start', rot=None, extra=''):
    texts.append((cls, s))
    tr = f' transform="rotate({rot} {x:.0f} {y:.0f})"' if rot is not None else ''
    add(f'<text x="{x:.0f}" y="{y:.0f}" class="{cls}" text-anchor="{anchor}"{tr}{extra}>{s}</text>')

# ---------- Fons
add(f'<rect x="{VB[0]}" y="{VB[1]}" width="{VB[2]}" height="{VB[3]}" fill="{BG}"/>')
add(f'<rect x="{VB[0]}" y="{VB[1]}" width="{VB[2]}" height="{VB[3]}" fill="url(#dots)"/>')

# Entorn: el camp de l'oest, la carretera de l'est i els talussos (en gris molt fosc, només per situar-se)
add(f'<path d="M60,1110 C200,1060 380,960 470,760 C510,600 545,380 580,0 L60,0 Z" fill="#0b0c0f" stroke="{RULE}" stroke-width="2"/>')
add(f'<path d="M1470,0 C1490,300 1560,620 1600,900 C1620,1060 1625,1300 1640,1560 L1720,1560 C1700,1290 1690,1040 1670,880 C1630,600 1560,280 1545,0 Z" fill="#0b0c0f" stroke="{RULE}" stroke-width="2"/>')
add(f'<path d="M1585,0 C1640,280 1720,560 1850,820 L1950,960 L1950,600 C1840,420 1760,200 1700,0 Z" fill="#0a0b0d" stroke="{RULE}" stroke-width="2"/>')
add(f'<path d="M1745,0 C1800,200 1880,380 1950,470 L1950,0 Z" fill="#0a0b0d" stroke="{RULE}" stroke-width="2"/>')
# camí d'accés (cap a la rotonda)
add(f'<path d="M1470,1000 C1530,1060 1580,1100 1600,1200" fill="none" stroke="{LINE}" stroke-width="16" stroke-linecap="round" opacity=".55"/>')

# ---------- Recinte (la tanca del PDF)
FENCE = [(660,330),(740,110),(1000,90),(1215,85),(1255,110),(1340,290),(1385,320),(1445,425),(1475,480),(1545,615),
         (1575,690),(1650,700),(1720,830),(1610,905),(1520,965),(1460,1020),(1405,1075),(1250,1290),(1125,1500),
         (700,1270),(510,1130),(385,1050),(440,900),(500,840),(525,720),(615,540)]
add(f'<clipPath id="rc"><polygon points="{pts(FENCE)}"/></clipPath>')
add(f'<polygon points="{pts(FENCE)}" fill="{PANEL}"/>')
# bosc (sud i oest): puntets dins del recinte
add(f'<g clip-path="url(#rc)"><path d="M500,1060 C700,980 900,1000 1080,1060 C1200,1100 1300,1120 1400,1080 L1300,1560 L400,1560 Z" fill="url(#wood)"/></g>')
T(880, 1250, 'BOSQUE', 'dim', 'middle')
add(f'<polygon points="{pts(FENCE)}" fill="none" stroke="{INK}" stroke-width="2.5" stroke-dasharray="14 8" opacity=".55"/>')

# camins interiors (els principals del PDF)
add(f'<path d="M800,860 C900,840 1000,850 1100,860 C1250,880 1400,930 1520,960" fill="none" stroke="{LINE}" stroke-width="22" stroke-linecap="round" opacity=".5"/>')
add(f'<path d="M800,860 C1000,760 1250,620 1460,440" fill="none" stroke="{LINE}" stroke-width="18" stroke-linecap="round" opacity=".35"/>')

# ---------- La carpa (Black Hangar): dues mitges llunes i el rectangle
C1, C2, R = (790, 500), (670, 812), 148
ax = (C2[0]-C1[0], C2[1]-C1[1]); L = math.hypot(*ax); u = (ax[0]/L, ax[1]/L); p = (-u[1], u[0])
def at(c, a, b): return (c[0] + u[0]*a + p[0]*b, c[1] + u[1]*a + p[1]*b)
ang = math.degrees(math.atan2(u[1], u[0]))
A1, A2, B1, B2 = at(C1, 0, R), at(C2, 0, R), at(C2, 0, -R), at(C1, 0, -R)
tent = f'M{A1[0]:.0f},{A1[1]:.0f} L{A2[0]:.0f},{A2[1]:.0f} A{R},{R} 0 0 0 {B1[0]:.0f},{B1[1]:.0f} L{B2[0]:.0f},{B2[1]:.0f} A{R},{R} 0 0 0 {A1[0]:.0f},{A1[1]:.0f} Z'
add(f'<path d="{tent}" fill="#16171b"/>')
add(f'<clipPath id="tc"><path d="{tent}"/></clipPath><g clip-path="url(#tc)" stroke="{INK}" stroke-width="1.3" opacity=".22">')
for k in range(-6, 15):  # travessers (com el logo)
    a = k * L / 8
    P1, P2 = at(C1, a, -R), at(C1, a, R); add(f'<line x1="{P1[0]:.0f}" y1="{P1[1]:.0f}" x2="{P2[0]:.0f}" y2="{P2[1]:.0f}"/>')
for b in (-R*.5, 0, R*.5):  # llargs
    P1, P2 = at(C1, -R, b), at(C2, R, b); add(f'<line x1="{P1[0]:.0f}" y1="{P1[1]:.0f}" x2="{P2[0]:.0f}" y2="{P2[1]:.0f}"/>')
for k in range(9):  # radis de la cúpula
    t = math.radians(ang + 90 + 180 * k / 8)
    add(f'<line x1="{C1[0]}" y1="{C1[1]}" x2="{C1[0]+R*math.cos(t)+0:.0f}" y2="{C1[1]+R*math.sin(t)*-1*-1:.0f}"/>')
add('</g>')
add(f'<path d="{tent}" fill="none" stroke="{INK}" stroke-width="4"/>')
# Escenari: a la punta de C2, de cara a la cúpula
S = [at(C2, -38, -132), at(C2, -38, 132), at(C2, 62, 118), at(C2, 62, -118)]
add(f'<polygon points="{pts(S)}" fill="{INK}"/>')
sc = at(C2, 18, 0)
T(sc[0], sc[1] + 9, 'ESCENARIO', 'stg', 'middle', rot=ang - 90)
# FOH (limitador de so) al centre de la cúpula
add(f'<rect x="{C1[0]-20}" y="{C1[1]-20}" width="40" height="40" fill="{BG}" stroke="{INK}" stroke-width="3" transform="rotate({ang-90} {C1[0]} {C1[1]})"/>')
T(C1[0], C1[1] + 6, 'FOH', 'mono b', 'middle')
# nom de la carpa al llarg de l'eix
mid = at(C1, L * .42, -R - 34)
T(mid[0], mid[1] + 9, 'BLACK HANGAR', 'hangar', 'middle', rot=ang - 180)

# ---------- Sortides d'emergència (segments vermells del PDF)
EXITS = [((1215,85),(1255,100)), ((1385,320),(1400,345)), ((1515,968),(1560,940)), ((1575,925),(1610,905)),
         ((1430,1040),(1460,1020)), ((1245,1270),(1220,1310)), ((710,1265),(780,1300)), ((385,1050),(400,1070)),
         ((505,1135),(525,1120)), ((380,1155),(420,1185)), ((812,915),(840,880)), ((925,905),(955,880)),
         ((1280,1030),(1305,1035)), ((520,1095),(545,1085))]
for (a, b) in EXITS:
    add(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="{RED}" stroke-width="9" stroke-linecap="round"/>')

# ---------- Estructures i serveis
def box(x, y, w, h, rot=0, fill='none', sw=2.5, op=1):
    add(f'<rect x="{x-w/2:.0f}" y="{y-h/2:.0f}" width="{w}" height="{h}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" opacity="{op}" transform="rotate({rot} {x} {y})"/>')
# foodtrucks
for x in (885, 960, 1035, 1092): box(x, 108 - (x-885)*.06, 50, 26, -4, '#1d1f24')
# containers i contenidors (zona de producció)
add(f'<polyline points="950,545 950,480 1105,475 1105,560" fill="none" stroke="{INK}" stroke-width="2" opacity=".5"/>')
box(990, 498, 70, 30, -1, '#1d1f24'); box(1040, 530, 30, 60, 0, '#1d1f24'); box(1055, 462, 96, 18, -2, '#1d1f24')
# estructures (truss) sense etiqueta al PDF
for (x, y, w, h, r) in ((728, 222, 34, 230, 22), (1228, 532, 34, 74, 0), (1255, 822, 40, 200, 52)):
    box(x, y, w, h, r, '#141519', 2, .8)
# casetes del box media / backstage (SO)
for (x, y, w, h, r) in ((420, 1135, 38, 100, 38), (462, 1150, 38, 100, 38), (447, 1205, 38, 100, 38), (478, 1225, 34, 70, 38)):
    box(x, y, w, h, r, '#1d1f24')
# organització / camerinos (fora de la tanca, a l'oest)
box(122, 925, 40, 120, 20, '#1d1f24'); box(150, 895, 40, 120, 20, '#1d1f24')
# acreditacions, casetes de confinament, recàrrega
box(1752, 882, 26, 70, -28, '#1d1f24'); box(1500, 514, 22, 58, -22, '#1d1f24'); box(1488, 570, 22, 58, -22, '#1d1f24'); box(1168, 96, 42, 20, 18, '#1d1f24')
# WC (cabines)
for (x, y, r) in ((1290, 175, -25), (1305, 225, -25), (1660, 730, 60), (1690, 790, 60)):
    box(x, y, 70, 22, r, '#1d1f24', 1.5)
# lockers
for i in range(6):
    for j in range(2): box(1262 + i*24 + j*14, 945 + i*20 - j*22 + 40, 15, 15, 45, 'none', 1.8)
# ambulàncies (fora de la tanca)
add(f'<rect x="1545" y="500" width="70" height="70" fill="none" stroke="{RED}" stroke-width="2.5" stroke-dasharray="6 5" transform="rotate(-22 1580 535)"/>')

# Generadors: petits quadrats grocs amb la potència (per a tècnics)
GEN = [((1382, 104), 'G1·G2', '160+60 kVA', 'start'), ((462, 955), 'G3–G6', '1.040 kVA', 'end'),
       ((1117, 600), 'G9', '40 kVA', 'start'), ((1475, 1140), 'G7·G8', '140 kVA', 'start')]
for (x, y), n, k, an in GEN:
    add(f'<rect x="{x-9}" y="{y-9}" width="18" height="18" fill="{AMBER}"/>')
    dx = -16 if an == 'end' else 16
    T(x + dx, y - 1, n, 'gen', an); T(x + dx, y + 15, k, 'gen2', an)

# ---------- Punts amb icona i etiqueta
ICON = {
    'in':   '<path d="M-9,0 H8 M2,-6 L8,0 L2,6" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
    'out':  '<path d="M-8,0 H9 M3,-6 L9,0 L3,6" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
    'wc':   '<text y="5" class="ico" text-anchor="middle">WC</text>',
    'eur':  '<text y="6" class="ico2" text-anchor="middle">€</text>',
    'lock': '<rect x="-7" y="-2" width="14" height="10" rx="1.5"/><path d="M-4.5,-2 V-5 a4.5,4.5 0 0 1 9,0 V-2" fill="none" stroke-width="2.4"/>',
    'drop': '<path d="M0,-10 C5,-3 8,1 8,4 a8,8 0 0 1 -16,0 C-8,1 -5,-3 0,-10 Z"/>',
    'cam':  '<rect x="-10" y="-6" width="14" height="12" rx="2"/><path d="M5,-2 L11,-6 V6 L5,2 Z"/>',
    'id':   '<rect x="-9" y="-7" width="18" height="14" rx="2" fill="none" stroke-width="2.4"/><circle cx="-3" cy="-1" r="2.6"/><path d="M2,-2 H6 M2,2 H6 M-7,5 C-6,2 0,2 1,5" fill="none" stroke-width="1.8"/>',
    'food': '<path d="M-5,-9 V9 M-8,-9 V-3 a3,3 0 0 0 6,0 V-9 M5,9 V-9 C9,-6 9,0 5,1" fill="none" stroke-width="2.2" stroke-linecap="round"/>',
    'cross':'<path d="M-3,-9 H3 V-3 H9 V3 H3 V9 H-3 V3 H-9 V-3 H-3 Z"/>',
    'box':  '<rect x="-8" y="-8" width="16" height="16" fill="none" stroke-width="2.6"/><path d="M-8,-2 H8" stroke-width="2.6"/>',
    'star': '<path d="M0,-10 L3,-3 L10,-3 L4.5,1.5 L6.5,9 L0,4.5 L-6.5,9 L-4.5,1.5 L-10,-3 L-3,-3 Z"/>',
}
def poi(x, y, ic, label, sub='', lx=None, ly=None, an='start', red=False, big=False):
    c = RED if red else INK
    lx = x + 30 if lx is None else lx; ly = y + 6 if ly is None else ly
    add(f'<g transform="translate({x} {y})"><circle r="{22 if big else 19}" fill="{c}"/><g fill="{BG}" stroke="{BG}" stroke-width="0">{ICON[ic]}</g></g>')
    T(lx, ly, label, 'lbl', an)
    if sub: T(lx, ly + 20, sub, 'sub', an)

poi(1560, 990, 'in', 'ENTRADA', 'PRINCIPAL', lx=1585, ly=1010, big=True)
poi(1440, 370, 'out', 'SALIDA', 'PRINCIPAL', lx=1470, ly=362, big=True)
poi(1752, 882, 'id', 'ACREDITACIONES', '', lx=1752, ly=940, an='middle')
poi(1012, 160, 'food', 'FOODTRUCKS', '', lx=1012, ly=210, an='middle')
poi(1168, 140, 'eur', 'CASHLESS', 'RECARGA', lx=1196, ly=146)
poi(1440, 560, 'eur', 'CASHLESS', 'RECARGA', lx=1414, ly=596, an='end')
poi(1272, 270, 'wc', 'WC', '', lx=1245, ly=276, an='end')
poi(1640, 790, 'wc', 'WC', '', lx=1612, ly=796, an='end')
poi(1238, 1000, 'lock', 'LOCKERS', '', lx=1208, ly=1040, an='end')
poi(1170, 900, 'drop', 'AGUA', 'GRATIS', lx=1142, ly=905, an='end')
poi(1035, 600, 'box', 'CONTAINERS', 'PRODUCCIÓN', lx=1035, ly=650, an='middle')
poi(455, 1185, 'cam', 'BOX MEDIA', 'CASETAS', lx=420, ly=1302, an='middle')
poi(136, 910, 'star', 'ORGANIZACIÓN', 'CAMERINOS', lx=160, ly=1060, an='middle')
poi(1600, 520, 'cross', 'AMBULANCIAS', 'EMERGENCIAS', lx=1630, ly=500, red=True)

# ---------- Títol, nord, escala i llegenda
T(90, 92, 'EL PLANO', 'title')
T(92, 130, 'BLACK HANGAR × DURO', 'mono')
T(92, 154, 'CAN GUITET · MONTMELÓ', 'mono dimt')
# nord
add(f'<g transform="translate(580 240)"><circle r="30" fill="none" stroke="{LINE}" stroke-width="2"/><path d="M0,-24 L9,8 L0,2 L-9,8 Z" fill="{INK}"/></g>')
T(580, 298, 'N', 'mono b', 'middle')
# escala: ~7,8 px per metre (de l'ajust amb els punts GPS d'en Pau)
PXM = 7.8
add(f'<g transform="translate(92 230)"><path d="M0,0 V10 H{50*PXM:.0f} V0" fill="none" stroke="{INK}" stroke-width="2.5"/></g>')
T(92, 270, '0', 'gen2'); T(92 + 50*PXM, 270, '50 m', 'gen2', 'end')
# llegenda (cantonada SE)
lx, ly = 1700, 1150
add(f'<rect x="{lx-20}" y="{ly-46}" width="268" height="240" rx="10" fill="{PANEL}" stroke="{RULE}" stroke-width="2"/>')
T(lx, ly - 14, 'LEYENDA', 'mono b')
add(f'<line x1="{lx}" y1="{ly+18}" x2="{lx+34}" y2="{ly+18}" stroke="{RED}" stroke-width="9" stroke-linecap="round"/>'); T(lx + 50, ly + 24, 'Salida de emergencia', 'leg')
add(f'<line x1="{lx}" y1="{ly+62}" x2="{lx+34}" y2="{ly+62}" stroke="{INK}" stroke-width="2.5" stroke-dasharray="10 6" opacity=".6"/>'); T(lx + 50, ly + 68, 'Valla del recinto', 'leg')
add(f'<rect x="{lx+8}" y="{ly+97}" width="18" height="18" fill="{AMBER}"/>'); T(lx + 50, ly + 112, 'Generador', 'leg')
add(f'<rect x="{lx}" y="{ly+138}" width="34" height="22" fill="#16171b" stroke="{INK}" stroke-width="2.5"/>'); T(lx + 50, ly + 156, 'Carpa / caseta', 'leg')

# ---------- Fonts: només les lletres que es fan servir
def font(file, chars, name, axes=None):
    f = TTFont(IMG / file)
    o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['kern']; o.drop_tables += ['DSIG']
    s = subset.Subsetter(o); s.populate(text=''.join(chars) + ' ')
    s.subset(f)
    b = io.BytesIO(); f.flavor = 'woff2'; f.save(b)
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2');font-weight:100 900;font-stretch:50% 150%}}"
by = {}
for cls, s in texts:
    for c in cls.split(): by.setdefault(c, set()).update(s)
mono = set().union(*(by.get(k, set()) for k in ('mono', 'gen', 'gen2', 'sub', 'dim', 'ico')))
nimb = set().union(*(by.get(k, set()) for k in ('lbl', 'leg', 'stg', 'ico2')))
anyb = set().union(*(by.get(k, set()) for k in ('title', 'hangar')))
css = (font('MartianMono.woff2', mono, 'M') + font('NimbusSanL-Bold.woff2', nimb, 'N') + font('Anybody.woff2', anyb, 'A') +
       f"""text{{fill:{INK}}}
.title{{font:800 84px 'A';font-stretch:120%;letter-spacing:1px}}
.hangar{{font:800 30px 'A';font-stretch:125%;letter-spacing:5px;fill:{INK};opacity:.9}}
.stg{{font:700 26px 'N';fill:{BG};letter-spacing:2px}}
.lbl{{font:700 23px 'N';letter-spacing:.6px}}
.leg{{font:700 19px 'N'}}
.sub,.gen2{{font:400 13px 'M';fill:{MUTED};letter-spacing:1px}}
.gen{{font:700 14px 'M';fill:{AMBER}}}
.mono{{font:500 17px 'M';letter-spacing:2px}}
.mono.b{{font-weight:800}}
.dimt{{fill:{MUTED}}}
.dim{{font:500 22px 'M';fill:#4a4d54;letter-spacing:8px}}
.ico{{font:800 13px 'M';fill:{BG}}}
.ico2{{font:700 20px 'N';fill:{BG}}}""")

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VB[0]} {VB[1]} {VB[2]} {VB[3]}" width="{VB[2]}" height="{VB[3]}">'
       f'<defs><style>{css}</style>'
       f'<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.2" fill="#ffffff" opacity=".09"/></pattern>'
       f'<pattern id="wood" width="34" height="30" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="6" fill="none" stroke="#2c3a30" stroke-width="2"/><circle cx="25" cy="22" r="5" fill="none" stroke="#2c3a30" stroke-width="2"/></pattern>'
       f'</defs>' + ''.join(out) + '</svg>')
OUT.write_text(svg, encoding='utf-8')
print(OUT, len(svg) // 1024, 'KB')
