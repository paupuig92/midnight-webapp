// Foto fixa del 3D de Multicams (02-12-2026): per a cada dia, una imatge del disseny definitiu amb la vista inicial
// i sense càmeres. L'app la mostra mentre el 3D carrega (three.js pesa ~700 KB), sense WebGL o si l'iPhone treu la
// targeta gràfica. Així mai surt una imatge d'un disseny vell.
//   python3 -I build_web.py && node prova/foto3d.js   → escriu festivals/<id>/<FEST.multicam[].plan[dia]> (.webp)
//   després, torna a fer build_web.py perquè les fotos entrin a docs/
// Cal fer-ho de nou si canvia el .mvr (mvr3d.py) o l'aspecte del 3D.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium, devices } = require('playwright');
const ROOT = path.resolve(__dirname, '..', 'docs'), REPO = path.resolve(__dirname, '..');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => {
  let f = decodeURIComponent(q.url.split('?')[0]); if (f.endsWith('/')) f += 'index.html';
  const p = path.join(ROOT, f);
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r);
});
(async () => {
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  // Amplada de 600 px a 2× → foto d'uns 1140 px d'ample (aspecte 1.35, com el llenç)
  const c = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 600, height: 900 }, deviceScaleFactor: 2, serviceWorkers: 'block', locale: 'es-ES', timezoneId: 'Europe/Madrid' });
  await c.route('**/*', r => r.request().url().startsWith(base) ? r.continue() : r.abort());
  const cart = JSON.parse(fs.readFileSync(path.join(ROOT, 'cartel.json'), 'utf8')), [Y, M, D] = cart.date;
  await c.clock.install({ time: new Date(Date.UTC(Y, M - 1, D, 11, 0)) });
  const p = await c.newPage();
  await p.goto(base, { waitUntil: 'load' }); await p.waitForTimeout(1500);
  const info = await p.evaluate(() => ({ id: FEST.id, ndays: NDAYS, stages: MC.filter(s => s.scene3d && s.plan && typeof s.plan === 'object').map(s => ({ stage: s.stage, plan: s.plan })) }));
  if (!info.stages.length) { console.log('Cap escenari amb scene3d i plan per dia: res a fer'); await b.close(); srv.close(); return; }
  await p.evaluate(() => showTab('multi'));
  let n = 0;
  for (const st of info.stages) for (const [dia, rel] of Object.entries(st.plan)) {
    if (!/\.webp$/.test(rel)) { console.log('Salto ' + rel + ' (ha de ser .webp)'); continue; }
    await p.evaluate(([stage, d]) => { mcFilter = MC.length > 1 ? stage : ''; mcDay = d; mcDayPicked = true; mcRender(); }, [st.stage, +dia - 1]);
    await p.waitForFunction(() => document.querySelector('#multi .mcplan.on3d canvas'), null, { timeout: 30000 });
    await p.waitForTimeout(2500);  // l'animació d'entrada
    const data = await p.evaluate(() => {
      const m = mc3d; Object.assign(m, mc3dHome()); m.ren.clippingPlanes = [];
      m.camsG.visible = false; mc3dPose(m);
      if (m.scene.fog) { m.scene.fog.near = m.rad * .9; m.scene.fog.far = m.rad * 2.6 + 40; }  // com mc3dDraw
      m.ren.render(m.scene, m.cam);
      const u = m.ren.domElement.toDataURL('image/webp', .86);
      m.camsG.visible = true; mc3dDraw(); return u;
    });
    if (!data.startsWith('data:image/webp')) throw new Error('el navegador no ha fet webp');
    const out = path.join(REPO, 'festivals', info.id, rel.replace('img/' + info.id + '/', 'img/'));  // a docs/ les imatges són a img/<id>/
    fs.writeFileSync(out, Buffer.from(data.split(',')[1], 'base64'));
    console.log('Fet: ' + path.relative(REPO, out) + ' (' + Math.round(fs.statSync(out).size / 1024) + ' KB)'); n++;
  }
  await b.close(); srv.close();
  if (!n) process.exit(1);
})().catch(e => { console.log('FALLA: ' + e.message); process.exit(1); });
