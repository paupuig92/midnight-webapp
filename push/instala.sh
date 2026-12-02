#!/bin/zsh
# Instal·la (o actualitza) el servidor de notificacions a Cloudflare Workers amb l'API, sense Node ni wrangler.
# Fa servir el token de ~/.config/midnight-webapp/cloudflare-token (no es mostra mai) i les claus de claus.sh.
# Al final escriu ~/.config/midnight-webapp/push.json amb l'adreça del servidor i la clau pública (les fa servir build_web.py).
set -e
cd "${0:A:h}"
CONF=~/.config/midnight-webapp
NAME=midnight-push
[[ -s $CONF/cloudflare-token ]] || { echo "Falta el token de Cloudflare a $CONF/cloudflare-token"; exit 1; }
[[ -s $CONF/vapid.json ]] || ./claus.sh
PRIV=$(mktemp -d); trap 'rm -rf "$PRIV"' EXIT
print -r -- "Authorization: Bearer $(<$CONF/cloudflare-token)" > $PRIV/auth
API=https://api.cloudflare.com/client/v4
cf() { curl -sS -H @$PRIV/auth "$@"; }
ok() { python3 -I -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get("success") else (print("Error de Cloudflare:", [e.get("message") for e in d.get("errors", [])]) or 1))'; }
val() { python3 -I -c "import json,sys; d=json.load(sys.stdin); print($1)"; }

# Compte
ACCT=$(cf $API/accounts | val 'd["result"][0]["id"] if d.get("result") else ""')
[[ -n $ACCT ]] || { echo "El token no veu cap compte. Revisa els permisos del token."; exit 1; }
echo "ok compte"

# (18-11-2026) L'espai de dades antic (KV «midnight-push-subs», del Bass in the Park) ja no s'enllaça ni es crea:
# les dades viuen al Durable Object. En Pau el pot esborrar del tauler de Cloudflare quan vulgui.
KV=-

# Clau secreta dels lots d'enviament (el servidor es crida a si mateix; ningú més pot fer servir /send)
[[ -s $CONF/send-key ]] || { openssl rand -hex 24 > $CONF/send-key; chmod 600 $CONF/send-key; }

# Editor de l'organització: la contrasenya i el token de GitHub viuen NOMÉS al servidor (secrets de Cloudflare), ja no dins la web.
# Token: editor-token (recomanat: un token només per a l'editor, «Contents: write» de midnight-webapp) o, si no n'hi ha, github-token.
EDTOK=$CONF/editor-token
[[ -s $EDTOK ]] || EDTOK=$CONF/github-token
[[ -s $CONF/admin-password && -s $EDTOK ]] || { echo "Falta la contrasenya ($CONF/admin-password) o el token de l'editor ($EDTOK)"; exit 1; }
python3 -I -c 'import sys; sys.exit(0 if len(open(sys.argv[1], "rb").read().strip()) >= 8 else 1)' $CONF/admin-password || {
  echo "ATURAT: la contrasenya de l'organització ha de tenir 8 caràcters o més, i que no sigui una paraula del diccionari."
  echo "Canvia-la amb:  read -rs 'p?Contrasenya nova: ' && print -rn -- \"\$p\" > $CONF/admin-password && chmod 600 $CONF/admin-password"
  exit 1; }

# Codi d'equip (opcional, 09-11-2026): només obre l'app fora de dates, no deixa editar. Mínim 6 caràcters i diferent de la contrasenya d'admin.
APPC=$CONF/app-code
[[ -s $APPC ]] || APPC=$CONF/access-code   # (el mateix codi, amb l'altre nom que es va fer servir el 09-11)
if [[ -s $APPC ]]; then
  python3 -I -c 'import sys; a=open(sys.argv[1],"rb").read().strip(); b=open(sys.argv[2],"rb").read().strip(); sys.exit(0 if len(a) >= 6 and a != b else 1)' $APPC $CONF/admin-password || {
    echo "ATURAT: el codi d'equip ha de tenir 6 caràcters o més i ha de ser DIFERENT de la contrasenya d'admin."
    echo "Canvia'l amb:  read -rs 'c?Codi nou: ' && print -rn -- \"\$c\" > $APPC && chmod 600 $APPC"
    exit 1; }
else
  APPC=""   # sense codi d'equip: fora de dates només hi entra l'admin
fi

# Codi (amb el cartell a dins) + enllaços. La clau privada va com a secret; mai surt per pantalla
python3 -I - $CONF/vapid.json $KV $PRIV/meta.json $CONF/send-key ../docs/cartel.json worker.js $PRIV/worker.js $CONF/admin-password $EDTOK "$APPC" <<'PY'
import sys, json
v = json.load(open(sys.argv[1]))
cartel = json.load(open(sys.argv[5]))
code = open(sys.argv[6]).read().replace("/*CARTEL*/null/*CARTEL*/", json.dumps(cartel, ensure_ascii=False))
open(sys.argv[7], "w").write(code)
meta = {"main_module": "worker.js", "compatibility_date": "2024-09-23", "bindings": [
  {"type": "durable_object_namespace", "name": "STORE", "class_name": "Store"},
  {"type": "service", "name": "SELF", "service": "midnight-push"},
  {"type": "secret_text", "name": "VAPID_JWK", "text": json.dumps(v["jwk"])},
  {"type": "secret_text", "name": "SEND_KEY", "text": open(sys.argv[4]).read().strip()},
  {"type": "secret_text", "name": "ADMIN_PW", "text": open(sys.argv[8], encoding="utf-8").read().strip()},
  {"type": "secret_text", "name": "GH_TOKEN", "text": open(sys.argv[9]).read().strip()},
  {"type": "plain_text", "name": "VAPID_PUBLIC", "text": v["public"]}]
  + ([{"type": "secret_text", "name": "APP_CODE", "text": open(sys.argv[10], encoding="utf-8").read().strip()}] if sys.argv[10] else []),
  "migrations": {"new_tag": "v1", "new_sqlite_classes": ["Store"]}}
