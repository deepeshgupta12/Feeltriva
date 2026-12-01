# Running the conversation store (Cassandra) — sub-step C11

What has to be true of the Cassandra side for conversations to be safe, what this repository
sets and checks itself, and what is left to whoever hosts it. The design is in
`CASSANDRA_CONVERSATION_STORE.md`; decisions E118, E123, E124, E126.

Everything here was run on the development node (one node, Cassandra 5.0.9, in Docker on a
laptop) unless it says otherwise. Nothing was measured on a cluster: there is none yet.

## 1. How many copies, and who has to answer

| | Development and test | Anywhere else |
|---|---|---|
| Copies of a conversation | One, on one node (`SimpleStrategy`, 1) | The keyspace names its datacentres and the copies each keeps: `{'class': 'NetworkTopologyStrategy', '<dc>': 3}`. The service does not start with anything else (`settings.py`, tested) |
| A read or a plain write | Most copies in the local datacentre have to answer (`LOCAL_QUORUM`) | The same: with three copies, two |
| A change of a conversation | Decided among the copies of the local datacentre (`LOCAL_SERIAL`) | The same |

Set in `conversation_schema.cluster()`; a test reads the two levels. With three copies one node can be
away and conversations are still read and changed; with two away they are not, and the service says so
on `/readyz`.

`CASSANDRA_REPLICATION` is used when the keyspace is made. Changing it later is a statement of its own
(`ALTER KEYSPACE`), followed by a repair, and is not done by the set-up command.

## 2. Clocks

Every write to a conversation is conditional and stamped by the node (BUG-042, E123). On one node that
is one clock. On several, the nodes' clocks have to be kept in step (NTP or the host's equivalent):
two nodes whose clocks differ by more than the time between two writes can order them wrongly. This
repository cannot set a host's clock; it is a condition of hosting (M6.4).

## 3. Repair

Not needed on one node. On several: a repair of the conversation keyspace at least once within the time
the node keeps the marker of a removed row (`gc_grace_seconds`, 10 days, unchanged), so that a row
deleted on two nodes does not come back from a third that missed the deletion. Weekly is the usual
choice. Not set up: there is no cluster.

## 4. Copies (backup) and bringing them back

```bash
docker compose -f infra/docker-compose.yml exec -T cassandra bash -s -- feeltriva_conversations 7 < infra/cassandra/backup.sh
docker compose -f infra/docker-compose.yml exec -T cassandra bash -s -- feeltriva_conversations <name of the copy> < infra/cassandra/restore.sh
```

- `backup.sh <keyspace> <days>` copies the keyspace's files as they are at that moment and prints the
  copy's name. The copy is kept for the days given, 1 to 30, and the node removes it by itself. More
  than 30 is refused: a conversation is deleted after 30 days and a copy must not outlast it (E33).
- `restore.sh <keyspace> <name>` adds what the copy holds to the tables. It empties nothing. A row comes
  back with the end it had, so a copy cannot bring back what has run out of its 30 days.
- The node also copies, by itself, every table that is dropped or emptied; those copies end after 30
  days (C8, `start.sh`).
- A copy is on the node's own disk. It protects against a mistake (a table emptied, rows removed by a
  fault of the service), not against the loss of the disk. Moving copies to another machine is the
  hosting's matter (M6.4); wherever they go, the 30 days go with them.
- What a copy holds is what the node holds: ciphertext. Bringing it back is of use only with the
  service's key (`SESSION_ENCRYPTION_KEY`), which is kept elsewhere and has to be backed up on its own.

### The restore drill

```bash
bash infra/cassandra/restore-drill.sh        # 200 invented conversations; about a minute
```

It writes invented conversations through the service's own store into a keyspace of its own, copies
it, empties the tables, checks that the conversations are gone, brings the copy back, reads every
conversation again and compares it with what was written, and removes everything it made. It ends with
an error at the first step that does not do what it should. CI runs it with 20 conversations on every
push.

Run of 2026-12-01 on the development node:

| Step | Result |
|---|---|
| Written | 200 invented conversations (a text, two details found and then confirmed, an answer, an assessment, four kept answers) |
| Copy | made, ending one day later on all four tables |
| After the loss | 0 of 200 there |
| After bringing back | 200 of 200 there and the same; 50 of 50 in their owners' lists |

## 5. Room

From the same run, after the node wrote its files (`nodetool flush`, then `tablestats`):

| Measured | Value |
|---|---|
| The `session` table for 200 conversations | 2,489,672 bytes |
| Per conversation | about 12.4 KB on disk; 14.2 KB as the node counts a partition |
| Compression | 0.975: almost none, because what is stored is ciphertext |

So 1,000 conversations a day kept 30 days are about 30,000 conversations and about 375 MB per copy,
before the node's own overhead while it tidies its files (allow twice that) and before copies. The
conversations of the drill are small; a long conversation grows mostly by its kept answers, each about
as large as the conversation is when it is returned. This is one measurement on invented conversations,
not a forecast of real use (M6.5 measures under load).

## 6. What to watch

- `/readyz` of the service: 503 with `"conversations": "down"` when the node cannot be reached.
- Once a day the service logs how its conditional writes went since it started: `applied`, `refused`
  (two requests at once for one conversation, or a retry key that was held: ordinary) and `unanswered`
  (the node did not answer in time and the outcome was read back). `unanswered` should be near zero; a
  rising share says the node is overloaded or far away. Numbers only, no content.
- On the node: disk use, pending compactions, and `nodetool listsnapshots` (every copy has an end).

There is no metrics endpoint and no dashboard. Latency under load is not measured (M6.5).

## 7. Not done

- More than one node; encryption between the service and the node, and between nodes; passwords that
  are not the development ones (M0.10, M6.4). The service refuses the development passwords outside
  development and test (C2).
- Copies kept off the node, and a restore onto a new node.
- Repair on a schedule, and the clocks of several nodes (sections 2 and 3).
- The application's role can empty a table (`TRUNCATE` comes with `MODIFY` in Cassandra). No statement
  of the service does. The node's own copy of an emptied table ends after 30 days.
- `nodetool` inside the container needs no password (the image allows it from inside the container
  only). Whoever can enter the container can run it.
