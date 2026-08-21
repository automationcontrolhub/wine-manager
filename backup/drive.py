#!/usr/bin/env python3
"""
drive.py — Upload dei backup su Google Drive tramite rclone.

Perché rclone e non le API Google direttamente:

rclone si autentica con la PROPRIA applicazione OAuth, che è già pubblicata e
verificata da Google. Questo evita l'intera trafila lato Google Cloud Console —
creare un progetto, configurare la schermata di consenso, e soprattutto
pubblicare l'app, cosa che oggi Google concede solo se fornisci una home page e
una privacy policy pubbliche.

Il vantaggio decisivo è che il token NON SCADE. Con un'app OAuth propria rimasta
in stato "Testing", Google invalida il refresh token dopo 7 giorni: i backup si
fermerebbero una settimana dopo la messa in produzione.

Il Drive resta quello dell'utente: rclone si limita a fare da client.
La configurazione (con il token) sta in rclone.conf, montato nel container.
"""
import logging
import subprocess
from pathlib import Path

log = logging.getLogger('backup.drive')

CONFIG_PATH = '/config/rclone.conf'


def _rclone(*args: str) -> str:
    """Esegue rclone e ritorna stdout, sollevando un errore leggibile se fallisce."""
    cmd = ['rclone', '--config', CONFIG_PATH, *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        # stderr di rclone è già esplicito ("didn't find section in config file",
        # "couldn't fetch token", ...): si propaga così com'è nella mail di allarme.
        raise RuntimeError(
            f"rclone {' '.join(args)} fallito (codice {res.returncode}):\n"
            f"{res.stderr.strip() or res.stdout.strip()}"
        )
    return res.stdout.strip()


def verifica_remote(remote: str):
    """
    Controlla che il remote esista e che il token sia valido, PRIMA di fare il
    dump. Così una configurazione rotta fallisce subito con un messaggio chiaro,
    invece che dopo aver prodotto un file che non si riesce a caricare.
    """
    _rclone('lsd', f'{remote}:', '--max-depth', '1')


def upload(path: Path, remote: str, cartella: str = '') -> str:
    """
    Carica `path` su Drive e ritorna il percorso remoto.

    `cartella` è un percorso normale dentro il Drive (es. "backup/vinomanager"),
    non un ID: rclone crea i livelli mancanti da solo.
    """
    destinazione = f'{remote}:{cartella}' if cartella else f'{remote}:'

    log.info(f"Upload su Google Drive → {destinazione}")
    _rclone('copy', str(path), destinazione, '--transfers', '1')

    return f'{destinazione}/{path.name}'


def cleanup(remote: str, cartella: str, keep_days: int) -> int:
    """
    Elimina da Drive i backup più vecchi di `keep_days` giorni.

    Senza questa pulizia lo spazio su Drive si esaurirebbe e gli upload
    inizierebbero a fallire mesi dopo, senza un motivo evidente.

    Il filtro `--include` limita l'azione ai file winery_*.sql.gz: anche
    puntando per errore a una cartella che contiene altro, non viene toccato.
    """
    destinazione = f'{remote}:{cartella}' if cartella else f'{remote}:'

    prima = _rclone('lsf', destinazione, '--include', 'winery_*.sql.gz')
    _rclone(
        'delete', destinazione,
        '--include', 'winery_*.sql.gz',
        '--min-age', f'{keep_days}d',
    )
    dopo = _rclone('lsf', destinazione, '--include', 'winery_*.sql.gz')

    n_prima = len([r for r in prima.splitlines() if r])
    n_dopo = len([r for r in dopo.splitlines() if r])
    return max(0, n_prima - n_dopo)
