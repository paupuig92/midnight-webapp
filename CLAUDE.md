# Midnight App (web app interna de l'equip als festivals de Midnight Group)

Parla en català amb en Pau, curt i clar. **La UI de l'app és en castellà.**

**On es treballa:** ☁️+💻 repo GitHub `paupuig92/midnight-webapp`. Es pot preparar al núvol (i publicar després des del Mac amb `publica-commit.sh`), però `publica-web.sh` i `push/instala.sh` només funcionen al Mac (secrets a `~/.config/midnight-webapp/`).

Web app per a iPhone (s'afegeix a la pantalla d'inici) que mostra qui punxa ara a cada escenari, l'hora en gran i una línia d'«ara» a la graella.
Midnight Group fa uns 12 festivals l'any: l'app és genèrica i cada festival viu a `festivals/<id>/` (colors, escenaris i horari a l'objecte `FEST`).
Festival actual a l'app: **Duro / Black Hangar**, 5–6 des. 2026, Espai Can Guitet (Montmeló), 11:00–23:00, oberta a l'equip del 30-11 al 8-12. Anteriors: Bass in the Park (24-10), La Castanyada (31-10). `python3 festival.py` diu quin hi ha.

## On és
- Web: https://visualcrew.midnightgroup.app (Cloudflare Pages, repo `paupuig92/midnight-webapp`, públic, `main` /docs). L'adreça github.io vella serveix la mateixa app, que hi porta (01-12)
- Artifact de Claude: https://claude.ai/artifact/Pkv7ffjrYcHsyXCdvwwvdd (republicar amb l'Artifact tool sobre `index.html`)
- Servidor d'avisos: https://midnight-push.midnightgroup.workers.dev (Cloudflare Workers, pla GRATUÏT; en Pau no vol pagar)

## Fitxers
| Fitxer | Què és |
|---|---|
| `index.html` | Tota l'app (HTML+CSS+JS, format artifact sense `<html>/<head>`). Font única. |
| `build_web.py` | Genera `docs/`: HTML complet, manifest, `sw.js` (offline + push), `cartel.json` (dades del festival per al servidor), CSP i config de push. Talla l'app en compartiments (vegeu Robustesa). |
| `publica-web.sh` | Build + **prova** (`prova/sintaxi.py`; i `prova/prova.js` si el Mac té node+Playwright) + commit + `pull --rebase` + push amb el token. **Així es publica.** Si la prova falla, no publica. |
| `publica-commit.sh` | Publica des del Mac una versió preparada al núvol: baixa `index.html`, `i18n_ca.py` i el `festival.js` d'un commit i fa `publica-web.sh`. Només per a canvis que no toquen build_web/worker/vendor. |
| `festival.py` | Llista els festivals, posa un festival a l'app (`festival.py <id>`) o desa l'actual (`--desa`). |
| `i18n_ca.py` | Textos en català → `docs/ca.html`. |
| `prova/sintaxi.py` | Comprova que tot el JavaScript es pot llegir (al Mac, amb el motor de Safari). |
| `prova/servidor.mjs` | Prova del servidor d'avisos en un Cloudflare simulat (miniflare): login, passi del mòbil, mòbils falsos, fotos. |
| `prova/admin.mjs` | (01-12) Usuaris d'organització de punta a punta (Chromium + servidor simulat). Mateixa preparació que `horari.mjs`. |
| `prova/horari.mjs` | Prova de punta a punta: l'app a Chromium parlant amb el servidor simulat (horari i tasques pel servidor, canvi en 1 min, servidor caigut). `npm i --no-save miniflare@3 playwright` + `python3 -I build_web.py` abans. |
| `prova/prova.js` | Prova a Chromium (iPhone, sense xarxa externa): arrencada, rellotge, graella i totes les pestanyes sense errors. `--trenca=<part>` (`--sintaxi`) trenca una app a propòsit i comprova que el nucli continua; `--trenca=nucli` comprova la pantalla «Reparar»; `--pagina=ca`; `--captures=dir`. **Passar-la (i les `--trenca`) abans de demanar publicar.** |
| `.github/workflows/prova-app.yml` | GitHub torna a fer la prova cada cop que canvia la web publicada; si falla, correu a en Pau. |
| `docs/changes.json` / `docs/tasks.json` | Canvis de l'organització (horari complet + «Aviso para todos»). L'escriu l'editor de l'app via API de GitHub. |
| `push/worker.js` | Servidor: Durable Object SQLite (`Store`) amb els mòbils; cron cada minut; enviament en lots de 40 (`SELF` + `SEND_KEY`). S'atura sol una hora després del final de l'últim dia (`END`, calculat de `cartel.json`). |
| `push/instala.sh` | Instal·la/actualitza el servidor via API de Cloudflare (sense wrangler). |
| `push/claus.sh` | Claus VAPID (ja fetes). |
| `push/retira-web-vella.sh` | (06-11) Retira el worker vell `midnight-app` (còpia del Bass): redirigeix a visualcrew i esborra el service worker dels mòbils que el tenien. Un sol cop, amb l'OK d'en Pau. |
| `mood.py` | (01-12) Prepara les imatges del Moodboard: `python3 mood.py <id> <fitxers o carpeta>` → `festivals/<id>/img/mood/<nom>.webp` (1600 px) + `<nom>.t.webp` (miniatura 480 px) i escriu les línies per a `FEST.mood`. Els originals no entren al repo. |
| `mvr3d.py` | (30-11) Converteix el .mvr del dissenyador d'escenari en el 3D lleuger de «Cámaras» (`festivals/<id>/img/3d-*.json`, un per dia a `scene3d.model`). |
| `icons/make_icon.swift` | Icona vermella «MIDNIGHT APP» (com la de Midnight Suite). |
| `festivals/<id>/` | Un festival per carpeta: `festival.js` (bloc FEST) + `img/` (banner, logos, fonts, il·lustracions, plànols de `maps`). Ja no hi ha `img/` general. |

## Com funciona
- L'app llegeix `changes.json` cada 3 min (cada minut en mode pantalla/TV, i en tornar a primer pla o estirar avall) i `tasks.json` cada 2 min → tothom veu els canvis en pocs minuts. Si falla la connexió es queda l'últim horari bo i diu «sin conexión».
- Editor «Organización» (des del 03-11-2026): la contrasenya s'envia al servidor d'avisos (`POST /admin/login`, 10 intents/15 min per IP) → sessió (12 h; des del 01-12 usuaris amb sessió de 30 dies, vegeu «Usuaris d'organització») → el servidor publica `changes.json`/`tasks.json` amb el seu token (secret `GH_TOKEN`, de `editor-token` o `github-token`). El token ja NO va dins la web. Contrasenya mínim 8 caràcters (`instala.sh` s'atura si no).
- Seguretat: límits per IP a totes les rutes del servidor; CSP amb `<meta>` (build_web.py; si s'afegeix un domini extern cal afegir-lo a `CSP`); la llibreria d'Excel (SheetJS 0.20.3) és a `vendor/` (des del 04-11; abans jsDelivr 0.18.5, amb CVE). Informe: https://claude.ai/artifact/XNtkYypUoSF1ucYDHBYUhh
- Notificacions amb el mòbil bloquejat (iOS 16.4+, app a la pantalla d'inici): push sense contingut; el SW demana `/now`. Textos dels avisos (worker i sw.js) en castellà, com la UI (05-11). Avisos dels meus artistes (X min abans) i dels canvis/avisos de l'organització. Provat i funcionant el 22-10.
- On viu (revisat 06-11): GitHub = codi + web (Pages, `main` /docs). Cloudflare = només el domini (CNAME visualcrew → paupuig92.github.io, núvol gris) i el servidor d'avisos. El pla B del servidor si l'API de GitHub falla és la mateixa web (`PAGES` = visualcrew), ja no el worker `midnight-app`. Ja no hi ha `docs/_headers` (GitHub Pages l'ignora). Orígens acceptats pel servidor (11-11): només visualcrew i github.io (fora midnight-app i localhost). La prova de GitHub va amb Node 22.
- Estat del servidor: `curl https://midnight-push.midnightgroup.workers.dev/` (nombre de mòbils). Detall: `/debug` amb capçalera `x-send-key` (llegir la clau des del fitxer amb un script, mai mostrar-la).

## Robustesa (06-11-2026, fil «Valorar estructura de l'app i fer-la robusta»)
- **Compartiments**: `build_web.py` talla el `<script>` gran per les marques `// ==== NOM ====` … `// ==== /NOM ====` i posa cada app en un `<script data-part>` propi (sol, multi, momentos, tiempo, timecode, incidencias). Si una peta en arrencar, només s'atura aquella. Les marques no es poden treure ni duplicar (el build s'atura). `index.html` continua sent la font única (l'artifact el fa servir tal qual).
- Cada part acaba amb `PART_OK.add('<nom>')`. **El nucli mai crida una app directament**: `safe('<nom>', () => …)` o `part('<nom>') && …` (showTab, appsPaint, apTick, livePull). Codi que necessiten dues apps va al nucli (p. ex. `mkHMS`). Una app nova = marques noves a `PARTS` de build_web.py + `PART_OK.add` + crides amb `safe`.
- **Xarxa de seguretat** (`<script>` propi abans del principal): `appErr()` desa els errors al mòbil (`midnight-err-v1`, 30 últims, res al servidor) → Ajustes «Errores de la app» (captura + «Reparar la app»). Vigilant: si el rellotge (`APP_BEAT` a `tick()`) no batega en 10 s → pantalla «La app no ha arrancado bien · Reparar la app» (`appFix`: desregistra el SW, esborra les caches menys `midnight-meta` i recarrega; localStorage es manté) i «Seguir igualmente».
- `livePull` amb `finally` (abans, un error deixava `liveBusy` encallat i /live parava per a tothom).

## App tancada fora del festival (09-11-2026, en Pau)
- `FEST.open = ['AAAA-MM-DD', 'AAAA-MM-DD']` (primer i últim dia inclosos, hora de Madrid; Duro: 30-11 → 8-12). Sense `open`: 7 dies abans → l'endemà de l'últim dia. Va també a `cartel.json` (`open`) per al servidor.
- Fora de dates l'app mostra «La app se abre el…» (`gatePaint`, `#gate`) amb la contrasenya d'organització; amb sessió d'admin (`ADM_S`, 12 h, només a la memòria) s'obre. És la cortina: el pany és al servidor (`GATED` a worker.js: /sub, /test, /done, /mc, /mk, /inc, /incst, /live, /mclog, /incimg tornen 403 `closed` sense capçalera `x-s` amb sessió vàlida). L'horari (changes.json a Pages) continua sent públic.
- `fetchT` afegeix `x-s` a les crides al servidor si hi ha sessió. Les fotos d'incidència (`<img>`) no poden portar capçalera: fora de dates hi va `?s=` (només /incimg). Desar al Llavero: usuari invisible fix «Midnight · Organización» (`.kc-user`) als dos formularis de contrasenya.
- `prova/prova.js` posa el rellotge al 1r dia del festival; `--tancat` comprova la cortina.
- **Codi d'equip** (09-11, en Pau): codi a part de la contrasenya d'admin que NOMÉS obre l'app fora de dates (no edita res). Secret `APP_CODE` del fitxer `~/.config/midnight-webapp/app-code` (opcional, ≥ 6 caràcters, diferent de l'admin; `instala.sh` s'atura si no). La pantalla fa `POST /gate/login` (mateixos límits que el login d'admin): codi d'equip → sessió `c.<exp>.<sig>` de 14 dies, desada al mòbil (`<key>-gate-v1`); contrasenya d'admin → sessió d'admin de 12 h (només a la memòria). Canviar el codi invalida totes les sessions d'equip. Una sessió d'equip mai serveix per a `/admin/*`.
- Separació entre festivals (09-11): build_web s'atura si el `key` ja és d'un altre festival de `festivals/`; `/live` porta `fest` i l'app ignora un servidor d'un altre festival (web publicada sense `instala.sh`); la ubicació del Sol/Tiempo (`midnight-sol-v1`) es desa amb `fest` i no passa d'un festival a un altre; `FEST.geo = [lat, lon]` opcional = recinte si no hi ha mapa (abans de Montmeló).
- Auditoria de seguretat 06-11: https://claude.ai/artifact/LsT9yW1puobBf8VnMS8W1a (color de càmera sense injecció, clau secreta de Momentos `mkUid` + prefix públic `mkPub`, límits per IP més baixos i IPv6 per /64, límit global de login).

## Auditoria de ciberseguretat (18-11-2026, fil «Auditar ciberseguretat de l'app»)
- Informe: https://claude.ai/artifact/PsnW6XTqyviXzyRnHw9fYr
- **Passi del mòbil**: en entrar bé un cop (`/admin/login` o `/gate/login`) el servidor torna `k` i l'app el desa (`midnight-dev-v1`) i l'envia als logins següents. Amb passi, el mòbil no depèn del límit global (100 intents FALLATS/hora, `login:all`); el límit per adreça (10/15 min) continua. El passi no obre res. Canviar la contrasenya o el codi l'invalida.
- **Mòbils falsos**: `subs.ok = 1` quan el servei de push ha acceptat algun avís (cron o `/test`). Amb la taula plena (600), un mòbil nou fa fora el més vell sense verificar; els verificats no es toquen.
- `/incimg` torna `nosniff` i memòria cau privada. `instala.sh` ja no enllaça el KV vell `midnight-push-subs` (es pot esborrar).
- `publica-web.sh` s'atura si a la carpeta hi ha fitxers nous que no són de l'app o documents/arxius/claus (el repositori és públic); `.gitignore` els exclou. `publica-commit.sh` comprova que el commit és d'una branca del repositori (GitHub també serveix commits de forks).
- `prova/servidor.mjs`: prova del servidor en un Cloudflare simulat (`npm i --no-save miniflare@3 && node prova/servidor.mjs`). **Passar-la si es toca `push/worker.js`.**
- Riscos acceptats per en Pau (no reobrir sense motiu nou): amb l'app oberta el servidor accepta qualsevol que en sàpiga l'adreça (fotos d'incidència per número, incidències falses); noms i tasques públics a `tasks.json`.
- Pendent de decisió: posar el servidor sota domini propi + regla gratuïta de límit de peticions de Cloudflare (workers.dev no en té).

## Web a Cloudflare Pages + repositori privat (18-11-2026, fil «Moure la web a Cloudflare Pages») — EN CURS
Decisió d'en Pau (18-11): fer-ho abans del Duro, per fases, cadascuna amb el seu OK. Estat: **fase 1 PUBLICADA el 18-11 (main eaa22b2), encara a GitHub Pages.** `push.midnightgroup.app` enllaçat i responent (18-11).
- **Horari i tasques pel servidor**: l'app demana `GET <servidor>/doc/changes.json` i `/doc/tasks.json` (públics, límit per IP). El servidor en guarda una còpia al Durable Object: la refresca de GitHub (amb token i ETag) com a molt cada 90 s (`DOC_FRESH`), de pas a cada cron, i **a l'instant** quan l'editor publica (`/admin/commit`; durant 2 min no fa cas de GitHub si encara torna el d'abans, `DOC_HOLD`). `/live` porta `d: { c, t }` (empremta de cada fitxer; `/doc` la porta a la capçalera `x-doc`): l'app només torna a baixar un fitxer quan l'empremta canvia (`docQuiet`), i igualment un cop cada 15 min. Sense `/live` (app tancada, sense parts) continua mirant cada 3 / 2 min.
- **Pla B**: si el servidor no respon (o és la versió vella: 404 que no és `nodoc`), l'app llegeix `changes.json`/`tasks.json` de la mateixa web com abans, però no aplica mai una còpia MÉS VELLA que la que ja té (`docOlder`). Per això **Cloudflare Pages ha de continuar reconstruint també amb els commits de l'editor** (no excloure'ls a «build watch paths»; límit gratuït 500 builds/mes).
- `publica-commit.sh` baixa amb `git` i el token (ja no de raw.githubusercontent, que no serveix repos privats). `publica-web.sh` salta sol el pas «activa GitHub Pages» si el repo és privat. `build_web.py` torna a generar `docs/_headers` (Cloudflare Pages: `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`).
- **Domini propi del servidor**: `instala.sh` intenta enllaçar `push.midnightgroup.app` i només el posa a `push.json` si respon; si no, tot segueix amb workers.dev. workers.dev es manté (mòbils amb la versió vella); la regla gratuïta de límit de peticions (1 regla, 10 s, per IP) només protegeix del tot quan workers.dev s'apagui (després del Duro).
- Revisió de seguretat del canvi (18-11): res greu. Arreglat després (cal `instala.sh`): la còpia de la web (pla B del servidor) mai trepitja una de més nova; si no es pot llegir, no es torna a provar abans de 30 s (`DOC_RETRY`); l'editor no pot publicar un fitxer de més de 400 KB.
- **Projecte de Cloudflare Pages creat el 18-11**: `midnight-webapp` → https://midnight-webapp.pages.dev (repo connectat, branca `main`, carpeta `docs`, sense build, previsualitzacions de branques DESACTIVADES). Provat al Chrome d'en Pau: totes les pàgines 200, `_headers` aplicat, el servidor accepta l'origen. `build_web.py` genera `docs/404.html` (sense ell, Pages torna l'app amb 200 a qualsevol adreça inexistent). El connector de Cloudflare d'aquí pot llegir Pages però no escriure-hi: els canvis es fan al tauler (Chrome d'en Pau).
- Fases que falten: (2, la resta) projecte de Cloudflare Pages connectat al repo (carpeta `docs/`, sense build), provar a `midnight-webapp.pages.dev` (ja és a `ORIGINS`; si el nom surt diferent, canviar-lo) i passar-hi `visualcrew` (núvol taronja); (3) repo privat uns dies després; (4) regla de límit de peticions.
- **01-12 (OK d'en Pau): GitHub Pages SENSE domini propi** (es va treure a Settings → Pages; GitHub va esborrar `docs/CNAME`, main 2c14882). Motiu: amb el domini, github.io ho redirigia tot i els mòbils amb la icona vella de github.io (d'abans del 03-11) es quedaven encallats amb La Castanyada (el service worker no pot actualitzar-se si sw.js torna una redirecció). Ara github.io serveix l'app actual: el SW vell s'actualitza i `MOVED` els porta a visualcrew (comprovat al Chrome d'en Pau). Apagar GitHub Pages del tot i fer privat el repo: després del Duro.
- **Tornada enrere** (si Cloudflare Pages falla): GitHub → Settings → Pages → Custom domain `visualcrew.midnightgroup.app` (torna a crear `docs/CNAME`) + CNAME `visualcrew` a `paupuig92.github.io` (núvol gris); 15–60 min pel certificat.
- Worker vell `midnight-app`: el 01-12 es va desconnectar del repo (les seves compilacions automàtiques fallaven a cada push i eren la ❌ de main) i es va esborrar el seu token «midnight-app». Continua fent la redirecció; s'esborra després del Duro.
- No provat de veritat (només sintaxi/lògica): `instala.sh` (zsh + Cloudflare) i `publica-commit.sh` amb token. `~/.local/bin/publica-midnight` del Mac (fora del repo) baixa de raw.githubusercontent: deixarà de funcionar amb el repo privat → fer servir `./publica-commit.sh`.

## Usuaris d'organització i avisos clars (01-12-2026, fil «Revisar admin i perfils d'organització») — PUBLICAT 01-12 (main 4649cfe + instala.sh)
- **Perfils**: els normals (lectors) són com sempre: trien el nom a «Soy…» i veuen les seves tasques; els crea qualsevol admin a Organización → Equipo. **Admins = usuaris amb contrasenya pròpia** (decisió d'en Pau: 3 admins). Prefets: **Pau** (propietari, accés total; entra amb ADMIN_PW, la contrasenya de sempre, que només sap ell), **Producción** i **Organización** (= màrqueting), aquests dos SENSE contrasenya fins que en Pau els la posa des de l'app (Organización → Usuarios).
- Servidor: taula `adm` al Durable Object (no s'esborra en canviar de festival): `h` = HMAC(SEND_KEY, `pw|k|contrasenya`) (sense el secret no es pot provar), `v` = versió. Login només amb contrasenya (`/admin/login` i `/gate/login`): el servidor troba de qui és (dues persones no poden tenir la mateixa; mínim 8). Sessió `a.<exp>.<k>.<v>.<sig>` de **30 dies**, desada a l'aparell (`midnight-adm-v1`, comuna a tots els festivals): en obrir Organización s'entra sol (`/admin/me`). Canviar una contrasenya o treure l'usuari = `v` nova = se li tanquen totes les sessions. Canviar ADMIN_PW les tanca totes. Les sessions velles de 12 h valen com a Pau.
- Rutes noves (POST, amb `s`): `/admin/me`, `/admin/pw` (la pròpia), `/admin/users` i `/admin/user` (només el propietari: crear, contrasenya, treure; Pau no es pot treure).
- **Signat**: a `/admin/commit` el servidor posa `byN` (nom de la sessió) als JSON i el missatge del commit comença pel nom («Producción: Cambio…»). L'app mostra «Horario actualizado por Producción». `noticeByK/noticeByN`: qui ha escrit l'aviso.
- **No s'esborra res d'altri**: Tareas/Equipo es combinen a 3 bandes (`tkMerge`) si algú altre ha publicat mentrestant (abans es preguntava i se'ls esborrava); l'esborrany desa el text del qual partia (`bd`), també si és d'un altre aparell de fa dies. Horari: si jo havia tret una actuació i l'altre l'ha canviada, es queda.
- **Textos dels avisos** (worker `schedText` / `taskText`, app `schedDiff`): «🕐 Cambio de horario · sábado» + «Nhymph empieza a las 11:30 (antes 11:00)», «Cancelado: X», «Nuevo: X a las…», «A las 14:00: Y en lugar de X», com a molt 4 línies; «📢 Aviso importante» / «📢 Aviso para Producción» amb «Nom: text»; **avís nou de tasques** («✅ Tarea nueva para ti» / «✅ Cambios en tus tareas») només a qui li toca (subs.yo), sense cap petició més (es calcula al cron). Push en castellà (el servidor no sap l'idioma del mòbil); toasts i «Últimos avisos» també en català. `cartel.json` porta `dayNames`.
- **Un sol pas (01-12 tarda, en Pau)**: ja no hi ha la targeta «Admin» a Ajustes. A «¿Quién eres?» tries qui ets: la cara d'un admin (p. ex. Pau) porta cadenat i en tocar-la demana la contrasenya allà mateix (formulari amb usuari invisible = el nom, per al Llavero); «Entrar sin contraseña (solo ver)» = lector. Els admins que no són a l'equip surten a «¿Eres de la organización?». `GET /admin/names` (públic, límit `doc`; l'app el demana en obrir el selector, com a molt cada 10 min, desat a `midnight-admn-v1`); `/admin/login` i `/gate/login` accepten `u` (clau de l'usuari): la contrasenya ha de ser d'aquell. Triar un altre perfil tanca la sessió d'admin (amb confirmació). Amb sessió, Ajustes mostra «Editar horario, avisos y tareas · Has entrado como X». El nucli avisa amb l'event `midnight-adm` (no crida les apps).
- Proves: `prova/servidor.mjs` (72, inclou usuaris i textos), **`prova/admin.mjs`** (27, inclou el pas únic; Chromium: Pau entra, posa contrasenya a Producción, sessió desada, canvi signat, tasques de dues persones juntades).
- Després de publicar: en Pau entra amb la seva contrasenya → Usuarios → posa contrasenya a Producción i a Organización i els la dona en persona.

## Mapa del Duro i Momentos fora (01-12-2026, fil «Afegir app de mapa a Apps») — NO PUBLICAT
- L'app **Mapa** ja era genèrica (`FEST.maps`, Castanyada/Cabró Rock): `{ img, title, alt, geo?, text?, links?, dark? }`.
- Duro: **plànol propi** amb l'estètica del Black Hangar (en Pau: el PDF és només referència; v2 redissenyada amb un expert en mapes de festival, sense Organització/Camerinos per decisió d'en Pau; entorn situat a ull amb la vista de satèl·lit d'en Pau) = `festivals/duro-black-hangar-2026/img/plano.svg` (~71 KB, fonts del festival incrustades i retallades; viewBox 300 10 1880 1540; ruïna de Can Guitet = la L grisa del CAD). El genera `festivals/duro-black-hangar-2026/plano.py` (fora d'`img/`, no es publica) a partir del PDF «2026 11 24 Plànols DURO CFA_1.0» (1/600): coordenades = píxels del PDF retallat a 2000 px (~7,8 px/m, nord ≈ amunt). Per canviar-lo: editar plano.py → `python3 festivals/duro-black-hangar-2026/plano.py festivals/duro-black-hangar-2026/img festivals/duro-black-hangar-2026/img/plano.svg` (cal `pip install fonttools brotli`).
- Simplificat per en Pau (01-12): NOMÉS carpa Black Hangar, Can Guitet com una línia en L (la casa, en Pau: «és com una línia»), foodtrucks, entrada, sortida, emergències (ambulàncies), acreditacions, box media (una caseta, al triangle de terra entre la tanca oest, la punta SO de la carpa i el bosc, marcat per en Pau 01-12) i estructures. FORA (no tornar-hi): sortides i accessos d'emergència, WC, cashless, aigua, lockers, containers, escenari, FOH, generadors, Organització, recorregut a peu, barres de porta (entrada/sortida només amb icona) i casetes del costat de les ambulàncies.
- **GPS «Dónde estoy»**: 5 punts d'en Pau de Google Maps (escenari, entrada principal, acreditacions, sortida principal A3, caseta box media). Provat a Chromium amb ubicació simulada.
- `build_web.py` ara també posa els `.svg` d'`img/` a la cache del SW (sense cobertura); `prova.js` serveix `.svg`.
- Nou `dark: 'invert'` (opcional per mapa): plànols CAD en blanc es giren en tema fosc (`.mapbox.inv`). El Duro ja no el fa servir.
- Zoom: toc = 2,5× al punt tocat (abans 230%); **pessic amb dos dits 1×–6×** (`mapZoom`, touch events a `#mapList`, `touch-action: pan-x pan-y`); ampliat, el requadre creix fins al 62% de la pantalla.
- Sense `geo` la fitxa diu «Plano» (no «GPS»). Fitxa Mapa: mitja amplada al costat de Multicams si n'hi ha; ample si no.
- **Momentos fora del hub** (en Pau, 01-12): la fitxa porta `hidden` a l'HTML. El codi, les marques del mòbil (localStorage) i les del servidor (`/mk`) es queden; sense marcar res no fa cap petició. Tornar-la: treure `hidden` de `data-app="mk"`.
- Toca build_web.py i porta imatge nova: cal fusionar la branca sencera i `publica-web.sh` (sense instala.sh).

## Foto fixa del 3D de Multicams (02-12-2026, fil «Arreglar render 3D antic a Multicam») — PUBLICAT 02-12 (main 78e2da9)
- Abans, mentre el 3D carregava (three.js ~700 KB), sense WebGL o quan l'iPhone treu la targeta gràfica, sortia `carpa-3d.webp` (il·lustració de Nano Banana del disseny VELL). Esborrada.
- Ara `plan` pot ser per dia (`{ 1: …, 2: … }`, com `scene3d.model`): Duro = `img/3d-universo-makina.webp` i `img/3d-240kmh.webp`, fotos del 3D definitiu amb la vista inicial i sense càmeres (mateix enquadrament i mida 1.35 que el llenç; el 3D hi entra amb un fos, sense l'animació de traçar). Amb `scene3d`, els números (`at`) no surten sobre la foto.
- Les fa `node prova/foto3d.js` (després de `python3 -I build_web.py`; tornar a fer build després). **Si canvia el .mvr (mvr3d.py), refer les fotos.**
- Mòbils amb caché vella: noms de fitxer nous + sw.js nou → s'actualitzen sols.

## Moodboard (01-12-2026, fil «Afegir moodboard a Apps»)
- App nova al hub d'Apps (fitxa ampla al final, `order: 5`): cada secció és una pestanya (Duro: **Vídeo** i **Foto**, en Pau 01-12; buida = «Aún no hay referencias»), graella i visor a pantalla completa (lliscar = passar, avall = tancar). Els vídeos es veuen sols a la graella com un GIF (amplada sencera, en bucle i sense so; `IntersectionObserver`: només el que és a la pantalla es baixa i es reprodueix, es paren en sortir) i porten botó «YouTube ↗». Paleta de colors opcional (el Duro no en porta). Compartiment propi `mood` (marques `// ==== MOODBOARD ====`, a `PARTS`).
- Dades a `FEST.mood` (bloc del festival, **després** de l'objecte FEST i entre parèntesis `FEST.mood = ({ … });` perquè build_web.py llegeix FEST fins a l'últim «};»): `note`, `colors: [[hex, nom]]`, `sections: [{ name, note, imgs: [[nom, peu]] }]`. Sense `mood`, la fitxa no surt. Les dades no es tradueixen a ca.html (com l'horari).
- Decisió d'en Pau (01-12): s'omple per **carpeta del festival** (no pujant des de l'app ni amb enllaços). Cap petició al servidor d'avisos: són fitxers de la web. No es precarreguen (són a `img/mood/`, subcarpeta): el service worker guarda les que es veuen. En Pau (01-12): el moodboard és de **referències d'altres festivals (vídeo o foto)**, sense colors ni imatges pròpies. Secció buida = no surt.
- **Vídeos** (01-12): GIF/mp4/mov → `mood.py` en fa `<nom>.mp4` (H.264 sense so, ~0,5–0,9 MB) + pòster; a `FEST.mood` porten `{ v: 1, url }`. Al visor van en bucle i sense so; el mp4 no es guarda offline (el service worker deixa passar els .mp4), sense xarxa es veu el pòster. `url` = botó «Ver el original ↗». Duro: 5 aftermovies de la p. 15 del doc de Media.
- Compte: el repositori és públic, les referències també ho seran.

## Fondo de pantalla (02-12-2026, fil «Crear fons de pantalla iPhone amb horaris») — NO PUBLICAT
- App nova a Apps (fitxa ampla, `order: 4`, pestanya `fondo`, compartiment propi `fondo` a `PARTS`): fa AL MÒBIL (canvas, cap petició nova) una imatge per a la pantalla de bloqueig amb l'horari d'un dia (xips de dia; amb diversos escenaris, xips d'escenari i «Todos» només si el dia té ≤ 14 sets). Fa servir `ALL` (amb els canvis de l'organització) i els meus artistes en groc. Peu amb «ACT. dd/mm hh:mm» (quan s'ha fet) per saber si és vell.
- Disseny consultat amb un dissenyador gràfic i un expert en fons d'iOS (02-12): mida = la de la pantalla (`screen × devicePixelRatio`; si no té sentit, 1179×2556); zones en fracció d'alçada sobre 1179×2556: 0–690 res (rellotge de vidre d'iOS 26), targeta del dia 690–870 (logo `FEST.deco.days[d]`), llista 910–2070 (per sota hi ha notificacions i llanterna/càmera), peu a 2300/2340 entre els dos botons. Artista gran (`--title` 800, si no hi cap `--cond`, mínim 46 px), hora en `--mono`; > 16 sets d'un escenari = dues columnes. Sempre fosc (colors de `FEST.theme`, no del mode clar).
- Opcional per festival: `FEST.wall = ({ cards: [[c1, c2] per dia], top: imatge dins la targeta, floor: imatge a baix })` (bloc del festival, després de FEST i entre parèntesis, com `FEST.mood`). Sense, surt amb els colors del tema.
- Desar: `navigator.share({ files })` NOMÉS amb el fitxer (amb títol/text iOS amaga «Guardar imagen»); el PNG es prepara abans del toc. Si no es pot: imatge a pantalla completa «Mantén pulsada → Guardar en Fotos» (+ «Descargar» fora d'iOS). `<a download>` no: va a Arxius, no a Fotos.
- Toca build_web.py (PARTS): cal fusionar la branca sencera i `publica-web.sh`.

## Regles
- **Abans de publicar (`publica-web.sh` o `push/instala.sh`) SEMPRE preguntar a en Pau** (28-10-2026).
- **Secrets mai es llegeixen, mostren ni copien**: `~/.config/midnight-webapp/*` (github-token, admin-password, admin-salt, cloudflare-token, vapid.json, send-key, push.json). Els scripts els fan servir; jo no.
- Mai demanar la contrasenya d'admin; en Pau desa secrets amb `read -rs`.
- **Mai fer proves escrivint el `docs/changes.json` real** sense preguntar (un cop vaig trepitjar un canvi de l'organització).
- Per canviar l'app: editar `index.html` → `./publica-web.sh` → republicar l'artifact. Si es toca `push/worker.js` → `push/instala.sh`.
- GitHub Pages: ~10 publicacions/hora → l'organització ha d'agrupar canvis.
- Si una acció es denega, no buscar drecera: dir-ho a en Pau.
- Descartat: calendari .ics (no anava a l'iPhone), ubicació en temps real, pagar Cloudflare.

## Detall de cada app → `DETALL-APPS.md`
Sol, microanimacions, Cámaras/multicàmera, Momentos, Tiempo, Timecode, Apps, Mi plan/tasques, millores d'equip, dades d'exemple i decisions descartades (fotos de perfil...). **Llegeix-lo només quan toquis una d'aquestes apps.**

## Festivals (des del 26-10-2026)
- Tot el que canvia d'un festival a un altre és al bloc `/* ==== FESTIVAL ==== */` d'`index.html` (objecte `FEST`: id, key, nom, dia, inici/final, colors, `rides` opcional, escenaris, horari).
- **Cada festival a la seva carpeta `festivals/<id>/`** (`festival.js` + `img/` amb banner.jpg, un `<escenari>.png` per escenari, fonts…). Un festival nou = carpeta nova; no es barreja res (en Pau, 03-11). `build_web.py` agafa les imatges directament de `festivals/<FEST.id>/img/` i les publica a `docs/img/<id>/` (així un mòbil no barreja el banner d'un festival amb el d'un altre).
- Diversos dies: `days: ['Sábado 5', 'Domingo 6']` i hores `2/11:00` (2n dia). Graella amb pestanyes; tasques amb `# Domingo`. Tema: `--mono` opcional per a hores i subtítols.
- `python3 festival.py` (llista) · `python3 festival.py <id>` (el posa a l'app) · `python3 festival.py --desa` (guarda l'actual). Després `./publica-web.sh`.
- `changes.json` porta `fest`: l'app i el servidor ignoren els d'un altre festival (els antics sense `fest` = Bass). Claus del mòbil amb prefix `FEST.key`.
- El servidor d'avisos llegeix dia/hores de `cartel.json`; en canviar de festival esborra els mòbils anteriors. Cal `push/instala.sh` després de publicar un festival nou.
- La còpia `festivals/bass-in-the-park-2026/original/` es va esborrar el 05-11 (queda a l'historial de git: commit df40369).
- Comptador «⏳ quedan X h» fins al final (status + barra fina de dalt).

## Pendent
- Després de cada festival: revisar que el cron del servidor s'atura (`END`), esborrar les dades dels mòbils, revocar tokens caducats (vegeu memòria «seguretat-app»).
- Retocs petits de UI que van quedar: microtextos, vista horitzontal, Organización darrere un enllaç.
