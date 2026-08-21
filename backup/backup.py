#!/usr/bin/env python3
"""
backup.py — Dump PostgreSQL → upload su Google Drive → email di notifica.

Il dump NON viaggia più come allegato: finisce su Google Drive, e la mail resta
solo per dire com'è andata. Il motivo principale non è il limite di 25 MB degli
allegati Gmail (lontano: oggi il dump compresso sta in poche centinaia di KB),
ma il fatto che una notifica esplicita segnala anche i FALLIMENTI. Con
l'allegato, un backup fallito si manifestava come una mail che non arrivava —
il segnale più facile da non notare.

L'upload usa rclone (vedi drive.py), configurato in backup/rclone.conf.

Variabili d'ambiente richieste:
  DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
  GMAIL_USER     → mittente Gmail
  GMAIL_PASSWORD → App Password Gmail (non la password dell'account)
  BACKUP_EMAIL   → destinatario della notifica

Opzionali:
  DRIVE_REMOTE     → nome del remote rclone (default "drive")
  DRIVE_FOLDER     → cartella dentro il Drive (default: radice)
  BACKUP_KEEP_DAYS → giorni di retention, sia in locale che su Drive (default 7)
"""
import os
import sys
import gzip
import shutil
import smtplib
import logging
import subprocess
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from pathlib import Path
from time import monotonic

import drive

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
)
log = logging.getLogger('backup')

# ── Configurazione ────────────────────────────────────────────────────────

BACKUP_DIR = Path(os.environ.get('BACKUP_DIR', '/backups'))
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# Tutte le variabili si leggono con .get(), mai con os.environ[...]: una chiave
# mancante solleverebbe KeyError QUI, a livello di modulo, cioè prima del try
# di main() — e il backup morirebbe senza inviare la mail di allarme, che è
# proprio il fallimento silenzioso che questo script serve a evitare.
# La validazione sta in verifica_configurazione(), dentro il try.
DB_HOST     = os.environ.get('DB_HOST', 'db')
DB_PORT     = os.environ.get('DB_PORT', '5432')
DB_NAME     = os.environ.get('DB_NAME', '')
DB_USER     = os.environ.get('DB_USER', '')
DB_PASSWORD = os.environ.get('DB_PASSWORD', '')

DRIVE_REMOTE = os.environ.get('DRIVE_REMOTE', 'drive')
DRIVE_FOLDER = os.environ.get('DRIVE_FOLDER', '')

GMAIL_USER     = os.environ.get('GMAIL_USER', '')
GMAIL_PASSWORD = os.environ.get('GMAIL_PASSWORD', '')   # App Password
BACKUP_EMAIL   = os.environ.get('BACKUP_EMAIL') or GMAIL_USER
KEEP_DAYS      = int(os.environ.get('BACKUP_KEEP_DAYS', '7'))


def verifica_configurazione():
    """
    Controlla che tutte le variabili necessarie siano valorizzate.

    Chiamata dentro il try di main(), così una configurazione incompleta
    produce una mail di allarme leggibile invece di un KeyError muto.
    """
    mancanti = [
        nome for nome, valore in [
            ('DB_NAME', DB_NAME),
            ('DB_USER', DB_USER),
            ('DB_PASSWORD', DB_PASSWORD),
            ('GMAIL_USER', GMAIL_USER),
            ('GMAIL_PASSWORD', GMAIL_PASSWORD),
        ] if not valore
    ]
    if mancanti:
        raise RuntimeError(
            'Variabili d\'ambiente mancanti o vuote in .env.prod: '
            + ', '.join(mancanti)
            + '. Vedi BACKUP.md per la procedura di configurazione.'
        )

    config = Path(drive.CONFIG_PATH)
    if config.is_dir():
        # Se backup/rclone.conf non esiste sull'host, Docker soddisfa il bind
        # mount creando una DIRECTORY con quel nome. Senza questo controllo
        # l'errore che ne segue ("didn't find section in config file") manderebbe
        # a cercare il problema nella configurazione di rclone anziché qui.
        raise RuntimeError(
            f'{drive.CONFIG_PATH} è una directory, non un file: significa che '
            'backup/rclone.conf non esisteva quando il container è partito e '
            'Docker l\'ha creata al suo posto. Ferma lo stack, cancella la '
            'directory backup/rclone.conf, genera la configurazione con '
            '`rclone config` (vedi BACKUP.md) e riavvia.'
        )
    if not config.is_file() or config.stat().st_size == 0:
        raise RuntimeError(
            f'Configurazione rclone assente o vuota ({drive.CONFIG_PATH}). '
            'Va generata una volta sola con `rclone config` — vedi BACKUP.md.'
        )

# ── Dump ──────────────────────────────────────────────────────────────────

