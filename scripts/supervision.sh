#!/bin/sh
# Supervision minimale de CyberUp, à lancer toutes les 5 minutes par cron.
# Contrôles : disponibilité, espace disque, expiration du certificat, erreurs applicatives.
# Sortie non nulle et e-mail (si ALERT_EMAIL et la commande « mail » existent) en cas d'alerte.
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PROD="$ROOT/deploy/prod"
COMPOSE="docker compose --project-directory $PROD -f $PROD/compose.yaml --env-file $PROD/.env"
# Lecture sûre de deploy/prod/.env (sans l'exécuter comme un script shell).
envget() { grep -E "^$1=" "$PROD/.env" | tail -1 | cut -d= -f2- | sed 's/[[:space:]]*#.*$//'; }
CYBERUP_DOMAIN="$(envget CYBERUP_DOMAIN)"
DISK_ALERT_PERCENT="$(envget DISK_ALERT_PERCENT)"
CERT_ALERT_DAYS="$(envget CERT_ALERT_DAYS)"
BACKUP_DIR="$(envget BACKUP_DIR)"
ALERT_EMAIL="$(envget ALERT_EMAIL)"
DOMAIN="${CYBERUP_DOMAIN:-localhost}"
ALERTS=""
alert() { ALERTS="${ALERTS}- $1
"; }

# 1. Disponibilité, de bout en bout à travers Caddy (HTTPS).
if [ "$DOMAIN" = "localhost" ]; then
  CURL_TLS="--insecure"  # pilote : autorité locale de Caddy
else
  CURL_TLS=""
fi
code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 $CURL_TLS "https://$DOMAIN/sante/")"
[ "$code" = "200" ] || alert "Sonde de santé : HTTP $code sur https://$DOMAIN/sante/"

# 2. Espace disque (partition des volumes Docker).
used="$(df -P /var/lib/docker 2>/dev/null | awk 'NR==2 {gsub("%","",$5); print $5}')"
[ -n "$used" ] && [ "$used" -ge "${DISK_ALERT_PERCENT:-85}" ] && alert "Disque utilisé à ${used} %"

# 3. Expiration du certificat (sauf pilote local).
if [ "$DOMAIN" != "localhost" ]; then
  end="$(echo | openssl s_client -servername "$DOMAIN" -connect "$DOMAIN:443" 2>/dev/null \
    | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)"
  if [ -n "$end" ]; then
    days=$(( ( $(date -d "$end" +%s) - $(date +%s) ) / 86400 ))
    [ "$days" -lt "${CERT_ALERT_DAYS:-14}" ] && alert "Certificat TLS expire dans $days jours"
  else
    alert "Certificat TLS illisible"
  fi
fi

# 4. Erreurs applicatives (HTTP 5xx et traces Python) sur les 10 dernières minutes.
errors="$($COMPOSE logs --since 10m app 2>/dev/null | grep -cE '" 5[0-9]{2} |Traceback' || true)"
[ "${errors:-0}" -gt 0 ] && alert "$errors erreur(s) applicative(s) en 10 min ($COMPOSE logs app)"

# 5. Fraîcheur de la dernière sauvegarde (moins de 26 h).
if [ -n "${BACKUP_DIR:-}" ]; then
  recent="$(find "$BACKUP_DIR" -name 'cyberup-db-*.age' -mmin -1560 2>/dev/null | head -1)"
  [ -n "$recent" ] || alert "Aucune sauvegarde de moins de 26 h dans $BACKUP_DIR"
fi

if [ -n "$ALERTS" ]; then
  printf "CyberUp, alertes sur %s :\n%s" "$(hostname)" "$ALERTS"
  if [ -n "${ALERT_EMAIL:-}" ] && command -v mail >/dev/null; then
    printf "%s" "$ALERTS" | mail -s "[CyberUp] Alerte supervision" "$ALERT_EMAIL"
  fi
  exit 1
fi
exit 0
