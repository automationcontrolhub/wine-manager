# VinoManager — installazione

Questo pacchetto contiene l'applicazione già compilata. Non servono i sorgenti,
non serve connessione a internet, non c'è niente da compilare.

**Serve solo Docker.**

---

## Installazione

```bash
cp .env.example .env
nano .env          # compila SECRET_KEY e POSTGRES_PASSWORD
./install.sh
```

`install.sh` carica le immagini, avvia i servizi e aspetta che l'applicazione
risponda. Al termine stampa l'indirizzo, di norma <http://localhost:8090>.

All'apertura l'applicazione chiede username e password: utente `admin`,
password `admin`. **Cambiala subito** da `/admin/` → Utenti → admin: sono le
stesse credenziali, quindi la nuova password vale anche per il gestionale.

Rilanciare `./install.sh` su un'installazione già avviata è sicuro: aggiorna i
container senza toccare i dati.

---

## Cosa compilare in `.env`

Due valori sono obbligatori e senza di essi l'installazione si ferma:

| Variabile | Cosa metterci |
|---|---|
| `SECRET_KEY` | Una stringa casuale, **diversa per ogni installazione**. Il comando per generarla è nel file stesso. |
| `POSTGRES_PASSWORD` | Una password lunga (20+ caratteri). Viene usata solo fra i container. |

Se cambi porta, `CSRF_TRUSTED_ORIGINS` deve seguirla: deve combaciare esattamente
con quello che compare nella barra degli indirizzi del browser, porta inclusa.
Altrimenti il login funziona ma i salvataggi vengono rifiutati.

---

## Comandi utili

```bash
docker compose ps                     # stato dei servizi
docker compose logs -f backend        # log del backend
docker compose restart backend        # riavvia un servizio
docker compose down                   # ferma tutto (i dati restano)
docker compose up -d                  # riavvia
```

I dati vivono in volumi Docker (`postgres_data`, `backup_data`), non nella
cartella. `docker compose down` non li cancella — `docker compose down -v` sì,
e senza chiedere conferma.

---

## Backup

Ogni notte alle 02:00 il servizio `backup` esegue un dump del database,
compresso in `.sql.gz` nel volume `backup_data`.

L'upload su Google Drive e la mail di notifica sono **opzionali**: senza
`GMAIL_USER` / `BACKUP_EMAIL` in `.env` restano solo i dump locali. Per
attivarli serve autorizzare rclone sul proprio Drive — procedura in `BACKUP.md`
del progetto.

Backup manuale, subito:

```bash
docker compose exec backup python /backup/backup.py
```

Ripristino:

```bash
docker compose cp backup:/backups/winery_AAAAMMGG_HHMMSS.sql.gz .
gunzip winery_AAAAMMGG_HHMMSS.sql.gz
docker compose exec -T db psql -U <POSTGRES_USER> -d <POSTGRES_DB> \
    < winery_AAAAMMGG_HHMMSS.sql
```

> Provalo almeno una volta. Un backup mai ripristinato è un'ipotesi, non un
> backup.

---

## Spostare l'installazione su un'altra macchina

Copia la cartella e il contenuto del database:

```bash
# Sulla macchina di partenza
docker compose exec -T db pg_dump -U <POSTGRES_USER> <POSTGRES_DB> | gzip > dati.sql.gz

# Sulla macchina di destinazione, dopo ./install.sh
gunzip -c dati.sql.gz | docker compose exec -T db psql -U <POSTGRES_USER> -d <POSTGRES_DB>
```

Le immagini sono compilate per **x86_64**. Non funzionano su Mac con Apple
Silicon né su server ARM.

---

## Se qualcosa non va

**"port is already allocated"** — la porta 8090 è occupata da altro. Cambia
`HTTP_PORT` in `.env` (insieme a `CSRF_TRUSTED_ORIGINS`) e rilancia.

**502 Bad Gateway** — il backend sta ancora partendo. Al primo avvio crea il
database e può volerci un minuto. Se persiste: `docker compose logs backend --tail=50`.

**La pagina si apre ma i salvataggi falliscono** — quasi sempre
`CSRF_TRUSTED_ORIGINS` non combacia con l'indirizzo usato nel browser.

**"Docker daemon not running"** — avvia Docker Desktop, oppure su Linux:
`sudo systemctl start docker`.

Il file `MANIFESTO.txt` elenca versione, data di build e l'identificativo esatto
di ogni immagine inclusa: serve per sapere con certezza cosa sta girando.
