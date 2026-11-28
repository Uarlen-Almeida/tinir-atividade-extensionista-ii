#!/bin/sh
# Em todos os modos, o PostgreSQL de verificação usa tmpfs e rede sem acesso externo.
set -eu
cd /opt/tinir/app
case "$#" in
  0) mode=test ;;
  1) mode=restore; test -s "$1" ;;
  *) echo "Uso: $0 [arquivo.dump]" >&2; exit 2 ;;
esac
db_image=$(docker inspect --format '{{.Image}}' "$(docker compose ps -q db)")
db=$(docker run -d --network none --log-driver none \
  --tmpfs /var/lib/postgresql/data:rw,mode=0700 \
  -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=ensaio "$db_image")
trap 'docker rm -f "$db" >/dev/null' EXIT
trap 'exit 1' HUP INT TERM
i=0
until docker exec "$db" pg_isready -q -h 127.0.0.1 -U postgres -d ensaio; do
  i=$((i+1))
  if [ "$i" -ge 60 ]; then echo 'PostgreSQL temporário indisponível' >&2; exit 1; fi
  sleep 1
done
case "$mode" in
  test)
    docker run --rm --network "container:$db" --log-driver none \
      -e DJANGO_DEBUG=1 -e PGHOST=127.0.0.1 -e PGDATABASE=ensaio -e PGUSER=postgres \
      tinir_extensionista-app:latest sh -ec 'python manage.py makemigrations --check --dry-run && python manage.py test'
    ;;
  restore)
    docker exec -i "$db" pg_restore --exit-on-error --single-transaction \
      --no-owner --no-acl -U postgres -d ensaio < "$1" 2>/dev/null || {
      echo 'Falha no ensaio de restauração' >&2; exit 1;
    }
    docker exec "$db" psql -X -v ON_ERROR_STOP=1 -U postgres -d ensaio -c \
      'SELECT (SELECT count(*) FROM django_migrations) AS migracoes, (SELECT count(*) FROM market_service) AS servicos, (SELECT count(*) FROM market_neighborhood) AS bairros, (SELECT count(*) FROM market_user) AS contas;'
    ;;
esac
