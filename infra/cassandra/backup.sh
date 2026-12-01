#!/bin/bash
# A copy of the conversation keyspace on this node (step C, sub-step C11).
#
# Run inside the Cassandra container:
#
#   docker compose -f infra/docker-compose.yml exec -T cassandra bash -s -- feeltriva_conversations 7 < infra/cassandra/backup.sh
#
# Arguments: the keyspace, and for how many days the copy is kept (1 to 30; 7 if left out).
#
# A conversation is deleted after 30 days (owner decision E33), and a copy of it must not outlast that. So
# every copy is taken with an end, the node removes it by itself when the end comes, and this script refuses
# an end later than 30 days. It prints the name of the copy, which `restore.sh` takes.
#
# What the copy is: the files of the keyspace's tables as they are at this moment, on this node's own disk. It
# holds what the node holds: ciphertext, readable only with the service's key. It is not a copy on another
# machine; moving it off the node is the hosting's matter (M6.4), and wherever it goes the 30 days go with it.
set -euo pipefail

keyspace="${1:?the keyspace is needed}"
days="${2:-7}"

case "$keyspace" in *[!a-z0-9_]*|"") echo "feeltriva: not a keyspace name: $keyspace" >&2; exit 2 ;; esac
case "$days" in *[!0-9]*|"") echo "feeltriva: the days must be a number: $days" >&2; exit 2 ;; esac
if [ "$days" -lt 1 ] || [ "$days" -gt 30 ]; then
  echo "feeltriva: a copy is kept for 1 to 30 days, not $days: a conversation is deleted after 30" >&2
  exit 2
fi

tag="feeltriva-$(date -u +%Y%m%dT%H%M%SZ)"
nodetool snapshot --ttl "${days}d" -t "$tag" -- "$keyspace" >/dev/null
# The node lists each copy with the time it ends, as the last of nine columns. A copy that is not listed, or
# is listed without an end, is an error of this script and not a result: it is removed and the script fails.
listed="$(nodetool listsnapshots | awk -v tag="$tag" '$1 == tag')"
if [ -z "$listed" ]; then
  echo "feeltriva: the copy $tag was not made; look at 'nodetool listsnapshots'" >&2
  exit 1
fi
if echo "$listed" | awk 'NF < 9' | grep -q .; then
  echo "feeltriva: the copy $tag has no end; it is removed" >&2
  nodetool clearsnapshot -t "$tag" -- "$keyspace" >/dev/null
  exit 1
fi
echo "$tag"
