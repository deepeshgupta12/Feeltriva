"""BUG-093 (the owner's audit of 2026-12-28, option A): each source of a published statement carries where its passage
starts in the source text (`char_start`), so that the condition route can give the opening description alone. The view
keeps its columns; only the content of `sources` gains the position.

Revision ID: 0036
Revises: 0035
"""

from __future__ import annotations

from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None

KNOWLEDGE = """published_knowledge k
               JOIN published_mappings m ON m.release_id = k.mapping_release AND m.is_current"""


def _view(source: str) -> str:
    return f"""CREATE OR REPLACE VIEW reviewed_condition_statements AS
           SELECT k.release_id AS knowledge_release, cat.disease_id, s.statement_id, s.statement_type, s.text,
                  s.applicability, live.expires_at, rights.sources
           FROM {KNOWLEDGE}
           CROSS JOIN LATERAL jsonb_to_recordset(k.content -> 'statements')
                AS s(statement_id text, resolves_to text, statement_type text, text text, applicability jsonb,
                     sources jsonb)
           JOIN reviewed_disease_catalog cat ON cat.disease_id = s.resolves_to
           JOIN statements live ON live.statement_id = s.statement_id AND live.status = 'approved'
           CROSS JOIN LATERAL (
               SELECT jsonb_agg({source} ORDER BY x ->> 'record_id') AS sources
               FROM jsonb_array_elements(s.sources) x
               JOIN sources src ON src.source_id = x ->> 'source_id' AND src.provenance_status = 'approved'
           ) rights
           WHERE k.is_current AND rights.sources IS NOT NULL
             AND (live.expires_at IS NULL OR live.expires_at > now())"""


BEFORE = "jsonb_build_object('record_id', x ->> 'record_id', 'source_id', x ->> 'source_id', 'source_url', x ->> 'source_url')"
AFTER = ("jsonb_build_object('record_id', x ->> 'record_id', 'source_id', x ->> 'source_id', 'source_url', x ->> 'source_url', "
         "'char_start', x #> '{text_span,char_start}')")  # fmt: skip


def upgrade() -> None:
    op.execute(_view(AFTER))


def downgrade() -> None:
    op.execute(_view(BEFORE))
