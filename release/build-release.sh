#!/usr/bin/env bash
# ── VinoManager — costruzione di una release ─────────────────────────────────
#
# Compila le immagini dai sorgenti UNA VOLTA, poi le consegna su due canali.
# Sono le stesse immagini in entrambi i casi: stesso build, stesso ID.
#
#   - registry (docker push) — canale principale. Installare e aggiornare
#     costano un 'docker compose pull': viaggiano solo i layer cambiati.
#
#   - pacchetto autonomo (docker save) — la ruota di scorta. Cartella + tar.gz
#     che girano su qualsiasi macchina x86_64 con Docker, senza sorgenti e
#     senza rete. Serve quando il server di destinazione non raggiunge il
#     registry: non contiene nostre credenziali, e non ne richiede sue.
#
# USO
#   ./release/build-release.sh [versione] [cartella-destinazione]
#
#   REGISTRY=ghcr.io/automationcontrolhub/ ./release/build-release.sh 1.0.0
#       pubblica sul registry (richiede prima: docker login ghcr.io)
#
#   PACCHETTO=0 REGISTRY=ghcr.io/automationcontrolhub/ ./release/build-release.sh 1.0.0
#       solo registry, senza generare il tar (più veloce, ~350 MB in meno)
#
#   PACCHETTO=minimo REGISTRY=ghcr.io/automationcontrolhub/ ./release/build-release.sh 1.0.0
#       installer da ~30 KB: solo i file di configurazione, immagini dal
#       registry. È quello che si consegna al cliente — nessun sorgente dentro.
#
# PACCHETTO: 0 = nessuno | 1 = completo con immagini | minimo = solo installer
#
# Default: versione 1.0.0, destinazione ../vinomanager-dist,
#          pacchetto completo, push no.

set -euo pipefail

VERSIONE="${1:-1.0.0}"
PROGETTO="$(cd "$(dirname "$0")/.." && pwd)"
DESTINAZIONE="${2:-$(dirname "$PROGETTO")/vinomanager-dist}"
REGISTRY="${REGISTRY:-}"
PACCHETTO="${PACCHETTO:-1}"

# Il nome distingue le due varianti: consegnare per sbaglio quella sbagliata
# si scopre solo sul posto, quando il cliente lancia l'installazione.
if [ "$PACCHETTO" = "minimo" ]; then
    BUNDLE="$DESTINAZIONE/vinomanager-$VERSIONE-installer"
else
    BUNDLE="$DESTINAZIONE/vinomanager-$VERSIONE"
fi

# Immagini di base: versione fissata qui, non "latest", altrimenti la stessa
# release ricostruita fra sei mesi conterrebbe altro.
BASI=(postgres:16-alpine redis:7-alpine nginx:1.27-alpine)

titolo() { printf '\n\033[1m── %s\033[0m\n' "$*"; }
verde()  { printf '\033[32m%s\033[0m\n' "$*"; }
rosso()  { printf '\033[31m%s\033[0m\n' "$*"; }

if [ -z "$REGISTRY" ] && [ "$PACCHETTO" = "0" ]; then
    rosso "Né registry né pacchetto: non produrrei niente. Imposta REGISTRY, oppure PACCHETTO=1."
    exit 1
fi

case "$PACCHETTO" in
    0|1|minimo) ;;
    *) rosso "PACCHETTO='$PACCHETTO' non riconosciuto. Valori ammessi: 0, 1, minimo."; exit 1 ;;
esac

# Un installer minimo che punta a immagini mai pubblicate è inutilizzabile, e
# il cliente lo scopre solo davanti al server. Meglio dirlo adesso.
if [ "$PACCHETTO" = "minimo" ] && [ -z "$REGISTRY" ]; then
    giallo() { printf '\033[33m%s\033[0m\n' "$*"; }
    giallo "ATTENZIONE: installer minimo senza push. Assicurati che le immagini $VERSIONE siano già sul registry."
fi

titolo "VinoManager $VERSIONE"

