// Prova del servidor d'avisos (push/worker.js) en un Cloudflare simulat (18-11-2026). No toca el servidor de veritat.
// Comprova el login (passi del mòbil, límit global), els mòbils falsos i les fotos.
// Cal miniflare:  npm i --no-save miniflare@3 && node prova/servidor.mjs
import { Miniflare } from 'miniflare';
import fs from 'fs';
import { webcrypto as c } from 'crypto';
const cartel = JSON.parse(fs.readFileSync(new URL('../docs/cartel.json', import.meta.url),'utf8'));
cartel.open = ['2026-01-01','2027-12-31'];
const code = fs.readFileSync(new URL('../push/worker.js', import.meta.url),'utf8').replace('/*CARTEL*/null/*CARTEL*/', JSON.stringify(cartel));
const kp = await c.subtle.generateKey({name:'ECDSA',namedCurve:'P-256'}, true, ['sign']);
const jwk = await c.subtle.exportKey('jwk', kp.privateKey);
const mf = new Miniflare({ modules: true, script: code, compatibilityDate: '2024-09-23',
  durableObjects: { STORE: { className: 'Store', useSQLite: true } },
  bindings: { SEND_KEY: 'k'.repeat(48), ADMIN_PW: 'admin-secret-123', APP_CODE: '424242', GH_TOKEN: 'x', VAPID_JWK: JSON.stringify(jwk), VAPID_PUBLIC: 'pub' },
  outboundService: req => github(req) || new Response('', { status: req.url.includes('real') ? 201 : 400 }) });
