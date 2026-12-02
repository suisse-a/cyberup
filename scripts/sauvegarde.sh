#!/bin/sh
# Sauvegarde chiffrée de CyberUp : base PostgreSQL + fichiers (preuves, rapports).
#
# À lancer chaque nuit par cron (voir docs/exploitation.md) et avant chaque déploiement.
# Chiffrement avec age (clé PUBLIQUE sur la machine, clé PRIVÉE hors de la machine).
# Copie optionnelle chez un second fournisseur français via rclone (BACKUP_REMOTE).
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROD="$ROOT/deploy/prod"
COMPOSE="docker compose --project-directory $PROD -f $PROD/compose.yaml --env-file $PROD/.env"
# Lecture sûre de deploy/prod/.env (sans l'exécuter comme un script shell).
envget() { grep -E "^$1=" "$PROD/.env" | tail -1 | cut -d= -f2- | sed 's/[[:space:]]*#.*$//'; }
BACKUP_DIR="$(envget BACKUP_DIR)"
BACKUP_AGE_RECIPIENT="$(envget BACKUP_AGE_RECIPIENT)"
BACKUP_REMOTE="$(envget BACKUP_REMOTE)"
BACKUP_RETENTION_DAYS="$(envget BACKUP_RETENTION_DAYS)"
POSTGRES_DB="$(envget POSTGRES_DB)"

: "${BACKUP_DIR:?BACKUP_DIR à définir}"
: "${BACKUP_AGE_RECIPIENT:?BACKUP_AGE_RECIPIENT à définir (clé publique age)}"
command -v age >/dev/null || { echo "age n'est pas installé (apt install age)"; exit 1; }

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
umask 077
mkdir -p "$BACKUP_DIR"

echo "Base de données..."
$COMPOSE exec -T db pg_dump -U postgres -d "${POSTGRES_DB:-cyberup}" --format=custom --no-owner \
  | age -r "$BACKUP_AGE_RECIPIENT" > "$BACKUP_DIR/cyberup-db-$STAMP.dump.age"

echo "Fichiers (preuves, rapports)..."
$COMPOSE run --rm --no-deps -T --entrypoint tar app -C /app/media -cf - . \
  | age -r "$BACKUP_AGE_RECIPIENT" > "$BACKUP_DIR/cyberup-media-$STAMP.tar.age"

# Empreintes, pour vérifier l'intégrité avant une restauration.
( cd "$BACKUP_DIR" && sha256sum "cyberup-db-$STAMP.dump.age" "cyberup-media-$STAMP.tar.age" \
  > "cyberup-$STAMP.sha256" )

if [ -n "${BACKUP_REMOTE:-}" ]; then
  echo "Copie hors site vers $BACKUP_REMOTE..."
  rclone copy "$BACKUP_DIR" "$BACKUP_REMOTE" --include "cyberup-*$STAMP*"
fi

echo "Purge des sauvegardes locales de plus de ${BACKUP_RETENTION_DAYS:-35} jours..."
find "$BACKUP_DIR" -name 'cyberup-*' -type f -mtime +"${BACKUP_RETENTION_DAYS:-35}" -delete

echo "Sauvegarde $STAMP terminée."