# ── 1. Build delle immagini applicative ──────────────────────────────────────
titolo "Build immagini"

# Niente --pull: le basi restano quelle già scaricate, così la release
# corrisponde a ciò che è stato provato in sviluppo e non a un aggiornamento
# comparso su Docker Hub stanotte.
docker build -t "vinomanager-backend:$VERSIONE"  -f "$PROGETTO/backend/Dockerfile.prod"  "$PROGETTO/backend"
docker build -t "vinomanager-frontend:$VERSIONE" -f "$PROGETTO/frontend/Dockerfile.prod" "$PROGETTO/frontend"
docker build -t "vinomanager-backup:$VERSIONE"   -f "$PROGETTO/backup/Dockerfile"        "$PROGETTO/backup"

for base in "${BASI[@]}"; do
    docker image inspect "$base" >/dev/null 2>&1 || docker pull "$base"
done

IMMAGINI=(
    "vinomanager-backend:$VERSIONE"
    "vinomanager-frontend:$VERSIONE"
    "vinomanager-backup:$VERSIONE"
    "${BASI[@]}"
)

# La versione è decisa in un posto solo: l'argomento di questo script. Il
# template la riceve da qui, così una clone fatta domani parte dalla versione
# appena pubblicata invece che da una vecchia rimasta indietro.
VERSIONE_TEMPLATE=$(sed -n 's/^VINOMANAGER_VERSION=//p' "$PROGETTO/.env.release.example")
if [ "$VERSIONE_TEMPLATE" != "$VERSIONE" ]; then
    sed -i "s|^VINOMANAGER_VERSION=.*|VINOMANAGER_VERSION=$VERSIONE|" "$PROGETTO/.env.release.example"
    verde ".env.release.example aggiornato: $VERSIONE_TEMPLATE → $VERSIONE (ricordati di committarlo)"
fi

# ── 2. Pubblicazione sul registry ────────────────────────────────────────────
# Nessun rebuild: si aggiunge un tag alle immagini appena costruite, quindi ciò
# che finisce sul registry e ciò che finisce nel tar.gz hanno lo stesso ID.
# Le basi (postgres, redis, nginx) restano su Docker Hub: ripubblicarle non
# aggiungerebbe niente, e il compose le prende da lì in entrambi i casi.
if [ -n "$REGISTRY" ]; then
    titolo "Pubblicazione su $REGISTRY"

    docker info 2>/dev/null | grep -q "Username" \
        || grep -q "ghcr.io" "${DOCKER_CONFIG:-$HOME/.docker}/config.json" 2>/dev/null \
        || { rosso "Non risulti autenticato al registry. Esegui prima:  docker login ghcr.io"; exit 1; }

    for nome in backend frontend backup; do
        docker tag  "vinomanager-$nome:$VERSIONE" "$REGISTRY""vinomanager-$nome:$VERSIONE"
        docker push "$REGISTRY""vinomanager-$nome:$VERSIONE"
    done
    verde "Pubblicate 3 immagini su $REGISTRY"
fi

if [ "$PACCHETTO" = "0" ]; then
    echo
    verde "Fatto. Per installare da registry: clona il repo, compila .env, ./install.sh"
    exit 0
fi

# ── 3. Struttura del pacchetto ───────────────────────────────────────────────
# Da qui in poi si costruisce ciò che va consegnato al cliente. In entrambe le
# varianti contiene SOLO i file di configurazione: i sorgenti restano nostri,
# l'applicazione vive dentro le immagini.
titolo "Assemblaggio pacchetto → $BUNDLE"

rm -rf "$BUNDLE"
mkdir -p "$BUNDLE/nginx/certs" "$BUNDLE/backup"

