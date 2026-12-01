-- Conversations are kept for 30 days (owner decision E33; C8).
--
-- The store writes every row with the time its conversation has left, counted from the conversation's start.
-- These settings stand behind that: a row that should ever be written without a time is still removed by the
-- node, 30 days after it was written. 2592000 seconds are 30 days.
--
-- Not changed: how long the node keeps the marker of a removed row before it drops the row from its files
-- (`gc_grace_seconds`, 10 days). It matters once there is more than one node (C11).

ALTER TABLE session WITH default_time_to_live = 2592000;

ALTER TABLE session_by_owner WITH default_time_to_live = 2592000;

ALTER TABLE idempotency WITH default_time_to_live = 2592000;
