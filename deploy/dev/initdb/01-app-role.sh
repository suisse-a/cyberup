#!/bin/sh
# Exécuté une seule fois, à la création du volume PostgreSQL de développement.
# Crée le compte applicatif `cyberup_app` :
#   - ni superutilisateur ni propriétaire des tables ;
#   - NOBYPASSRLS : il ne peut pas contourner le Row-Level Security.
# Ses droits sur les tables sont posés par la migration core/0001 (versionnée),
# pour être identiques en dev, en test, en CI et en prod.
#
# NB : en dev, le propriétaire (POSTGRES_USER) est superutilisateur, à cause de
# l'image Docker. En production, il ne doit PAS l'être (voir deploy/).
set -eu

psql -v ON_ERROR_STOP=1 \
     -v app_password="$POSTGRES_APP_PASSWORD" \
     -v dbname="$POSTGRES_DB" \
     --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'EOSQL'
CREATE ROLE cyberup_app LOGIN PASSWORD :'app_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
GRANT CONNECT ON DATABASE :"dbname" TO cyberup_app;
EOSQL