// GitHub de mentida: docs/changes.json i docs/tasks.json (amb ETag) i un commit que sempre va bé
const GH = { 'changes.json': null, 'tasks.json': null, reads: 0, down: false, web: null, webReads: 0 };
function github(req) {
  const u = new URL(req.url);
  if (u.hostname === 'visualcrew.midnightgroup.app') { GH.webReads++; return GH.web ? new Response(GH.web, { headers: { 'content-type': 'application/json' } }) : new Response('', { status: 503 }); }
  if (u.hostname !== 'api.github.com') return null;
  if (GH.down) return new Response('', { status: 500 });
  const m = u.pathname.match(/contents\/docs\/(.+)$/);
  if (m && req.method === 'GET') {
    GH.reads++;
    const t = GH[m[1]];
    if (t == null) return new Response('{}', { status: 404 });
    const etag = '"' + t.length + '-' + t.slice(-30).replace(/\W/g, '') + '"';
    if (req.headers.get('if-none-match') === etag) return new Response(null, { status: 304 });
    return new Response(t, { headers: { etag, 'content-type': 'application/json' } });
  }
  if (req.method === 'POST' && u.pathname.endsWith('/git/trees')) return req.json().then(b => { GH.path = b.tree[0].path; try { GH.blob = JSON.parse(b.tree[0].content); } catch (e) {} return Response.json({ sha: 'b' }); });
  if (req.method === 'POST' && u.pathname.endsWith('/git/commits')) return req.json().then(b => { GH.lastCommit = { msg: b.message, byN: GH.blob && GH.blob.byN }; return Response.json({ sha: 'c', tree: { sha: 'b' } }); });
  return Response.json({ object: { sha: 'a' }, tree: { sha: 'b' }, sha: 'c' });
}
let n = 0, fail = 0;
const ok = (c, m) => { n++; if (!c) { fail++; console.log('FALLA:', m); } else console.log('ok   ', m); };
const call = (path, body, ip = '1.1.1.1', method) => mf.dispatchFetch('http://x' + path, { method: method || (body ? 'POST' : 'GET'), headers: { 'cf-connecting-ip': ip, 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
const J = async r => ({ s: r.status, ...(await r.json().catch(() => ({}))) });

// 1. Login
let r = await J(await call('/admin/login', { pw: 'admin-secret-123' }, '9.9.9.1'));
ok(r.s === 200 && r.session && /^k\.[0-9a-f]{40}$/.test(r.k), 'admin entra i rep passi'); const pass = r.k, sess = r.session;
r = await J(await call('/gate/login', { pw: '424242' }, '9.9.9.2')); ok(r.s === 200 && r.role === 'team' && r.k === pass, 'codi d\'equip entra (sessió d\'equip) i rep passi');
r = await J(await call('/admin/commit', { s: r.session, files: [] }, '9.9.9.2')); ok(r.s === 401, 'la sessió d\'equip NO serveix per editar');
for (let i = 0; i < 150; i++) { r = await J(await call('/admin/login', { pw: 'admin-secret-123' }, '8.8.' + (i >> 3) + '.' + (i & 7))); if (r.s !== 200) break; }
ok(r.s === 200, '150 entrades bones seguides no gasten el límit global');
let c401 = 0, c429 = 0;
for (let i = 0; i < 100; i++) { r = await J(await call(i % 2 ? '/admin/login' : '/gate/login', { pw: 'dolenta' + i }, '7.7.' + Math.floor(i / 9) + '.1')); r.s === 401 ? c401++ : c429++; }
ok(c401 === 100, `100 intents fallats des de 12 adreces: tots 401 (${c401}/${c429})`);
r = await J(await call('/admin/login', { pw: 'dolenta' }, '6.6.6.1')); ok(r.s === 429, 'límit global gastat: un desconegut rep 429');
r = await J(await call('/admin/login', { pw: 'admin-secret-123' }, '6.6.6.2')); ok(r.s === 429, 'un mòbil SENSE passi queda fora (com abans)');
r = await J(await call('/admin/login', { pw: 'admin-secret-123', k: pass }, '6.6.6.3')); ok(r.s === 200, 'un mòbil AMB passi entra igualment (admin)');
r = await J(await call('/gate/login', { pw: '424242', k: pass }, '6.6.6.4')); ok(r.s === 200, 'un mòbil AMB passi entra igualment (codi d\'equip)');
r = await J(await call('/admin/login', { pw: 'dolenta', k: pass }, '6.6.6.5')); ok(r.s === 401, 'amb passi i contrasenya dolenta: 401');
r = await J(await call('/admin/login', { pw: 'admin-secret-123', k: 'k.' + '0'.repeat(40) }, '6.6.6.6')); ok(r.s === 429, 'un passi inventat no serveix');
for (let i = 0; i < 10; i++) r = await J(await call('/admin/login', { pw: 'x', k: pass }, '5.5.5.5'));
r = await J(await call('/admin/login', { pw: 'admin-secret-123', k: pass }, '5.5.5.5')); ok(r.s === 429, 'amb passi, el límit per adreça (10 intents) continua');
r = await J(await call('/admin/read', { s: sess, path: 'docs/secret.txt' }, '9.9.9.1')); ok(r.s === 400, 'l\'editor només pot llegir els 2 fitxers');

// 2. Mòbils falsos
const ep = (k, i) => `https://fcm.googleapis.com/fcm/send/${k}-${i}`;
r = await J(await call('/sub', { endpoint: ep('real', 0), favs: [], before: 10 }, '4.4.4.4')); ok(r.s === 200, 'mòbil de veritat registrat');
r = await J(await call('/test', { endpoint: ep('real', 0) }, '4.4.4.4')); ok(r.ok === true, 'notificació de prova acceptada → queda verificat');
let bad = 0;
for (let i = 0; i < 700; i++) { r = await J(await call('/sub', { endpoint: ep('fals', i), favs: [], before: 10 }, '3.' + (i >> 4) + '.1.1')); if (r.s !== 200) bad++; }
ok(bad === 0, '700 mòbils falsos: el servidor no es bloqueja');
r = await J(await call('/')); ok(r.mobiles === 600, `la taula no passa de 600 (${r.mobiles})`);
r = await J(await call('/test', { endpoint: ep('real', 0) }, '4.4.4.5')); ok(r.s === 200 && r.ok, 'el mòbil verificat continua registrat');
r = await J(await call('/sub', { endpoint: ep('real', 1), favs: [], before: 10 }, '4.4.4.6')); ok(r.s === 200 && r.ok, 'amb la taula plena, un mòbil nou de veritat entra');
r = await J(await call('/sub', { endpoint: ep('real', 2), old: ep('real', 0) }, '4.4.4.7')); ok(r.s === 200, 'renovació del mòbil verificat');
for (let i = 700; i < 1400; i++) await call('/sub', { endpoint: ep('fals', i), favs: [], before: 10 }, '2.' + (i >> 4) + '.1.1');
r = await J(await call('/test', { endpoint: ep('real', 2) }, '4.4.4.8')); ok(r.s === 200 && r.ok, 'després de 700 falsos més, el renovat (verificat) segueix');

// 3. Foto
const img = 'data:image/jpeg;base64,/9j/' + 'A'.repeat(400);
r = await J(await call('/inc', { txt: 'prova', who: 'Pau', img }, '4.4.4.9')); ok(r.s === 200 && r.n === 1, 'incidència amb foto');
let f = await call('/incimg?n=1', null, '4.4.4.9'); ok(f.status === 200 && f.headers.get('x-content-type-options') === 'nosniff' && /private/.test(f.headers.get('cache-control')) && f.headers.get('content-type') === 'image/jpeg', 'foto: image/jpeg + nosniff + private');
r = await J(await call('/inc', { txt: 'x', img: 'data:text/html;base64,PHNjcmlwdD4=' }, '4.4.4.9')); f = await call('/incimg?n=2', null, '4.4.4.9'); ok(f.status === 404, 'un fitxer que no és JPEG no es guarda');
r = await J(await call('/live?p=inc,mc,done,mk', null, '4.4.4.9')); ok(r.s === 200 && r.inc.length === 2, '/live respon');

// 4. Horari i tasques servits pel servidor (GET /doc/…) i empremta a /live
const T = async r => ({ s: r.status, t: await r.text() });
const cron = async () => (await mf.dispatchFetch('http://x/cdn-cgi/mf/scheduled?time=' + Math.floor(Date.now() / 300000) * 300000)).text();   // abans del festival el cron només treballa cada 5 min
r = await J(await call('/doc/secret.json', null, '4.5.0.1')); ok(r.s === 404 && r.error === 'not found', '/doc només serveix els 2 fitxers');
r = await J(await call('/doc/changes.json', null, '4.5.0.1')); ok(r.s === 404 && r.error === 'nodoc', 'sense fitxer a GitHub: 404 nodoc');
const ch = u => JSON.stringify({ v: 1, fest: cartel.fest, updated: u, notice: 'hola ' + u, sets: null }, null, 1);
GH['changes.json'] = ch('2026-12-05T10:00:00.000Z');
r = await T(await call('/doc/changes.json', null, '4.5.0.1')); ok(r.s === 404, 'dins dels 90 s no es torna a mirar GitHub');
await cron();   // el cron de cada minut
r = await T(await call('/doc/changes.json', null, '4.5.0.1')); ok(r.s === 200 && JSON.parse(r.t).updated === '2026-12-05T10:00:00.000Z', 'després del cron, /doc torna l\'horari de GitHub');
let live = await J(await call('/live?p=inc', null, '4.5.0.2')); const h1 = live.d && live.d.c; ok(/^[0-9a-f]{12}$/.test(h1 || ''), '/live porta l\'empremta de l\'horari');
live = await J(await call('/live?p=inc&v=' + live.v, null, '4.5.0.2')); ok(live.d && live.d.c === h1 && !live.inc, '/live sense canvis: resposta mínima amb la mateixa empremta');
const reads = GH.reads;
for (let i = 0; i < 20; i++) await call('/doc/changes.json', null, '4.5.1.' + i);
ok(GH.reads === reads, '20 mòbils demanant l\'horari: cap lectura més a GitHub');
// L'organització publica: els mòbils ho veuen a l'instant, encara que GitHub torni el fitxer d'abans
const nou = ch('2026-12-05T11:00:00.000Z');
r = await J(await call('/admin/commit', { s: sess, files: [{ path: 'docs/changes.json', content: nou }], message: 'prova' }, '9.9.9.1')); ok(r.s === 200 && r.ok, 'l\'editor publica');
r = await T(await call('/doc/changes.json', null, '4.5.0.3')); ok(JSON.parse(r.t).updated === '2026-12-05T11:00:00.000Z', '/doc ja torna l\'horari nou');
live = await J(await call('/live?p=inc', null, '4.5.0.2')); ok(live.d.c && live.d.c !== h1, '/live canvia d\'empremta');
await cron();   // GitHub encara diu el d'abans
r = await T(await call('/doc/changes.json', null, '4.5.0.3')); ok(JSON.parse(r.t).updated === '2026-12-05T11:00:00.000Z', 'GitHub endarrerit no fa tornar enrere l\'horari');
GH.down = true;
await cron();
r = await T(await call('/doc/changes.json', null, '4.5.0.4')); ok(r.s === 200 && JSON.parse(r.t).updated === '2026-12-05T11:00:00.000Z', 'amb GitHub caigut, /doc torna l\'última còpia bona');
// (revisió de seguretat 18-11) GitHub caigut i la web amb una còpia MÉS VELLA: no ha de tornar enrere; amb una de més nova, sí
// (amb tasks.json: l'horari encara està dins dels 2 min de «acabat de publicar»)
const tk = u => JSON.stringify({ v: 1, fest: cartel.fest, updated: u, people: [], list: [] });
GH.down = false; GH['tasks.json'] = tk('2026-12-05T11:00:00.000Z'); await cron(); GH.down = true;
GH.web = tk('2026-12-05T10:30:00.000Z'); await cron();
r = await T(await call('/doc/tasks.json', null, '4.5.0.4')); ok(JSON.parse(r.t).updated === '2026-12-05T11:00:00.000Z', 'GitHub caigut + web més vella: no es torna enrere');
GH.web = tk('2026-12-05T11:30:00.000Z'); await cron();
r = await T(await call('/doc/tasks.json', null, '4.5.0.4')); ok(JSON.parse(r.t).updated === '2026-12-05T11:30:00.000Z', 'GitHub caigut + web més nova: s\'aplica');
GH.web = null;
GH.down = false;
r = await J(await call('/admin/commit', { s: sess, files: [{ path: 'docs/changes.json', content: JSON.stringify({ x: 'a'.repeat(450000) }) }] }, '9.9.9.1')); ok(r.s === 413, 'un horari massa gran no es publica');
// Calibració del GPS (02-12): desa els punts a calibra/<festival>.json, fora de docs/
r = await J(await call('/admin/cal', { s: sess, pts: [{ name: 'Escenario', map: 'Mapa', g: [41.5641, 2.25, 0.15, 0.58], acc: 6, n: 8, m: 0, t: 1 }] }, '9.9.9.1'));
ok(r.s === 200 && GH.path === `calibra/${cartel.fest}.json` && GH.blob.pts[0].g[0] === 41.5641 && GH.blob.fest === cartel.fest && /calibración GPS \(1 puntos\)/.test(GH.lastCommit.msg), 'calibració: es desa a calibra/<festival>.json amb el nom de qui la fa');
r = await J(await call('/admin/cal', { s: sess, pts: [{ g: [1, 2, 'x', 4] }] }, '9.9.9.1')); ok(r.s === 400, 'calibració: punts dolents no es desen');
r = await J(await call('/admin/cal', { pts: [{ g: [1, 2, 3, 4] }] }, '9.9.9.1')); ok(r.s === 401, 'calibració: sense sessió, no');
r = await call('/doc/changes.json', null, '4.5.0.4'); ok(r.headers.get('cache-control') === 'no-store' && /json/.test(r.headers.get('content-type')), '/doc: JSON i sense memòria cau');
live = await J(await call('/live?p=inc', null, '4.5.0.2')); ok(r.headers.get('x-doc') === live.d.c && live.d.t, '/doc porta la mateixa empremta que /live (x-doc)');
r = await mf.dispatchFetch('http://x/doc/tasks.json', { headers: { origin: 'https://visualcrew.midnightgroup.app', 'cf-connecting-ip': '4.5.0.5' } }); ok(r.headers.get('access-control-allow-origin') === 'https://visualcrew.midnightgroup.app', '/doc accepta la web de l\'app (CORS)'); await r.text();
let s429 = 0; for (let i = 0; i < 320; i++) { const x = await call('/doc/changes.json', null, '4.5.9.9'); if (x.status === 429) s429++; await x.text(); }
ok(s429 >= 15 && s429 <= 25, `/doc té límit per adreça (${s429} de 320 frenades)`);

// 5. Usuaris d'organització (01-12-2026): Pau (contrasenya de sempre) crea Producción i Organización amb contrasenya pròpia
const U = (path, body, ip = '9.9.8.1') => call('/admin/' + path, body, ip).then(J);
r = await U('login', { pw: 'admin-secret-123', k: pass }); ok(r.s === 200 && r.who && r.who.k === 'pau' && r.who.owner && /^a\./.test(r.session), 'la contrasenya de sempre = usuari Pau (propietari)');
const sPau = r.session;
ok(r.exp - Date.now() > 29 * 24 * 3600000, 'la sessió dura 30 dies (es queda desada a l\'aparell)');
r = await U('users', { s: sPau }); ok(r.s === 200 && r.users.map(u => u.k).join() === 'pau,produccion,organizacion', `usuaris prefets: ${r.users && r.users.map(u => u.n).join(', ')}`);
ok(r.users.find(u => u.k === 'produccion').pw === false, 'Producción encara no té contrasenya (no pot entrar)');
r = await U('user', { s: sPau, k: 'produccion', n: 'Producción', pw: 'curt' }); ok(r.s === 400 && r.error === 'short', 'contrasenya de menys de 8: no');
r = await U('user', { s: sPau, k: 'produccion', n: 'Producción', pw: 'admin-secret-123' }); ok(r.s === 400 && r.error === 'taken', 'no pot ser la mateixa que la de Pau');
r = await U('user', { s: sPau, k: 'produccion', n: 'Producción', pw: 'prod-pass-2026' }); ok(r.s === 200 && r.users.find(u => u.k === 'produccion').pw, 'Pau posa contrasenya a Producción');
r = await U('user', { s: sPau, k: 'organizacion', n: 'Organización', pw: 'prod-pass-2026' }); ok(r.s === 400 && r.error === 'taken', 'dues persones no poden tenir la mateixa contrasenya');
r = await U('user', { s: sPau, k: 'organizacion', n: 'Organización', pw: 'mkt-pass-2026' }); ok(r.s === 200, 'Pau posa contrasenya a Organización');
r = await U('login', { pw: 'prod-pass-2026', k: pass }); ok(r.s === 200 && r.who.k === 'produccion' && !r.who.owner, 'Producción entra amb la seva contrasenya');
const sProd = r.session;
r = await U('users', { s: sProd }); ok(r.s === 403, 'Producción NO pot veure ni crear usuaris');
r = await U('user', { s: sProd, n: 'Hacker', pw: 'hacker-pass-1' }); ok(r.s === 403, 'Producción NO pot crear admins');
r = await U('me', { s: sProd }); ok(r.s === 200 && r.who.n === 'Producción', '/admin/me diu qui és');
r = await U('commit', { s: sProd, files: [{ path: 'docs/changes.json', content: ch('2026-12-05T11:40:00.000Z') }], message: 'prod: Cambio' });
ok(r.s === 200 && GH.lastCommit && GH.lastCommit.msg === 'Producción: Cambio' && GH.lastCommit.byN === 'Producción', `el canvi surt signat amb el nom (${GH.lastCommit && GH.lastCommit.msg})`);
r = await J(await call('/gate/login', { pw: 'mkt-pass-2026', k: pass }, '9.9.8.2')); ok(r.s === 200 && r.role === 'admin' && r.who.k === 'organizacion', 'la pantalla tancada també accepta la contrasenya d\'un usuari');
r = await U('user', { s: sPau, k: 'produccion', n: 'Producción', pw: 'prod-pass-NOVA' }); ok(r.s === 200, 'Pau canvia la contrasenya de Producción');
r = await U('me', { s: sProd }); ok(r.s === 401, '…i la sessió vella de Producción deixa de valer');
r = await U('login', { pw: 'prod-pass-2026', k: pass }); ok(r.s === 401, '…i la contrasenya vella també');
r = await U('user', { s: sPau, n: 'Marta Stories', pw: 'marta-pass-1' }); ok(r.s === 200 && r.users.some(u => u.k === 'martastories'), 'Pau crea un usuari nou');
r = await U('user', { s: sPau, k: 'martastories', del: 1 }); ok(r.s === 200 && !r.users.some(u => u.k === 'martastories'), 'Pau el treu');
r = await U('login', { pw: 'marta-pass-1', k: pass }); ok(r.s === 401, 'un usuari tret ja no entra');
r = await U('user', { s: sPau, k: 'pau', del: 1 }); ok(r.s === 400, 'Pau no es pot treure a si mateix');
r = await U('pw', { s: sPau, pw: 'pau-nova-2026' }); ok(r.s === 200 && r.session, 'Pau es posa una contrasenya pròpia');
r = await U('login', { pw: 'admin-secret-123', k: pass }); ok(r.s === 200 && r.who.k === 'pau', 'la contrasenya de sempre continua sent la clau de Pau');

// 6. Textos dels avisos: diuen què ha canviat (01-12-2026)
const sid = async e => [...new Uint8Array(await c.subtle.digest('SHA-256', new TextEncoder().encode(e)))].slice(0, 16).map(b => b.toString(16).padStart(2, '0')).join('');
r = await J(await call('/sub', { endpoint: ep('real', 9), favs: [], before: 10, changes: true, yo: 'pau', tb: 10 }, '4.6.0.1')); ok(r.s === 200, 'mòbil d\'en Pau registrat (yo = pau)');
const myId = await sid(ep('real', 9));
const st0 = cartel.stages[0].id, base = JSON.parse(JSON.stringify(cartel.sets));
const chS = (u, sets, extra = {}) => JSON.stringify({ v: 1, fest: cartel.fest, updated: u, by: 'prod', notice: '', noticeTeam: '', sets, ...extra });
GH['changes.json'] = chS('2026-12-05T12:00:00.000Z', base); await cron();
const moved = JSON.parse(JSON.stringify(base)); const s0 = moved[st0][0], s1 = moved[st0][1];
s0.a = s0.a.replace(/:00$/, ':30'); moved[st0].splice(moved[st0].indexOf(s1), 1);
GH['changes.json'] = chS('2026-12-05T12:10:00.000Z', moved); await cron();
let now = await J(await call('/now?id=' + myId, null, '4.6.0.2'));
let it = (now.items || []).find(x => /^org-/.test(x.tag));
console.log('      →', JSON.stringify(it));
ok(it && it.title.startsWith('🕐 Cambio de horario') && it.body.includes(`${s0.n} empieza a las ${s0.a.replace(/^\d\//, '')}`) && it.body.includes(`Cancelado: ${s1.n}`), 'avís d\'horari: diu qui es mou i qui es cancel·la');
GH['changes.json'] = chS('2026-12-05T12:20:00.000Z', moved, { notice: 'Comida a las 15:00 en el backstage', byN: 'Producción' }); await cron();
now = await J(await call('/now?id=' + myId, null, '4.6.0.2'));
it = (now.items || []).find(x => x.tag === 'org-2026-12-05T12:20:00.000Z');
console.log('      →', JSON.stringify(it));
ok(it && it.title === '📢 Aviso importante' && it.body === 'Producción: Comida a las 15:00 en el backstage', 'avís de l\'organització: títol clar i qui l\'envia');
const tkL = (u, list) => JSON.stringify({ v: 1, fest: cartel.fest, updated: u, people: [{ k: 'pau', n: 'Pau', r: [] }], list });
const T0 = Date.UTC(cartel.date[0], cartel.date[1] - 1, cartel.date[2], 17, 30);
GH['tasks.json'] = tkL('2026-12-05T12:30:00.000Z', [{ id: 't1', a: T0, b: 0, t: 'Grabar la entrada', p: ['pau'] }]); await cron();
GH['tasks.json'] = tkL('2026-12-05T12:40:00.000Z', [{ id: 't1', a: T0 + 30 * 60000, b: 0, t: 'Grabar la entrada', p: ['pau'] }, { id: 't2', a: T0 + 60 * 60000, b: 0, t: 'Cambiar baterías', p: ['pau'] }, { id: 't3', a: T0, b: 0, t: 'Foto de grupo', p: ['wari'] }]); await cron();
now = await J(await call('/now?id=' + myId, null, '4.6.0.2'));
it = (now.items || []).find(x => /^tkc-/.test(x.tag));
console.log('      →', JSON.stringify(it));
ok(it && it.title === '✅ Cambios en tus tareas' && /Cambiar baterías/.test(it.body) && /Grabar la entrada: ahora .*19:00 \(antes 18:30\)/.test(it.body) && !/Foto de grupo/.test(it.body), 'avís de tasques: només les meves, la nova i la que s\'ha mogut');
console.log(`\n${n - fail}/${n} proves bé`);
await mf.dispose(); process.exit(fail ? 1 : 0);
