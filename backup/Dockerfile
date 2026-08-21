FROM python:3.12-slim

# pg_dump, cron e rclone (upload su Drive).
# rclone arriva dai repository Debian: nessun download esterno a build time,
# versione fissata dall'immagine base — resta riproducibile nel tempo.
RUN apt-get update && apt-get install -y --no-install-recommends \
    postgresql-client \
    cron \
    rclone \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /backup

COPY backup.py drive.py /backup/
COPY crontab /etc/cron.d/winery-backup

# Permessi corretti per cron
RUN chmod 0644 /etc/cron.d/winery-backup \
    && crontab /etc/cron.d/winery-backup \
    && touch /var/log/backup.log

# cron non eredita l'ambiente del container: le variabili vanno esportate
# esplicitamente, altrimenti il backup notturno partirebbe senza configurazione.
CMD ["sh", "-c", "printenv | grep -E '^(DB_|GMAIL_|BACKUP_|DRIVE_)' > /etc/environment && cron && tail -f /var/log/backup.log"]
