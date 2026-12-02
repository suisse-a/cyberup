#!/bin/sh
# Déploie une version taguée de CyberUp sur la machine courante (VPS ou poste du pilote).
#
# Usage : ./scripts/deploy.sh v0.2.0
#
# Étapes : construction de l'image depuis le tag Git → sauvegarde → migrations
# (compte propriétaire) → redémarrage → vérification de santé.
# Au moindre échec, le script s'arrête : l'ancienne version reste en place
# tant que l'étape de redémarrage n'est pas atteinte.
set -eu

VERSION="${1:?Usage : $0 <tag, ex. v0.2.0>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROD="$ROOT/deploy/prod"
COMPOSE="docker compose --project-directory $PROD -f $PROD/compose.yaml --env-file $PROD/.env"

[ -f "$PROD/.env" ] || { echo "deploy/prod/.env manquant (voir .env.example)"; exit 1; }

echo "==> 1/6 Vérification du tag $VERSION"
git -C "$ROOT" fetch --tags --quiet
git -C "$ROOT" rev-parse --verify --quiet "refs/tags/$VERSION" >/dev/null \
  || { echo "Tag $VERSION introuvable"; exit 1; }

echo "==> 2/6 Construction de l'image cyberup:$VERSION"
WORKTREE="$(mktemp -d)"
trap 'git -C "$ROOT" worktree remove --force "$WORKTREE" 2>/dev/null || true' EXIT
git -C "$ROOT" worktree add --detach --quiet "$WORKTREE" "$VERSION"
docker build --pull -t "cyberup:$VERSION" "$WORKTREE"

echo "==> 3/6 Sauvegarde avant mise à jour"
if $COMPOSE ps --status running db | grep -q db; then
  "$ROOT/scripts/sauvegarde.sh"
else
  echo "    Base pas encore démarrée (premier déploiement) : pas de sauvegarde."
fi

echo "==> 4/6 Migrations (compte propriétaire)"
export CYBERUP_VERSION="$VERSION"
$COMPOSE up -d db
$COMPOSE run --rm --no-deps app python manage.py migrate --database=owner --noinput
$COMPOSE run --rm --no-deps app python manage.py check --deploy --fail-level ERROR

echo "==> 5/6 Redémarrage"
sed -i.bak "s/^CYBERUP_VERSION=.*/CYBERUP_VERSION=$VERSION/" "$PROD/.env" && rm -f "$PROD/.env.bak"
$COMPOSE up -d --remove-orphans

echo "==> 6/6 Santé"
for _ in $(seq 1 30); do
  if $COMPOSE exec -T app python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/sante/', timeout=3).status == 200 else 1)" 2>/dev/null; then
    echo "CyberUp $VERSION est en ligne."
    exit 0
  fi
  sleep 2
done
echo "ÉCHEC : la sonde de santé ne répond pas. Voir : $COMPOSE logs app"
echo "Retour arrière : ./scripts/deploy.sh <tag précédent> (la sauvegarde est dans BACKUP_DIR)."
exit 1
