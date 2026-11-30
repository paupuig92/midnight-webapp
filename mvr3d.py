#!/usr/bin/env python3
"""Converteix un disseny d'escenari en MVR (el que exporten Vectorworks/WYSIWYG/grandMA, p. ex. el del Juanjo Reverte)
en un 3D lleuger per a la pestanya «Cámaras» de l'app (30-11-2026).

    python3 -I mvr3d.py "<fitxer>.mvr" festivals/<id>/img/3d-<nom>.json

Què fa: llegeix GeneralSceneDescription.xml i les peces .3ds de dins del .mvr, i cada peça la torna
- un segment (si és un tub: truss, bastida, estructura de la carpa), o
- una caixa (pantalles, taules, motors…). Les peces petites (grapes, cargols) i els cables es descarten.
Els focus (GDTF) queden com a punts. Resultat: ~250 kB de JSON (~45 kB comprimit) en lloc de ~20 MB.

Eixos: el MVR va en mm (x de través, y al llarg amb l'escenari a +y, z amunt). L'app va en cm a l'arxiu i en metres a l'app:
x al llarg (escenari a -x), y de través, z amunt, amb el 0 al centre de la carpa (capa «Estructura»).
Les capes del MVR es tradueixen a grups de color amb CAT (si un disseny nou porta capes amb altres noms, afegir-les aquí).
Necessita numpy (pip install numpy). No toca res més del repositori."""
import sys, os, re, io, json, struct, zipfile, xml.etree.ElementTree as ET
import numpy as np

CAT = {  # capa del MVR -> grup de l'app (sense grup = no surt)
    'Estructura': 'tent', 'Truss Lateral': 'truss', 'Prerigging': 'truss', 'Estructure DJ Both': 'truss', 'Truss Cableado': 'truss2',
    'Triangulo  Centro': 'tri', 'Triangulo Centro': 'tri', 'Motores 3d Main': 'motor',
    'Layher': 'scaf', 'Stage A': 'scaf', 'Layher Universo Makina': 'scaf', 'Screen Led': 'screen', 'Screen Triangle': 'screen',
    'Epix Strip IP': 'strip', 'Astera Fixtures': 'strip', 'Black Table': 'desk', 'Foh': 'desk', 'Stage B': 'desk', 'Dj Booth': 'desk',
    'Deck DJ Both': 'desk', 'Mixers': 'desk', 'PA': 'pa', 'Antiavalancha': 'barrier',
}
FIXC = {'Robe 150 Led Beam': 'f1', 'Pixel Line': 'f1', 'Robe 350 Front': 'f1', 'Ultimo Sharpy': 'f2', 'Par Led': 'f2'}  # la resta (hazer, SFX…) no surt
MINSEG = {'scaf': .4, 'truss': 1, 'truss2': 1, 'tri': .9}  # m: segments més curts no surten (diagonals de truss: soroll a 100 m)
MINBOX = {'scaf': 999, 'motor': .6, 'tent': 999, 'truss': 999, 'truss2': 999, 'tri': 999}  # m: caixes més petites no surten (per defecte .15). Carpa: cap (són les lones/plaques: taparien tot)

def read3ds(b):
    meshes = []
    def walk(o, end, cur):
        while o + 6 <= end:
            cid, ln = struct.unpack_from('<HI', b, o)
            if ln < 6: break
            e = min(o + ln, end)
            if cid in (0x4D4D, 0x3D3D, 0x4100): walk(o + 6, e, cur)
            elif cid == 0x4000:
                p = b.index(b'\0', o + 6) + 1; m = {}; meshes.append(m); walk(p, e, m)
            elif cid == 0x4110 and cur is not None:
                n = struct.unpack_from('<H', b, o + 6)[0]; cur['v'] = np.frombuffer(b, '<f4', n * 3, o + 8).reshape(n, 3).astype(float)
            elif cid == 0x4120 and cur is not None:
                n = struct.unpack_from('<H', b, o + 6)[0]; cur['f'] = np.frombuffer(b, '<u2', n * 4, o + 8).reshape(n, 4)[:, :3].astype(np.int64)
            o = e
    walk(0, len(b), None)
    return [m for m in meshes if 'v' in m and 'f' in m]

