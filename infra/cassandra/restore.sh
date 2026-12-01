#!/bin/bash
# Bring the tables of the conversation keyspace back from a copy made by `backup.sh` (C11).
#
# Run inside the Cassandra container:
#
#   docker compose -f infra/docker-compose.yml exec -T cassandra bash -s -- feeltriva_conversations feeltriva-20261201T101500Z < infra/cassandra/restore.sh
#
# Arguments: the keyspace and the name of the copy.
#
# The tables must exist (the set-up command makes them). What the copy holds is added to what the tables
# hold: nothing is removed first, and a row that is in both is the newer of the two. After a loss this is
# what is wanted. To go back to an earlier state instead, the tables are emptied first, by whoever decides
# that; this script never empties anything.
#
# A row comes back with the end it had: a conversation that was 20 days old when the copy was made is still
# removed 30 days after its start. A copy cannot bring back what has run out of its 30 days.
set -euo pipefail

keyspace="${1:?the keyspace is needed}"
tag="${2:?the name of the copy is needed}"
data="${CASSANDRA_DATA:-/var/lib/cassandra/data}"

case "$keyspace" in *[!a-z0-9_]*|"") echo "feeltriva: not a keyspace name: $keyspace" >&2; exit 2 ;; esac
case "$tag" in *[!A-Za-z0-9_-]*|"") echo "feeltriva: not the name of a copy: $tag" >&2; exit 2 ;; esac

found=0
for snapshot in "$data/$keyspace"/*/snapshots/"$tag"; do
  [ -d "$snapshot" ] || continue
  table_dir="$(dirname "$(dirname "$snapshot")")"
  table="$(basename "$table_dir")"
  table="${table%-*}"
  if ! ls "$snapshot"/*-Data.db >/dev/null 2>&1; then
    echo "$table: the copy holds no rows"
    found=$((found + 1))
    continue
  fi
  # The node reads the files where they are and copies them in; the copy itself stays as it was.
  nodetool import --copy-data -- "$keyspace" "$table" "$snapshot" >/dev/null
  echo "$table: brought back"
  found=$((found + 1))
done

if [ "$found" -eq 0 ]; then
  echo "feeltriva: no copy named $tag for the keyspace $keyspace on this node" >&2
  exit 1
fi
