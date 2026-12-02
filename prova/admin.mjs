// Prova de punta a punta dels usuaris d'organització (01-12-2026): l'app (docs/, a Chromium) parlant amb el servidor
// d'avisos simulat (push/worker.js a miniflare, amb un GitHub de mentida). No toca res de veritat.
// Pau entra amb la contrasenya de sempre, posa contrasenya a Producción, la sessió es queda desada, Producción canvia
// l'horari (surt signat i els altres veuen QUÈ ha canviat) i dues persones publiquen tasques alhora sense esborrar-se.
//   python3 -I build_web.py && npm i --no-save miniflare@3 playwright && node prova/admin.mjs [--captures=dir]
import { Miniflare } from 'miniflare';
import { chromium, devices } from 'playwright';
import http from 'http';
import fs from 'fs';
import path from 'path';
import { webcrypto as wc } from 'crypto';
import { fileURLToPath } from 'url';

const DIR = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(DIR, '..', 'docs');
const CAPS = (process.argv.find(a => a.startsWith('--captures=')) || '').split('=')[1];
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.webmanifest': 'application/manifest+json' };
const srv = http.createServer((q, r) => {
  let f = decodeURIComponent(q.url.split('?')[0]); if (f.endsWith('/')) f += 'index.html';
  const p = path.join(ROOT, f);
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
});
await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${srv.address().port}`, PUSH = 'http://push.test';

const cartel = JSON.parse(fs.readFileSync(path.join(ROOT, 'cartel.json'), 'utf8'));
cartel.open = ['2026-01-01', '2027-12-31'];
const code = fs.readFileSync(path.resolve(DIR, '..', 'push', 'worker.js'), 'utf8')
  .replace('/*CARTEL*/null/*CARTEL*/', JSON.stringify(cartel))
  .replace("const ORIGINS = [", `const ORIGINS = ['${base}', `);
const GH = {
  'changes.json': JSON.stringify({ v: 1, fest: cartel.fest, updated: '2026-12-05T09:00:00.000Z', by: 'prod', notice: '', sets: null }),
  'tasks.json': JSON.stringify({ v: 1, fest: cartel.fest, updated: '2026-12-05T09:00:00.000Z', by: 'prod', team: 'Pau: vídeo\nWari: vídeo', tasks: '10:00 Montar cámaras @Pau', people: [{ k: 'pau', n: 'Pau', r: ['vídeo'], e: 'video' }, { k: 'wari', n: 'Wari', r: ['vídeo'], e: 'video' }], list: [] }),
  commits: [],
};
const kp = await wc.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign']);
const mf = new Miniflare({ modules: true, script: code, compatibilityDate: '2024-09-23',
  durableObjects: { STORE: { className: 'Store', useSQLite: true } },
  bindings: { SEND_KEY: 'k'.repeat(48), ADMIN_PW: 'admin-secret-123', GH_TOKEN: 'x', VAPID_JWK: JSON.stringify(await wc.subtle.exportKey('jwk', kp.privateKey)), VAPID_PUBLIC: 'pub' },
  outboundService: async req => {
    const u = new URL(req.url), m = u.pathname.match(/contents\/docs\/(.+)$/);
    if (u.hostname !== 'api.github.com') return new Response('', { status: 503 });
    if (m && req.method === 'GET') return GH[m[1]] ? Response.json({ content: Buffer.from(GH[m[1]]).toString('base64') }) : new Response('{}', { status: 404 });
    if (req.method === 'POST' && u.pathname.endsWith('/git/trees')) { const b = await req.json(); for (const f of b.tree) GH[f.path.slice(5)] = f.content; GH.pending = b.tree.map(f => f.path); return Response.json({ sha: 'b' }); }
    if (req.method === 'POST' && u.pathname.endsWith('/git/commits')) { const b = await req.json(); GH.commits.push({ msg: b.message, files: GH.pending }); return Response.json({ sha: 'c', tree: { sha: 'b' } }); }
    return Response.json({ object: { sha: 'a' }, tree: { sha: 'b' }, sha: 'c' });
  } });

let n = 0, fail = 0;
const ok = (c, m) => { n++; if (!c) { fail++; console.log('FALLA:', m); } else console.log('ok   ', m); };
const b = await chromium.launch();
const [Y, M, D] = cartel.date;
const errs = [];
async function device(name, dev) {
  const c = await b.newContext({ ...devices[dev], serviceWorkers: 'block', locale: 'es-ES', timezoneId: 'Europe/Madrid' });
  await c.clock.install({ time: new Date(Date.UTC(Y, M - 1, D, 10, 0)) });
  await c.route('**/*', async r => {
    const q = r.request(), u = new URL(q.url());
    if (q.url().startsWith(PUSH)) {
      const res = await mf.dispatchFetch('http://x' + u.pathname + u.search, { method: q.method(), headers: { ...q.headers(), origin: base, 'cf-connecting-ip': name === 'pau' ? '1.2.3.4' : '1.2.3.5' }, body: q.postData() || undefined });
      return r.fulfill({ status: res.status, headers: Object.fromEntries(res.headers), body: Buffer.from(await res.arrayBuffer()) });
    }
    if (!q.url().startsWith(base)) return r.abort();
    if (u.pathname === '/') {
      const res = await r.fetch(); let t = await res.text();
      t = t.replace('const PUSH = null;', `const PUSH = ${JSON.stringify({ url: PUSH, public: 'x' })};`).replace('const ADMIN = null;', 'const ADMIN = true;').replace(/<meta http-equiv="Content-Security-Policy"[^>]*>/, '');
      return r.fulfill({ response: res, body: t });
    }
    r.continue();
  });
  const p = await c.newPage();
  p.on('pageerror', e => errs.push(name + ': ' + e.message));
  p.on('dialog', d => d.accept());
  await p.goto(base + '/', { waitUntil: 'load' });
  await p.waitForTimeout(2000);
  return p;
}
const shot = async (p, f) => { if (CAPS) { fs.mkdirSync(CAPS, { recursive: true }); await p.screenshot({ path: path.join(CAPS, f) }); } };
const text = async (p, sel) => (await p.locator(sel).innerText().catch(() => '')).trim();
const login = async (p, pw) => { await p.evaluate(() => showTab('org')); await p.fill('#pw', pw); await p.click('#pwForm button[type=submit]'); await p.waitForSelector('#editor:not([hidden])', { timeout: 8000 }).catch(() => {}); };

// 1. Pau entra amb la contrasenya de sempre
const pau = await device('pau', 'iPhone 13');
await login(pau, 'admin-secret-123');
ok(/Has entrado como Pau · acceso total/.test(await text(pau, '#admWho')), 'Pau entra amb la contrasenya de sempre (accés total)');
ok(await pau.locator('#usBtn').isVisible(), 'Pau veu «Usuarios»');
await shot(pau, '1-pau-entra.png');

// 2. Usuaris: posa contrasenya a Producción
await pau.click('#usBtn'); await pau.waitForSelector('.usrow');
ok((await pau.locator('.usrow').count()) === 3, 'usuaris prefets: Pau, Producción i Organización');
await shot(pau, '2-usuaris.png');
const prodRow = pau.locator('.usrow[data-k="produccion"]');
await prodRow.locator('.usp').click(); await prodRow.locator('.usnp').fill('prod-pass-2026'); await prodRow.locator('.usok').click();
await pau.waitForTimeout(800);
ok(/Contraseña de Producción guardada/.test(await text(pau, '#edMsg')) && /con contraseña/.test(await text(pau, '.usrow[data-k="produccion"]')), 'Pau posa la contrasenya de Producción des de l\'app');
await pau.locator('#usN').fill('Marta'); await pau.locator('#usP').fill('curta'); await pau.click('#usAdd');
ok(/8 letras/.test(await text(pau, '#edMsg')), 'una contrasenya curta no es deixa posar');
await pau.evaluate(() => document.querySelector('.usrow[data-k="produccion"]').scrollIntoView({ block: 'center' }));
await shot(pau, '3-usuaris-produccion-amb-contrasenya.png');

// 3. La sessió es queda desada en aquest aparell
await pau.reload({ waitUntil: 'load' }); await pau.waitForTimeout(1500);
await pau.evaluate(() => showTab('org'));
await pau.waitForSelector('#editor:not([hidden])', { timeout: 8000 }).catch(() => {});
ok(await pau.locator('#editor').isVisible() && /Pau/.test(await text(pau, '#admWho')), 'tornant a obrir l\'app, Pau ja és dins (sense contrasenya)');
await shot(pau, '4-sessio-desada.png');
await pau.evaluate(() => showTab('ahora'));

// 4. Producción (un altre mòbil) canvia l'horari
const prod = await device('prod', 'iPhone 13');
await login(prod, 'prod-pass-2026');
ok(/Has entrado como Producción\./.test(await text(prod, '#admWho')) && !(await prod.locator('#usBtn').isVisible()), 'Producción entra amb la seva contrasenya (sense «Usuarios»)');
await prod.click('[data-panel="pHorario"]');
await prod.locator('#edRows .edhead').first().click();
const sel = prod.locator('#edRows .edrow.open select.a');
const opts = await sel.locator('option').evaluateAll(o => o.map(x => x.value));
const cur = await sel.inputValue();
await sel.selectOption(opts[opts.indexOf(cur) + 6]);
await prod.evaluate(() => document.getElementById('edSave').click());
await prod.waitForTimeout(1500);
ok(/Publicado/.test(await text(prod, '#edMsg')), 'Producción publica el canvi');
const last = GH.commits[GH.commits.length - 1];
ok(last && last.msg === 'Producción: Cambio de última hora en el horario' && JSON.parse(GH['changes.json']).byN === 'Producción', `el canvi queda signat: «${last && last.msg}»`);

// 5. El mòbil d'en Pau veu QUÈ ha canviat i qui ho ha fet
await pau.clock.runFor(70000); await pau.waitForTimeout(1200);
const feedTxt = await text(pau, '#feed');
console.log('      →', feedTxt.replace(/\n/g, ' | '));
ok(/Producción ha cambiado el horario/.test(feedTxt) && /empieza a las/.test(feedTxt) && /\(antes/.test(feedTxt), 'Pau veu a «Últimos avisos» qui ha canviat què');
ok(/actualizado por Producción/i.test(await text(pau, '#updated')), 'l\'horari diu «actualizado por Producción»');
await shot(pau, '5-avis-que-ha-canviat.png');

// 6. Dues persones publiquen tasques alhora: no s'esborra res de ningú
await pau.evaluate(() => showTab('org'));
await pau.click('[data-panel="pTareas"]'); await pau.waitForTimeout(800);
await prod.click('[data-panel="pTareas"]'); await prod.waitForTimeout(800);
const add = async (p, line) => p.evaluate(l => { const t = document.getElementById('tkList'); t.value += '\n' + l; t.dispatchEvent(new Event('input')); }, line);
await add(pau, '18:30 Grabar la entrada @Pau');
await add(prod, '19:00 Cambiar baterías @Wari');
await prod.evaluate(() => document.getElementById('tkSave').click()); await prod.waitForTimeout(1500);
ok(/Tareas publicadas/.test(await text(prod, '#edMsg')), 'Producción publica una tasca');
await pau.evaluate(() => document.getElementById('tkSave').click()); await pau.waitForTimeout(1500);
ok(/Las hemos juntado/.test(await text(pau, '#edMsg')), 'Pau publica després: l\'avisa i les ajunta (abans s\'esborraven)');
await pau.evaluate(() => document.getElementById('edMsg').scrollIntoView({ block: 'center' }));
await shot(pau, '6-tasques-juntades.png');
await pau.evaluate(() => document.getElementById('tkSave').click()); await pau.waitForTimeout(1500);
const tk = JSON.parse(GH['tasks.json']);
ok(/Tareas publicadas/.test(await text(pau, '#edMsg')) && /Grabar la entrada/.test(tk.tasks) && /Cambiar baterías/.test(tk.tasks) && /Montar cámaras/.test(tk.tasks), 'al final hi són les tres tasques (la d\'abans, la de Producción i la de Pau)');
ok(GH.commits[GH.commits.length - 1].msg === 'Pau: Tareas del equipo' && tk.byN === 'Pau', 'les tasques també queden signades');

// 7. Pau tanca la sessió en aquest aparell
await pau.click('#edClose'); await pau.waitForTimeout(500);
ok(await pau.locator('#pwForm').isVisible() && !(await pau.evaluate(() => localStorage.getItem('midnight-adm-v1'))), 'en tancar la sessió, cal tornar a posar la contrasenya');

// 8. (01-12) Un sol pas: «¿Quién eres?» → si el nom és d'un admin, la contrasenya allà mateix; sense contrasenya, lector
const nou = await device('nou', 'iPhone 13');
await nou.evaluate(() => showTab('ajustes')); await nou.waitForTimeout(300);
ok(!(await nou.locator('#orgGrp').isVisible()), 'a Ajustes ja no hi ha la targeta «Admin» genèrica');
await nou.click('#cwho'); await nou.waitForTimeout(1200);
const holaTxt = await text(nou, '#holaBody');
ok(/¿Eres de la organización\?/.test(holaTxt) && /Producción/.test(holaTxt) && /Organización/.test(holaTxt), 'a «¿Quién eres?» surten Producción i Organización (amb cadenat)');
await nou.click('[data-hola="d:video"]').catch(() => {});
ok((await nou.locator('[data-hola="p:pau"] .hlock').count()) === 1 && (await nou.locator('[data-hola="p:wari"] .hlock').count()) === 0, 'Pau (admin) té cadenat a la seva cara; Wari (lector) no');
await shot(nou, '7-qui-ets-amb-admins.png');
await nou.click('[data-hola="p:pau"]'); await nou.waitForSelector('#holaPwIn');
ok(/Hola, Pau/i.test(await text(nou, '#holaT')), 'tocant Pau demana la contrasenya allà mateix');
await nou.fill('#holaPwIn', 'prod-pass-2026'); await nou.click('#holaPw button[type=submit]'); await nou.waitForTimeout(800);
ok(/no es la contraseña de Pau/.test(await text(nou, '#holaPwMsg')), 'la contrasenya de Producción no serveix per entrar com a Pau');
await shot(nou, '8-contrasenya-allà-mateix.png');
await nou.click('[data-hola="v"]'); await nou.waitForTimeout(500);
await nou.evaluate(() => showTab('ajustes')); await nou.waitForTimeout(300);
ok(await nou.evaluate(() => YO === 'pau' && !admOk()) && !/Admin/i.test(await text(nou, '#cwho')), '«Entrar sin contraseña»: és Pau però només lector');
await nou.click('#cwho'); await nou.waitForTimeout(800);
await nou.click('[data-hola="a:produccion"]'); await nou.waitForSelector('#holaPwIn');
await nou.fill('#holaPwIn', 'prod-pass-2026'); await nou.click('#holaPw button[type=submit]'); await nou.waitForTimeout(1200);
ok(await nou.evaluate(() => admOk() && ADM_WHO.k === 'produccion'), 'Producción tria el seu nom, posa la contrasenya i entra');
await nou.evaluate(() => showTab('ajustes')); await nou.waitForTimeout(400);
ok(/Producción/.test(await text(nou, '#cwho')) && /Admin/i.test(await text(nou, '#cwho')) && await nou.locator('#orgGrp').isVisible() && /Has entrado como Producción/.test(await text(nou, '#orgGrp')), 'el perfil diu «Producción · Admin» i Ajustes porta a Organización');
await shot(nou, '9-perfil-produccion-admin.png');
await nou.evaluate(() => document.querySelectorAll('#toasts .toast button').forEach(b => b.click())); await nou.click('#orgGo'); await nou.waitForSelector('#editor:not([hidden])', { timeout: 8000 }).catch(() => {});
ok(await nou.locator('#editor').isVisible() && /Producción/.test(await text(nou, '#admWho')), 'des d\'Ajustes entra directe a l\'editor, sense tornar a posar la contrasenya');
await nou.evaluate(() => showTab('ajustes')); await nou.waitForTimeout(300);
await nou.click('#cwho'); await nou.waitForTimeout(800);
await nou.click('[data-hola="d:video"]').catch(() => {});
await nou.click('[data-hola="p:wari"]'); await nou.waitForTimeout(800);
ok(await nou.evaluate(() => YO === 'wari' && !admOk() && !localStorage.getItem('midnight-adm-v1')), 'triar un altre perfil (lector) tanca la sessió d\'admin d\'aquest aparell');

ok(!errs.length, 'cap error de JavaScript' + (errs.length ? ': ' + errs.join(' | ') : ''));
console.log(`\n${n - fail}/${n} proves bé`);
await b.close(); await mf.dispose(); srv.close(); process.exit(fail ? 1 : 0);