# Gli stessi file che servono il repo clonato, senza copie divergenti. Nel
# pacchetto il compose prende il nome di default, così basta 'docker compose'.
cp "$PROGETTO/docker-compose.release.yml" "$BUNDLE/docker-compose.yml"
cp "$PROGETTO/install.sh"                 "$BUNDLE/"
cp "$PROGETTO/nginx/nginx.conf"           "$BUNDLE/nginx/"
cp "$PROGETTO/release/LEGGIMI.md"         "$BUNDLE/"
chmod +x "$BUNDLE/install.sh"

# La versione va fissata sempre, perché il compose non punti a un tag
# inesistente. IMAGE_PREFIX invece dipende da dove il cliente prenderà le
# immagini, ed è l'unica differenza fra le due varianti del pacchetto.
if [ "$PACCHETTO" = "minimo" ]; then
    # Le immagini arrivano dal registry: il prefisso resta quello del template.
    sed -e "s|^VINOMANAGER_VERSION=.*|VINOMANAGER_VERSION=$VERSIONE|" \
        "$PROGETTO/.env.release.example" > "$BUNDLE/.env.example"
else
    # Le immagini sono in images/: cercarle su GHCR vanificherebbe il senso
    # di un pacchetto pensato per macchine senza accesso al registry.
    sed -e "s|^VINOMANAGER_VERSION=.*|VINOMANAGER_VERSION=$VERSIONE|" \
        -e "s|^IMAGE_PREFIX=.*|IMAGE_PREFIX=|" \
        "$PROGETTO/.env.release.example" > "$BUNDLE/.env.example"
fi

# Segnaposto: senza questi percorsi Docker monterebbe directory vuote al loro
# posto, e i container fallirebbero con errori che non spiegano la causa.
touch "$BUNDLE/backup/rclone.conf"
touch "$BUNDLE/nginx/certs/.gitkeep"

# ── 4. Congelamento delle immagini ───────────────────────────────────────────
if [ "$PACCHETTO" = "minimo" ]; then
    echo "Variante minima: nessuna immagine inclusa, verranno scaricate da $REGISTRY"
else
    titolo "Esportazione immagini (docker save)"
    mkdir -p "$BUNDLE/images"

    # Un solo save per tutte: i layer condivisi (python:3.12-slim fra backend e
    # backup, alpine fra nginx e frontend) finiscono nell'archivio una volta sola.
    docker save "${IMMAGINI[@]}" | gzip -1 > "$BUNDLE/images/vinomanager-$VERSIONE-images.tar.gz"
fi

# ── 5. Manifesto: cosa c'è esattamente dentro ────────────────────────────────
{
    echo "VinoManager $VERSIONE"
    echo "Costruito il $(date -u '+%Y-%m-%d %H:%M UTC') su $(uname -m)"
    echo "Sorgente: commit $(git -C "$PROGETTO" rev-parse --short HEAD 2>/dev/null || echo 'n/d')"
    if [ -n "$REGISTRY" ]; then echo "Pubblicato anche su: $REGISTRY"; fi
    echo
    if [ "$PACCHETTO" = "minimo" ]; then
        echo "Variante: INSTALLER (le immagini si scaricano dal registry)"
    else
        echo "Variante: COMPLETA (le immagini sono in images/, nessuna rete necessaria)"
    fi
    echo
    echo "Immagini (ID = contenuto esatto, verificabile con 'docker images'):"
    for img in "${IMMAGINI[@]}"; do
        printf '  %-40s %s\n' "$img" "$(docker image inspect --format '{{.Id}}' "$img")"
    done
} > "$BUNDLE/MANIFESTO.txt"

# ── 6. Archivio finale ───────────────────────────────────────────────────────
titolo "Archivio finale"

NOME=$(basename "$BUNDLE")
tar -czf "$DESTINAZIONE/$NOME.tar.gz" -C "$DESTINAZIONE" "$NOME"

verde "Cartella pronta:  $BUNDLE"
verde "Archivio pronto:  $DESTINAZIONE/$NOME.tar.gz ($(du -h "$DESTINAZIONE/$NOME.tar.gz" | cut -f1))"
echo
echo "Per provarlo:"
echo "    cd $BUNDLE && ./install.sh"
