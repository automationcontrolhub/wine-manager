# Backup su Google Drive

Il backup gira ogni notte alle 02:00 (vedi `backup/crontab`) e fa tre cose:

1. `pg_dump` del database, compresso in `.sql.gz`
2. upload sul tuo Google Drive
3. email di notifica con l'esito — **sia in caso di successo che di fallimento**

Il dump non viaggia più come allegato. La mail resta come notifica perché un
backup fallito, prima, si manifestava solo come una mail che non arrivava: il
segnale più facile da non notare.

L'upload usa **rclone**, che si autentica con la propria applicazione Google già
pubblicata e verificata. Non serve quindi creare un progetto in Google Cloud
Console, né configurare una schermata di consenso, né fornire home page e
privacy policy pubbliche — che Google pretende per pubblicare un'app OAuth
propria. E il token non scade: un'app OAuth personale lasciata in stato
*"Testing"* perderebbe il refresh token dopo 7 giorni.

Il Drive resta il tuo: rclone fa solo da client.

---

## Configurazione iniziale (una volta sola)

### 1. Autorizzare rclone sul tuo Drive

Costruisci l'immagine e lancia la configurazione interattiva:

```bash
cd wine-manager
docker compose -f docker-compose.prod.yml --env-file .env.prod build backup

docker run --rm -it --network host \
  -v "$(pwd)/backup:/config" \
  wine-manager-backup \
  rclone config --config /config/rclone.conf
```
Rispondi così:

| Domanda | Risposta |
|---|---|
| `e/n/d/r/c/s/q>` | `n` (new remote) |
| `name>` | `drive` |
| `Storage>` | cerca `drive` e scegli **Google Drive** |
| `client_id>` | **lascia vuoto**, premi Invio |
| `client_secret>` | **lascia vuoto**, premi Invio |
| `scope>` | `1` (`drive` — accesso completo) oppure `3` (`drive.file`, vedi nota) |
| `service_account_file>` | lascia vuoto |
| `Edit advanced config?` | `n` |
| `Use auto config?` | **`y`** — vedi nota sotto |
| `Configure this as a Shared Drive?` | `n` |
| `Keep this "drive" remote?` | `y` |
| poi | `q` per uscire |

rclone stampa un link (`http://127.0.0.1:53682/auth?state=...`) ma non riesce ad
aprirlo da solo, perché nel container non c'è un browser: **copialo e aprilo tu**.
Accedi con l'account Google che deve ospitare i backup e concedi l'accesso.

Al termine trovi `backup/rclone.conf`, che contiene il token. È già in
`.gitignore`: vale quanto una password, non condividerlo.

> **Se compare `Remote "drive" already exists`,** un tentativo precedente ha
> lasciato un remote incompleto (con `type` e `scope` ma senza token). Esci con
> `Ctrl-C`, svuota il file e ricomincia:
>
> ```bash
> > backup/rclone.conf
> ```

### 2. Compilare `.env.prod`

Le uniche righe da aggiungere o verificare:

```bash
DRIVE_REMOTE=drive                      # il nome dato al remote al passo 1
DRIVE_FOLDER=backup-vinomanager         # cartella nel Drive (opzionale)

GMAIL_USER=mittente@gmail.com
GMAIL_PASSWORD=xxxx xxxx xxxx xxxx      # App Password, non la password Google
BACKUP_EMAIL=destinatario@gmail.com
BACKUP_KEEP_DAYS=7
```

Senza `DRIVE_FOLDER` i backup finiscono nella radice del Drive. La cartella
viene creata da rclone al primo upload: non serve prepararla.

### 3. Applicare

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build backup
```

---

## Verificare che funzioni

Lancia un backup subito, senza aspettare le 02:00:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod exec backup python /backup/backup.py
```

Deve comparire il file su Drive e arrivare la mail di notifica.

---

## Ripristinare un backup

```bash
# Scarica dal Drive
docker compose -f docker-compose.prod.yml --env-file .env.prod exec backup \
  rclone --config /config/rclone.conf copy \
  drive:backup-vinomanager/winery_20260820_020000.sql.gz /backups/

# Ripristina
gunzip winery_20260820_020000.sql.gz
docker compose -f docker-compose.prod.yml --env-file .env.prod exec -T db \
  psql -U <POSTGRES_USER> -d <POSTGRES_DB> < winery_20260820_020000.sql
```

> Provalo almeno una volta su un database di prova. Un backup mai ripristinato
> è un'ipotesi, non un backup.

---

## Retention

`BACKUP_KEEP_DAYS` (default 7) vale **sia in locale che su Drive**: ogni notte
i dump più vecchi vengono eliminati da entrambi. Senza la pulizia su Drive lo
spazio si esaurirebbe e gli upload inizierebbero a fallire mesi dopo.

La pulizia agisce solo sui file `winery_*.sql.gz`: anche puntando per sbaglio a
una cartella che contiene altro, il resto non viene toccato.