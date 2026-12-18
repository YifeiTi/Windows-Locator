#!/usr/bin/env bash
# Prepares a fresh Ubuntu 24.04 container that has no Docker (cloud agents, Codex setup script).
# Installs tools and dependencies, then starts a local PostgreSQL 16 if no database is reachable.
# Safe to run again, for example when a restarted container has lost its running Postgres.
# On your own computer, use Docker Desktop and `make setup` instead.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

UV_VERSION=0.10.10
NODE_MAJOR=24

if [ "$(id -u)" -eq 0 ]; then
  as_root() { "$@"; }
  as_postgres() { runuser -u postgres -- "$@"; }
else
  as_root() { sudo "$@"; }
  as_postgres() { sudo -u postgres "$@"; }
fi

apt_updated=false
apt_install() {
  if [ "$apt_updated" = false ]; then
    as_root apt-get update -q
    apt_updated=true
  fi
  as_root env DEBIAN_FRONTEND=noninteractive apt-get install -yq --no-install-recommends "$@"
}

# --- Tools ---------------------------------------------------------------------------------
missing=()
for tool in curl make tar xz; do
  command -v "$tool" >/dev/null || missing+=("${tool/#xz/xz-utils}")
done
[ -e /etc/ssl/certs/ca-certificates.crt ] || missing+=(ca-certificates)
[ ${#missing[@]} -eq 0 ] || apt_install "${missing[@]}"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

# /usr/local/bin is on PATH already, so `make` finds these right after the script ends.
if ! command -v uv >/dev/null; then
  curl -fsSL "https://astral.sh/uv/$UV_VERSION/install.sh" -o "$tmp/uv.sh"
  as_root env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh "$tmp/uv.sh"
fi

node_major=$(node --version 2>/dev/null | sed -E 's/^v([0-9]+).*/\1/' || true)
if [ "${node_major:-0}" -lt "$NODE_MAJOR" ]; then
  case "$(uname -m)" in
    x86_64) arch=x64 ;;
    aarch64 | arm64) arch=arm64 ;;
    *) echo "Unsupported CPU: $(uname -m)" >&2; exit 1 ;;
  esac
  base="https://nodejs.org/dist/latest-v$NODE_MAJOR.x"
  curl -fsSL "$base/SHASUMS256.txt" -o "$tmp/sums"
  grep -E "linux-$arch\.tar\.xz$" "$tmp/sums" >"$tmp/sum"
  file=$(awk '{print $2}' "$tmp/sum")
  curl -fsSL "$base/$file" -o "$tmp/$file"
  (cd "$tmp" && sha256sum -c sum)
  as_root tar -xJf "$tmp/$file" -C /usr/local --strip-components=1 --no-same-owner
  hash -r
fi

# --- Python and Node packages --------------------------------------------------------------
make setup

# --- Database ------------------------------------------------------------------------------
# Same lookup as the app: the environment first, then .env, then the default.
env_value() {
  local value=${!1:-}
  if [ -z "$value" ] && [ -f .env ]; then
    value=$(sed -nE "s/^$1=[\"']?([^\"'#[:space:]]*).*/\1/p" .env | tail -n 1)
  fi
  echo "$value"
}

port=$(env_value DB_PORT)
port=${port:-5432}

if [ -n "$(env_value DATABASE_URL)$(env_value TEST_DATABASE_URL)" ]; then
  echo "Using the Postgres from DATABASE_URL / TEST_DATABASE_URL."
elif (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
  echo "Postgres is already running on port $port."
else
  [ -x /usr/lib/postgresql/16/bin/postgres ] || apt_install postgresql-16
  as_root pg_conftool 16 main set port "$port"
  as_root pg_ctlcluster 16 main start
  # Development-only credentials, the same as in docker-compose.yml.
  as_postgres psql -p "$port" -v ON_ERROR_STOP=1 -q <<'SQL'
SELECT 'CREATE ROLE window_locator LOGIN CREATEDB PASSWORD ''window_locator'''
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'window_locator') \gexec
SQL
fi

make db
echo "Ready. Run: make test"
