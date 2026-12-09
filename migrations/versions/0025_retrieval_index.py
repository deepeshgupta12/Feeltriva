"""Search over the approved knowledge (M5.2): pgvector, the index of embeddings, and approved text readable.

1. The pgvector extension. The index holds one embedding per text passage, release and embedding model. The column
   is `vector(1024)`, so a vector of another dimension is refused by the database; the model is a column, and a
   search reads only the rows of the model it embeds the query with, so two models' spaces are never mixed.
2. Approved text passages become readable by every transaction of the application. Until now only a reviewer
   transaction could read `evidence_chunks` (0018); a person's search must read the approved ones. Pending,
   rejected and retired passages stay readable to reviewers only.

Revision ID: 0025
Revises: 0024
"""

from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None

APP = "feeltriva_app"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute(
        """CREATE TABLE retrieval_index (
               knowledge_release text NOT NULL REFERENCES published_knowledge (release_id),
               embedding_model text NOT NULL,
               chunk_id text NOT NULL REFERENCES evidence_chunks (chunk_id),
               embedding vector(1024) NOT NULL,
               created_at timestamptz NOT NULL DEFAULT now(),
               PRIMARY KEY (knowledge_release, embedding_model, chunk_id)
           )"""
    )
    op.execute(f"GRANT SELECT ON retrieval_index TO {APP}")
    op.execute("CREATE POLICY evidence_chunks_read_approved ON evidence_chunks FOR SELECT USING (status = 'approved')")


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS evidence_chunks_read_approved ON evidence_chunks")
    op.execute("DROP TABLE IF EXISTS retrieval_index")
    op.execute("DROP EXTENSION IF EXISTS vector")