def matrix(el):
    M = np.eye(4); m = el.find('Matrix')
    if m is not None and m.text:
        r = [list(map(float, x.split(','))) for x in re.findall(r'\{([^}]*)\}', m.text)]
        M[:3, :3] = r[:3]; M[3, :3] = r[3]   # MVR: vectors fila (p' = p · M)
    return M

def load(path):
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read('GeneralSceneDescription.xml'))
    names = set(z.namelist()); symdefs = {s.get('uuid'): s for s in root.iter('Symdef')}
    meshes, fixtures, cache = {}, {}, {}
    def geoms(cont, M, layer):
        for g in (cont if cont is not None else []):
            Mg = matrix(g) @ M
            if g.tag == 'Geometry3D':
                fn = g.get('fileName')
                if fn not in cache: cache[fn] = read3ds(z.read(fn)) if fn in names and fn.lower().endswith('.3ds') else []
                for m in cache[fn]:
                    meshes.setdefault(layer, []).append(((np.c_[m['v'], np.ones(len(m['v']))] @ Mg)[:, :3], m['f']))
            elif g.tag == 'Symbol' and g.get('symdef') in symdefs:
                geoms(symdefs[g.get('symdef')].find('ChildList'), Mg, layer)
    def node(el, M, layer):
        Ml = matrix(el) @ M
        if el.tag == 'Fixture': fixtures.setdefault(layer, []).append(Ml[3, :3].copy()); return
        geoms(el.find('Geometries'), Ml, layer)
        for c in (el.find('ChildList') if el.find('ChildList') is not None else []): node(c, Ml, layer)
    for L in root.iter('Layer'):
        if CAT.get(L.get('name')) or L.get('name') in FIXC:
            for c in (L.find('ChildList') if L.find('ChildList') is not None else []): node(c, np.eye(4), L.get('name'))
    return meshes, fixtures

