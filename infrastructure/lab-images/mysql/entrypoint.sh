#!/usr/bin/env bash
set -euo pipefail

init_and_start_mysql() {
  DATA_DIR="/home/coder/workspace/mysql-data"
  mkdir -p "${DATA_DIR}"

  if [ ! -f "${DATA_DIR}/mysql.ibd" ]; then
    rm -rf "${DATA_DIR:?}/"*
    mysqld --initialize-insecure \
      --datadir="${DATA_DIR}" \
      --user=coder \
      --log-error=/tmp/mysql-error.log
  fi

  mysqld \
    --datadir="${DATA_DIR}" \
    --user=coder \
    --socket=/tmp/mysqld.sock \
    --port=3306 \
    --pid-file=/tmp/mysqld.pid \
    --log-error=/tmp/mysql-error.log &

  for _ in $(seq 1 60); do
    if mysqladmin --socket=/tmp/mysqld.sock ping --silent >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done

  DB_NAME="${MYSQL_DATABASE:-labdb}"
  DB_USER="${MYSQL_USER:-labstudent}"
  DB_PASS="${MYSQL_PASSWORD:-labstudent_pass}"

  mysql --socket=/tmp/mysqld.sock -u root <<EOSQL
CREATE DATABASE IF NOT EXISTS \`${DB_NAME}\`;
CREATE USER IF NOT EXISTS '${DB_USER}'@'localhost' IDENTIFIED BY '${DB_PASS}';
GRANT ALL PRIVILEGES ON \`${DB_NAME}\`.* TO '${DB_USER}'@'localhost';
FLUSH PRIVILEGES;
EOSQL

  cat > /home/coder/.my.cnf <<EOCNF
[client]
user=${DB_USER}
password=${DB_PASS}
socket=/tmp/mysqld.sock

[mysql]
database=${DB_NAME}
EOCNF
  chmod 600 /home/coder/.my.cnf
}

init_and_start_mysql >/tmp/mysql-init.log 2>&1 &

exec /usr/bin/entrypoint.sh --bind-addr 0.0.0.0:8080 --auth password /home/coder/workspace
