#!/usr/bin/env bash
# ── VinoManager — installazione ──────────────────────────────────────────────
#
# Avvia l'applicazione da immagini già pronte. Non compila mai niente.
# È rieseguibile: rilanciarlo su un'installazione già avviata la aggiorna
# senza toccare i dati.
#
# Funziona in due contesti, e capisce da solo in quale si trova:
#
#   - cartella clonata dal repo → scarica le immagini da GHCR
#   - pacchetto scompattato     → le carica da ./images/, senza internet

set -euo pipefail

cd "$(dirname "$0")"

rosso()  { printf '\033[31m%s\033[0m\n' "$*"; }
verde()  { printf '\033[32m%s\033[0m\n' "$*"; }
giallo() { printf '\033[33m%s\033[0m\n' "$*"; }
titolo() { printf '\n\033[1m── %s\033[0m\n' "$*"; }

errore() { rosso "ERRORE: $*"; exit 1; }

# ── 1. Prerequisiti ──────────────────────────────────────────────────────────
titolo "Controllo prerequisiti"

command -v docker >/dev/null 2>&1 \
    || errore "Docker non è installato. Vedi https://docs.docker.com/get-docker/"

docker info >/dev/null 2>&1 \
    || errore "Docker è installato ma il daemon non risponde. Avvia Docker Desktop (o: sudo systemctl start docker)."

docker compose version >/dev/null 2>&1 \
    || errore "Manca il plugin 'docker compose' (v2). Aggiorna Docker."

verde "Docker $(docker version --format '{{.Server.Version}}') pronto"

# ── 2. Quale compose e quale template ────────────────────────────────────────
# Nel pacchetto c'è un solo compose e si chiama docker-compose.yml. Nel repo
# clonato ce ne sono tre (sviluppo, prod, release): va scelto esplicitamente,
# altrimenti Docker prenderebbe quello di sviluppo, che compila i sorgenti —
# esattamente ciò che qui non deve succedere.
if [ -f docker-compose.release.yml ]; then
    COMPOSE=(docker compose -f docker-compose.release.yml)
    TEMPLATE=.env.release.example
else
    COMPOSE=(docker compose)
    TEMPLATE=.env.example
fi

[ -f "$TEMPLATE" ] || errore "Manca $TEMPLATE: l'installazione è incompleta."

# ── 3. Configurazione ────────────────────────────────────────────────────────
titolo "Configurazione"

if [ ! -f .env ]; then
    cp "$TEMPLATE" .env
    giallo "Creato il file .env dal template."
    echo
    echo "Aprilo e compila almeno SECRET_KEY e POSTGRES_PASSWORD, poi rilancia:"
    echo "    ./install.sh"
    exit 1
fi

# Legge una variabile da .env senza eseguirlo (un valore con spazi o '$' non
# deve poter diventare un comando).
leggi_env() {
    sed -n "s/^$1=//p" .env | tail -n 1
}

for chiave in SECRET_KEY POSTGRES_PASSWORD POSTGRES_DB POSTGRES_USER; do
    if [ -z "$(leggi_env "$chiave")" ]; then
        errore "$chiave non è valorizzata in .env"
    fi
done

verde "File .env presente e valorizzato"

# ── 4. File e cartelle che i mount si aspettano ──────────────────────────────
# Se un percorso montato non esiste, Docker ci crea una DIRECTORY vuota: il
# container parte e fallisce dopo, con un errore che non spiega la causa.
mkdir -p nginx/certs backup
[ -f backup/rclone.conf ] || touch backup/rclone.conf
[ -f nginx/nginx.conf ]   || errore "Manca nginx/nginx.conf: il pacchetto è incompleto."

# ── 5. Immagini ──────────────────────────────────────────────────────────────
titolo "Immagini Docker"

# Due canali, stesse immagini. Il pacchetto ha la precedenza: se l'archivio c'è,
# non ha senso scaricare da internet ciò che si ha già su disco.
#
# Cercato con una glob e non con 'ls': senza la cartella images/ — il caso
# normale quando si parte da una clone — 'ls' esce con errore, e sotto
# 'set -e' ucciderebbe lo script proprio prima del ramo che scarica.
archivio=""
for f in images/*.tar.gz; do
    if [ -f "$f" ]; then archivio="$f"; break; fi
done

if [ -n "$archivio" ]; then
    echo "Carico da $archivio (può richiedere qualche minuto)..."
    gunzip -c "$archivio" | docker load
    verde "Immagini caricate dal pacchetto"
else
    prefisso=$(leggi_env IMAGE_PREFIX)
    [ -n "$prefisso" ] || errore "Non c'è nessun archivio in images/ e IMAGE_PREFIX non è impostato in .env: non so da dove prendere le immagini."

    echo "Scarico da $prefisso (solo i layer cambiati)..."
    "${COMPOSE[@]}" pull \
        || errore "Download fallito. Se il registry è privato serve prima autenticarsi:  docker login ghcr.io"
    verde "Immagini scaricate dal registry"
fi

# ── 6. Avvio ─────────────────────────────────────────────────────────────────
titolo "Avvio dei servizi"

"${COMPOSE[@]}" up -d

echo
echo "Attendo che l'applicazione risponda (il primo avvio crea il database)..."

porta=$(leggi_env HTTP_PORT); porta=${porta:-8090}

for _ in $(seq 1 60); do
    if [ "$("${COMPOSE[@]}" ps --format '{{.Health}}' nginx 2>/dev/null)" = "healthy" ]; then
        titolo "Pronto"
        verde "VinoManager risponde su http://localhost:$porta"
        echo
        echo "Utente iniziale: admin / admin — cambia la password dal pannello"
        echo "http://localhost:$porta/admin/ appena entri."
        exit 0
    fi
    sleep 5
done

giallo "I servizi sono partiti ma l'applicazione non risponde ancora."
echo "Controlla lo stato e i log con:"
echo "    ${COMPOSE[*]} ps"
echo "    ${COMPOSE[*]} logs backend --tail=50"
exit 1
