#!/bin/bash
# Start of the Cassandra container of this repository (step C, owner decision E47).
#
# The image's own start script can set a handful of settings from the environment; whether a login is needed
# is not among them, and the image ships with logins switched off. This script switches on, before Cassandra
# starts:
#   - authentication: every connection needs a role and its password;
#   - authorisation: a role may do only what it was granted;
#   - an end for the snapshots the node takes by itself. It keeps a copy of every table that is dropped or
#     emptied, and by default it keeps that copy for ever. A conversation is deleted after 30 days (owner
#     decision E33), and a copy of it must not outlast that: the node removes these copies after 30 days.
# It then hands over to the image's own start script. If the settings cannot be found in the
# configuration file (a newer image that names them differently), the container does not start: it never
# runs with logins off, or with copies kept for ever, without anyone noticing.
set -euo pipefail

conf="${CASSANDRA_CONF:-/etc/cassandra}/cassandra.yaml"
sed -i \
  -e 's/^authenticator: .*/authenticator: PasswordAuthenticator/' \
  -e 's/^authorizer: .*/authorizer: CassandraAuthorizer/' \
  -e 's/^#* *auto_snapshot_ttl: .*/auto_snapshot_ttl: 30d/' \
  "$conf"

if ! grep -q '^authenticator: PasswordAuthenticator$' "$conf" || ! grep -q '^authorizer: CassandraAuthorizer$' "$conf"; then
  echo "feeltriva: authentication could not be switched on in $conf; not starting" >&2
  exit 1
fi

if ! grep -q '^auto_snapshot_ttl: 30d$' "$conf"; then
  echo "feeltriva: the 30-day end of the node's own snapshots could not be set in $conf; not starting" >&2
  exit 1
fi

exec docker-entrypoint.sh cassandra -f
