-- What the store of C4 to C7 needs beside the tables of 0001. Columns are only added.
--
-- Not used by the store, and left as they are: `session.supersedes` (which observation a correction replaces is
-- part of the encrypted record), and in `session_by_owner` everything but the three key columns (the list only
-- says where a caller's conversations are; whether one is kept, and its title, are read from the conversation
-- itself, so that the list can never say something the conversation does not).

-- The version an assessment was last made for. With the version of the conversation it says whether a result
-- stands for the details as they are now, without reading the conversation's records.
ALTER TABLE session ADD IF NOT EXISTS assessed_version bigint static;

-- An 'op' or 'receipt' record: until when the answer kept for a retry is given out.
ALTER TABLE session ADD IF NOT EXISTS kept_until timestamp;

-- Until when a retry key is held for a request that has not finished. A request that died stops blocking
-- its own retry after this.
ALTER TABLE idempotency ADD IF NOT EXISTS held_until timestamp;
