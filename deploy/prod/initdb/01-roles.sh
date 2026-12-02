#!/bin/sh
# Exécuté une seule fois, à la création du volume PostgreSQL de production.
#
# POSTGRES_USER (« postgres ») est le superutilisateur de l'image : il ne sert QU'À
# créer les deux comptes ci-dessous, puis n'est plus utilisé par l'application.
#   - cyberup_owner : propriétaire de la base et des tables, NON superutilisateur.
#                     Sert uniquement aux migrations (manage.py migrate --database=owner).
#   - cyberup_app   : compte de l'application, soumis au RLS (NOBYPASSRLS).
set -eu

psql -v ON_ERROR_STOP=1 \
     -v owner_password="$POSTGRES_OWNER_PASSWORD" \
     -v app_password="$POSTGRES_APP_PASSWORD" \
     -v dbname="$POSTGRES_DB" \
     --username "$POSTGRES_USER" --dbname postgres <<'EOSQL'
CREATE ROLE cyberup_owner LOGIN PASSWORD :'owner_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
CREATE ROLE cyberup_app LOGIN PASSWORD :'app_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
ALTER DATABASE :"dbname" OWNER TO cyberup_owner;
REVOKE ALL ON DATABASE :"dbname" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"dbname" TO cyberup_owner, cyberup_app;
\connect :"dbname"
ALTER SCHEMA public OWNER TO cyberup_owner;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
EOSQL