def parts(v, f, curve=False):
    """Peces soltes d'una malla (vèrtexs units a 1 mm) → segments (tubs) i caixes orientades"""
    q, inv = np.unique(np.round(v).astype(np.int64), axis=0, return_inverse=True)
    v, f = q.astype(float), inv.reshape(-1)[f]
    p = np.arange(len(v))
    def find(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for a, b, c in f:
        ra = find(a); p[find(b)] = ra; p[find(c)] = ra
    r = np.array([find(i) for i in range(len(v))])
    for k in np.unique(r[f[:, 0]]):
        P = v[r == k]
        if len(P) < 3: continue
        c = P.mean(0); X = P - c
        e = np.linalg.eigh(X.T @ X)[1][:, ::-1]; pr = X @ e; mn, mx = pr.min(0), pr.max(0); ext = mx - mn
        if ext[1] < 150 and ext[0] > 3 * ext[1]: yield 's', (c + e[:, 0] * mn[0], c + e[:, 0] * mx[0])
        elif curve and ext[2] < 150 and ext[0] > 1500 and ext[1] < .35 * ext[0]:
            # Tub corbat (els arcs de la carpa, 30-11: «falten els pals que van cap avall»): es parteix en trossos de ~0,5 m
            # i s'uneixen els centres amb l'arbre més curt → una polilínia que segueix la corba
            q = np.round(P / 500).astype(np.int64); _, ix = np.unique(q, axis=0, return_inverse=True); ix = ix.reshape(-1)
            C = np.array([P[ix == i].mean(0) for i in range(ix.max() + 1)])
            if len(C) < 2: continue
            inT = np.zeros(len(C), bool); inT[0] = True; d = np.linalg.norm(C - C[0], axis=1); par = np.zeros(len(C), int)
            for _ in range(len(C) - 1):
                j = int(np.argmin(np.where(inT, np.inf, d))); inT[j] = True
                yield 's', (C[par[j]], C[j])
                nd = np.linalg.norm(C - C[j], axis=1); upd = (~inT) & (nd < d); d[upd] = nd[upd]; par[upd] = j
        else: yield 'b', (c + e @ ((mn + mx) / 2), [e[:, i] * ext[i] / 2 for i in range(3)])

def main(src, dst):
    meshes, fixtures = load(src)
    tent = np.vstack([v for v, _ in meshes.get('Estructura', [])]) if meshes.get('Estructura') else np.vstack([v for ms in meshes.values() for v, _ in ms])
    y0 = (tent[:, 1].min() + tent[:, 1].max()) / 2
    T = lambda p: [round(-(p[1] - y0) / 10), round(p[0] / 10), round(p[2] / 10)]   # punt → cm de l'app
    R = lambda a: [round(-a[1] / 10), round(a[0] / 10), round(a[2] / 10)]           # vector → cm de l'app
    out = {'v': 1, 'src': os.path.basename(src), 'seg': {}, 'box': {}, 'fix': {}}
    for L, ms in meshes.items():
        c = CAT[L]; S = out['seg'].setdefault(c, []); B = out['box'].setdefault(c, []); seen = set()
        for v, f in ms:
            for kind, d in parts(v, f, curve=c == 'tent'):
                if kind == 's':
                    a, b = d
                    if np.linalg.norm(b - a) < MINSEG.get(c, .15) * 1000: continue
                    k = tuple(T(a) + T(b))
                    if k in seen or k[3:] + k[:3] in seen: continue
                    seen.add(k); S.extend(k)
                else:
                    ctr, ax = d
                    if 2 * max(np.linalg.norm(a) for a in ax) < MINBOX.get(c, .15) * 1000: continue
                    B.extend(T(ctr) + sum((R(a) for a in ax), []))
    for L, pts in fixtures.items():
        if L not in FIXC: continue
        out['fix'].setdefault(FIXC[L], []).extend(sum((T(p) for p in pts), []))
    for k in ('seg', 'box', 'fix'): out[k] = {c: v for c, v in out[k].items() if v}
    # Mides per a la carpa (terra) i per apuntar les càmeres soles: pantalla, FOH (la taula més lluny de l'escenari) i tanca
    tl = np.array([T(p) for p in tent]) / 100
    out['tent'] = {'len': round(float(np.ptp(tl[:, 0])), 1), 'wid': round(float(np.ptp(tl[:, 1])), 1), 'h': round(float(tl[:, 2].max()), 1)}
    scr = np.array(out['box'].get('screen', [])).reshape(-1, 12)
    if len(scr):
        big = scr[np.argsort(scr[:, 0])][: max(1, len(scr) // 3)]   # la pantalla del fons (la més a -x)
        out['screen'] = [round(float(np.median(big[:, i])) / 100, 1) for i in range(3)]
    desk = np.array(out['box'].get('desk', [])).reshape(-1, 12)
    if len(desk): d = desk[desk[:, 0].argmax()]; out['foh'] = [round(d[0] / 100, 1), round(d[1] / 100, 1)]
    st = np.array(out['seg'].get('scaf', [])).reshape(-1, 3)
    if len(st): out['front'] = round(float(st[st[:, 0] < 0][:, 0].max()) / 100, 1)  # davant de l'escenari (bastida)
    s = json.dumps(out, separators=(',', ':'))
    open(dst, 'w').write(s)
    print(dst, f'{len(s) // 1024} kB', '· carpa', out['tent'], '· pantalla', out.get('screen'), '· FOH', out.get('foh'), '· davant escenari', out.get('front'))
    for k in ('seg', 'box', 'fix'): print(' ', k, {c: len(v) // (12 if k == 'box' else 6 if k == 'seg' else 3) for c, v in out[k].items()})

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
