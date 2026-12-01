#!/bin/bash
# The restore drill of the conversation store (step C, sub-step C11). Run from the root of the repository,
# with the Cassandra node of the compose file up:
#
#   bash infra/cassandra/restore-drill.sh          # 200 invented conversations
#   bash infra/cassandra/restore-drill.sh 1000
#
# What it does, in a keyspace of its own (`feeltriva_drill`) that it makes and removes:
#   1. writes invented conversations through the service's own store;
#   2. says how much room they take on the node;
#   3. copies the keyspace with `backup.sh` (kept one day);
#   4. loses the conversations (empties the tables) and checks that they are really gone;
#   5. brings the copy back with `restore.sh`;
#   6. reads every conversation again through the store and compares it with what was written;
#   7. removes the copy, the keyspace and its role.
# It ends with an error at the first step that does not do what it should. The conversation keyspace of the
# service is not touched.
set -euo pipefail

count="${1:-200}"
keyspace="feeltriva_drill"
state="$(mktemp)"
trap 'rm -f "$state"' EXIT

node() { docker compose -f infra/docker-compose.yml exec -T cassandra "$@"; }
drill() { uv run python -m feeltriva_api.conversation_drill "$@"; }

echo "1. writing $count invented conversations"
drill write --count "$count" --state "$state"
node nodetool flush -- "$keyspace"

echo "2. the room they take on the node (table 'session')"
node nodetool tablestats -- "$keyspace.session" \
  | grep -E "Space used \(live\)|Number of partitions \(estimate\)|Compacted partition (mean|maximum) bytes|SSTable Compression Ratio" \
  | sed 's/^[[:space:]]*/   /'

echo "3. the copy"
tag="$(node bash -s -- "$keyspace" 1 < infra/cassandra/backup.sh)"
echo "   $tag"
node nodetool listsnapshots | awk -v tag="$tag" '$1 == tag {print "   " $3 ": ends " $NF}'

echo "4. the loss"
drill lose --state "$state"
if drill check --state "$state"; then
  echo "the drill is void: nothing was lost" >&2
  exit 1
fi

echo "5. bringing the copy back"
node bash -s -- "$keyspace" "$tag" < infra/cassandra/restore.sh | sed 's/^/   /'

echo "6. every conversation read again and compared"
drill check --state "$state"

echo "7. tidying"
node nodetool clearsnapshot -t "$tag" -- "$keyspace" >/dev/null
drill clean
echo "the drill passed"