def run_dump() -> Path:
    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    raw_path = BACKUP_DIR / f"winery_{ts}.sql"
    gz_path  = BACKUP_DIR / f"winery_{ts}.sql.gz"

    log.info(f"Avvio pg_dump → {raw_path}")
    env = os.environ.copy()
    env['PGPASSWORD'] = DB_PASSWORD

    result = subprocess.run(
        [
            'pg_dump',
            '-h', DB_HOST,
            '-p', DB_PORT,
            '-U', DB_USER,
            '-d', DB_NAME,
            '--no-owner',
            '--no-acl',
            '-f', str(raw_path),
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"pg_dump fallito:\n{result.stderr}")

    log.info(f"Compressione → {gz_path}")
    with open(raw_path, 'rb') as f_in, gzip.open(gz_path, 'wb') as f_out:
        shutil.copyfileobj(f_in, f_out)
    raw_path.unlink()

    size_mb = gz_path.stat().st_size / 1024 / 1024
    log.info(f"Dump creato: {gz_path.name} ({size_mb:.2f} MB)")
    return gz_path

# ── Notifica email ────────────────────────────────────────────────────────

def send_notification(oggetto: str, corpo: str):
    """
    Invia la mail di notifica. Non solleva mai: se la posta non parte, il
    backup può essere comunque riuscito e non ha senso marcarlo come fallito.
    L'errore resta nel log.
    """
    try:
        msg = MIMEText(corpo, 'plain', 'utf-8')
        msg['From']    = GMAIL_USER
        msg['To']      = BACKUP_EMAIL
        msg['Subject'] = oggetto

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(GMAIL_USER, GMAIL_PASSWORD)
            server.send_message(msg)

        log.info(f"Notifica inviata a {BACKUP_EMAIL}")
    except Exception as e:
        log.error(f"Invio notifica fallito: {e}")

# ── Pulizia backup locali ─────────────────────────────────────────────────

def cleanup_old_backups() -> int:
    cutoff = datetime.now() - timedelta(days=KEEP_DAYS)
    rimossi = 0
    for f in BACKUP_DIR.glob('winery_*.sql.gz'):
        ts_str = f.stem.replace('winery_', '').replace('.sql', '')
        try:
            file_dt = datetime.strptime(ts_str, '%Y%m%d_%H%M%S')
            if file_dt < cutoff:
                f.unlink()
                log.info(f"Rimosso backup locale vecchio: {f.name}")
                rimossi += 1
        except ValueError:
            pass
    return rimossi

# ── Main ──────────────────────────────────────────────────────────────────

def main():
    log.info("=== Avvio procedura di backup ===")
    inizio = monotonic()
    gz_path = None
    fase = 'verifica configurazione'   # aggiornata a ogni passo, così la mail
                                       # di allarme dice DOVE si è rotto

    try:
        verifica_configurazione()

        # Il controllo del remote precede il dump di proposito: se il token o la
        # configurazione rclone sono rotti, è inutile produrre un file che poi
        # non si riuscirebbe a caricare.
        fase = 'verifica accesso a Google Drive'
        drive.verifica_remote(DRIVE_REMOTE)

        fase = 'dump del database'
        gz_path = run_dump()

        fase = 'upload su Google Drive'
        percorso_remoto = drive.upload(gz_path, DRIVE_REMOTE, DRIVE_FOLDER)

        fase = 'pulizia backup scaduti'
        rimossi_locali = cleanup_old_backups()
        rimossi_drive = drive.cleanup(DRIVE_REMOTE, DRIVE_FOLDER, KEEP_DAYS)

        durata = monotonic() - inizio
        size_mb = gz_path.stat().st_size / 1024 / 1024

        send_notification(
            f"[VinoManager] Backup OK — {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            (
                f"Backup completato con successo.\n\n"
                f"Data       : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
                f"Database   : {DB_NAME}@{DB_HOST}\n"
                f"File       : {gz_path.name}\n"
                f"Dimensione : {size_mb:.2f} MB\n"
                f"Durata     : {durata:.1f}s\n"
                f"Drive      : {percorso_remoto}\n\n"
                f"Retention {KEEP_DAYS} giorni — rimossi {rimossi_locali} backup "
                f"locali e {rimossi_drive} su Drive.\n\n"
                "Per ripristinare:\n"
                "  gunzip winery_XXXX.sql.gz\n"
                "  psql -U <utente> -d <database> < winery_XXXX.sql\n"
            ),
        )
        log.info(f"=== Backup completato con successo in {durata:.1f}s ===")

    except Exception as e:
        log.error(f"ERRORE durante il backup: {e}", exc_info=True)

        # Il punto della notifica: senza questa mail un backup fallito sarebbe
        # solo una mail che non arriva, e nessuno se ne accorgerebbe.
        send_notification(
            f"[VinoManager] BACKUP FALLITO — {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            (
                f"Il backup automatico NON è andato a buon fine.\n\n"
                f"Data     : {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
                f"Database : {DB_NAME}@{DB_HOST}\n"
                f"Fase     : {fase}\n"
                f"Errore   : {e}\n\n"
                "Controlla i log del container:\n"
                "  docker compose -f docker-compose.prod.yml logs backup\n"
            ),
        )
        sys.exit(1)


if __name__ == '__main__':
    main()