open(sys.argv[3], "w").write(json.dumps(meta))
json.dump({k: v for k, v in meta.items() if k != "migrations"}, open(sys.argv[3] + ".nomig", "w"))
PY
upload() { cf -X PUT "$API/accounts/$ACCT/workers/scripts/$NAME" -F "metadata=@$1;type=application/json" -F "worker.js=@$PRIV/worker.js;type=application/javascript+module"; }
# El primer cop crea l'emmagatzematge (migració v1); després ja hi és i es puja sense
upload $PRIV/meta.json > $PRIV/up.json
if ! ok < $PRIV/up.json 2>/dev/null; then
  if grep -qi migration $PRIV/up.json; then upload $PRIV/meta.json.nomig | ok; else ok < $PRIV/up.json; fi
fi
echo "ok servidor"

# Subdomini de workers.dev (el primer cop no n'hi ha: es crea)
SUB=$(cf $API/accounts/$ACCT/workers/subdomain | val 'd["result"]["subdomain"] if d.get("result") else ""')
if [[ -z $SUB ]]; then
  for cand in midnightgroup midnight-group midnight-app-bitp midnight-$RANDOM; do
    if cf -X PUT -H 'content-type: application/json' --data "{\"subdomain\":\"$cand\"}" $API/accounts/$ACCT/workers/subdomain | ok 2>/dev/null; then SUB=$cand; echo "ok subdomini: $SUB.workers.dev"; break; fi
  done
fi
[[ -n $SUB ]] || { echo "No s'ha pogut crear el subdomini de workers.dev: entra un cop a Workers & Pages al tauler de Cloudflare i torna a executar"; exit 1; }

# Cada minut
cf -X PUT -H 'content-type: application/json' --data '[{"cron":"* * * * *"}]' "$API/accounts/$ACCT/workers/scripts/$NAME/schedules" | ok
echo "ok cada minut"

# Adreça de reserva (*.workers.dev). Des del 02-12-2026 (en Pau) està APAGADA: l'app només parla amb el domini propi,
# que té la regla gratuïta de límit de peticions. Només s'encén sola si el domini propi no respon (vegeu el final).
cf -X POST -H 'content-type: application/json' --data '{"enabled":false,"previews_enabled":false}' "$API/accounts/$ACCT/workers/scripts/$NAME/subdomain" >/dev/null || true
URL="https://$NAME.$SUB.workers.dev"

# Domini propi (18-11-2026): https://push.midnightgroup.app. Sota el domini propi Cloudflare hi pot posar una regla
# gratuïta de límit de peticions (a *.workers.dev no es pot; regla «Limite servidor avisos (push)», 100 peticions / 10 s per IP).
# Si no respon (falta el permís al token, o el certificat encara s'està fent), s'encén workers.dev de reserva perquè res es trenqui
# i n'hi ha prou de tornar a executar aquest script més tard.
DOM=push.midnightgroup.app
ZONE=$(cf "$API/zones?name=midnightgroup.app" 2>/dev/null | val 'd["result"][0]["id"] if d.get("result") else ""' 2>/dev/null || true)
if [[ -n $ZONE ]]; then
  cf -X PUT -H 'content-type: application/json' --data "{\"hostname\":\"$DOM\",\"service\":\"$NAME\",\"environment\":\"production\",\"zone_id\":\"$ZONE\"}" "$API/accounts/$ACCT/workers/domains" > $PRIV/dom.json 2>/dev/null || true
  ok < $PRIV/dom.json >/dev/null 2>&1 && echo "ok domini propi enllaçat: $DOM" || echo "avís: el token no ha pogut enllaçar $DOM (si ja està enllaçat des del tauler, no passa res)"
else
  echo "avís: el token no veu el domini midnightgroup.app (si $DOM ja està enllaçat des del tauler, no passa res)"
fi
for i in {1..6}; do
  if curl -sS --max-time 8 "https://$DOM/" 2>/dev/null | grep -q midnight-push; then
    python3 -I -c 'import json,sys; v=json.load(open(sys.argv[1])); json.dump({"url": sys.argv[2], "public": v["public"]}, open(sys.argv[3], "w"))' $CONF/vapid.json "https://$DOM" $CONF/push.json
    chmod 600 $CONF/push.json
    echo "ok l'app farà servir https://$DOM"
    exit 0
  fi
  sleep 5
done
echo "El domini propi encara no respon: encenc workers.dev de reserva ($URL)."
cf -X POST -H 'content-type: application/json' --data '{"enabled":true}' "$API/accounts/$ACCT/workers/scripts/$NAME/subdomain" >/dev/null || true
python3 -I -c 'import json,sys; v=json.load(open(sys.argv[1])); json.dump({"url": sys.argv[2], "public": v["public"]}, open(sys.argv[3], "w"))' $CONF/vapid.json $URL $CONF/push.json
chmod 600 $CONF/push.json
for i in {1..12}; do
  if curl -sS "$URL/" 2>/dev/null | grep -q midnight-push; then echo "ok el servidor respon a $URL (torna a executar l'script més tard per passar al domini propi)"; exit 0; fi
  sleep 5
done
echo "Instal·lat, però encara no respon (pot trigar un minut)."
