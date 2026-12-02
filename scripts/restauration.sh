#!/bin/sh
# Restaure une sauvegarde CyberUp (base + fichiers). DESTRUCTIF pour la base cible.
#
# Usage : ./scripts/restauration.sh <horodatage, ex. 20261202T020000Z> <fichier de clé privée age>
#
# Procédure complète et test trimestriel : docs/exploitation.md, section « Restauration ».
set -eu

STAMP="${1:?Usage : $0 <horodatage> <clé privée age>}"
KEY="${2:?Usage : $0 <horodatage> <clé privée age>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROD="$ROOT/deploy/prod"
COMPOSE="docker compose --project-directory $PROD -f $PROD/compose.yaml --env-file $PROD/.env"
# Lecture sûre de deploy/prod/.env (sans l'exécuter comme un script shell).
envget() { grep -E "^$1=" "$PROD/.env" | tail -1 | cut -d= -f2- | sed 's/[[:space:]]*#.*$//'; }
BACKUP_DIR="$(envget BACKUP_DIR)"
POSTGRES_DB="$(envget POSTGRES_DB)"
DB="${POSTGRES_DB:-cyberup}"

cd "$BACKUP_DIR"
echo "Vérification des empreintes..."
sha256sum -c "cyberup-$STAMP.sha256"

printf "La base %s va être REMPLACÉE par la sauvegarde %s. Taper RESTAURER pour continuer : " "$DB" "$STAMP"
read -r answer
[ "$answer" = "RESTAURER" ] || { echo "Abandon."; exit 1; }

echo "Arrêt de l'application..."
$COMPOSE stop app caddy

echo "Restauration de la base..."
$COMPOSE exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS \"$DB\" WITH (FORCE);" \
  -c "CREATE DATABASE \"$DB\" OWNER cyberup_owner;" \
  -c "REVOKE ALL ON DATABASE \"$DB\" FROM PUBLIC;" \
  -c "GRANT CONNECT ON DATABASE \"$DB\" TO cyberup_owner, cyberup_app;"
age -d -i "$KEY" "cyberup-db-$STAMP.dump.age" \
  | $COMPOSE exec -T db pg_restore -U postgres -d "$DB" --role=cyberup_owner --no-owner --exit-on-error

echo "Restauration des fichiers..."
age -d -i "$KEY" "cyberup-media-$STAMP.tar.age" \
  | $COMPOSE run --rm --no-deps -T --entrypoint tar app -C /app/media -xf -

echo "Redémarrage..."
$COMPOSE up -d
echo "Restauration terminée. Vérifier : connexion, un client, une preuve téléchargeable, le journal d'audit."
