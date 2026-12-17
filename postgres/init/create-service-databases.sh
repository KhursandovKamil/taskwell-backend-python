#!/usr/bin/env bash
set -euo pipefail

create_service_database() {
    local database=$1
    local owner=$2
    local password=$3

    psql --username "$POSTGRES_USER" --dbname postgres \
        --set ON_ERROR_STOP=1 \
        --set database="$database" \
        --set owner="$owner" \
        --set password="$password" <<'SQL'
CREATE ROLE :"owner" LOGIN PASSWORD :'password';
CREATE DATABASE :"database" OWNER :"owner";
REVOKE CONNECT ON DATABASE :"database" FROM PUBLIC;
SQL
}

create_service_database task_db task_service "$TASK_DB_PASSWORD"
