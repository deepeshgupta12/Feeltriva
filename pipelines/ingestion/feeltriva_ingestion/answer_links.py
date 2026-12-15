"""How often each answer to a question with several answers was given for each condition (E2E1f1, E167).

Archive 15's release asks 15 questions that are not yes/no (where the pain is, how intense from 0 to 10, its
character, where it spreads, how fast it came, the rash's colour, travel), and `load-answers` stored what each of
its simulated patients answered (`case_answers`, E68). Here, for each question, answer and condition, the number of
the condition's cases that gave the answer is stored beside the number of its cases that answered the question,
as one `pending` fact of the data file. A reviewer decides it; nothing uses it before that.

- Only the publisher's train set is read. Its validation and test sets stay unread, for measuring later (E55, E141).
- The share is of the condition's cases that answered the question (a case answers it only when the question
  applies: the pain questions only with a pain). Several answers of one case to one question each count.
- The publisher's default answer ("nowhere", "N", 0) is counted like any other and marked as the default.
- It is a count of simulated patients, never how common an answer is among real patients, and says so.
- Only answers that occur are stored: an answer no case gave says nothing.
"""

from __future__ import annotations

import json
from typing import Any

from feeltriva_api.settings import Settings
from sqlalchemy import create_engine

from .cases import _raw_cursor
from .evidence import WHOLE_FILE_FLAG

EVIDENCE_TYPE = "dataset_answer_frequency"
RELATIONSHIP = "answer_given_in_source_sample"
SPLIT = "train"


def link_answers(database_url: str | None = None) -> dict[str, Any]:
    """Count the answers of the train set per condition and store each as a pending fact."""
    if database_url is None:
        app = Settings()
        database_url = app.migration_database_url or app.database_url
    if not database_url:
        raise SystemExit("MIGRATION_DATABASE_URL (or DATABASE_URL) is required")
    facts: dict[str, Any] = {"ready": False, "inserted": 0}
    engine = create_engine(database_url)
    try:
        with _raw_cursor(engine) as cur:
            cur.execute(
                """CREATE TEMP TABLE tmp_given ON COMMIT DROP AS
                   SELECT a.case_id, a.mapping_id, a.answer FROM case_answers a JOIN feature_mappings m USING (mapping_id)
                   WHERE a.release_split = %s AND m.feature_id IS NOT NULL""",
                (SPLIT,),
            )
            facts["answers"] = cur.rowcount
            if not facts["answers"]:
                return facts
            facts["ready"] = True
            cur.execute(
                """SELECT count(*) FROM (SELECT DISTINCT case_id FROM tmp_given) g
                   WHERE (SELECT count(*) FROM case_labels l WHERE l.case_id = g.case_id) <> 1"""
            )
            facts["cases_without_one_label"] = cur.fetchone()[0]
            # The provenance of a count over a whole file, as for the facts of `load-evidence`.
            cur.execute(
                """INSERT INTO source_records (record_id, source_id, file_path, row_number, content_hash,
                                               raw_object_uri, quality_flags)
                   SELECT DISTINCT 'recf_' || substr(s.source_id, 5), s.source_id, m.file_path, NULL::integer, s.sha256,
                          'zip://' || left(s.source_name, length(s.source_name) - length(m.file_path) - 1) || '#'
                          || m.file_path, %s::jsonb
                   FROM feature_mappings m JOIN sources s USING (source_id)
                   WHERE m.mapping_id IN (SELECT DISTINCT mapping_id FROM tmp_given)
                   ON CONFLICT DO NOTHING""",
                (json.dumps([WHOLE_FILE_FLAG]),),
            )
            cur.execute(
                """CREATE TEMP TABLE tmp_den ON COMMIT DROP AS
                   SELECT g.mapping_id, l.disease_id, count(DISTINCT g.case_id) AS cases
                   FROM tmp_given g JOIN case_labels l USING (case_id) GROUP BY 1, 2"""
            )
            cur.execute(
                """CREATE TEMP TABLE tmp_num ON COMMIT DROP AS
                   SELECT g.mapping_id, l.disease_id, g.answer, count(*) AS cases
                   FROM tmp_given g JOIN case_labels l USING (case_id) GROUP BY 1, 2, 3"""
            )
            facts["pairs"] = cur.rowcount
            cur.execute(
                """INSERT INTO disease_feature_evidence (evidence_id, disease_id, feature_id, record_id, relationship,
                       context, frequency, frequency_denominator, evidence_type, status)
                   SELECT 'ev_' || substr(encode(sha256(convert_to(
                              'answer' || chr(31) || m.source_id || chr(31) || n.disease_id || chr(31) || m.feature_id
                              || chr(31) || n.answer, 'UTF8')), 'hex'), 1, 24),
                          n.disease_id, m.feature_id, 'recf_' || substr(m.source_id, 5), %s,
                          jsonb_build_object(
                              'source', s.source_name,
                              'question', m.transformation -> 'source_dictionary' ->> 'question',
                              'question_code', m.transformation -> 'source_dictionary' ->> 'code',
                              'answer', n.answer,
                              'answer_text', coalesce(
                                  nullif(m.transformation -> 'source_dictionary' -> 'values' ->> n.answer, ''), n.answer),
                              'publisher_default', n.answer = m.transformation -> 'source_dictionary' ->> 'default_value',
                              'cases_with_answer', n.cases, 'cases_answering_question', d.cases,
                              'release_split', %s::text, 'simulated_patients', true, 'sample_count_not_prevalence', true,
                              'sources_pooled', false),
                          round(n.cases::numeric / d.cases, 6), d.cases, %s, 'pending'
                   FROM tmp_num n JOIN tmp_den d USING (mapping_id, disease_id)
                   JOIN feature_mappings m USING (mapping_id) JOIN sources s ON s.source_id = m.source_id
                   ON CONFLICT DO NOTHING""",
                (RELATIONSHIP, SPLIT, EVIDENCE_TYPE),
            )
            facts["inserted"] = cur.rowcount
            cur.execute(
                """SELECT count(*), count(*) FILTER (WHERE status = 'pending'),
                          coalesce(sum((context ->> 'cases_with_answer')::bigint), 0),
                          count(DISTINCT disease_id), count(DISTINCT feature_id),
                          count(*) FILTER (WHERE (context ->> 'publisher_default')::boolean)
                   FROM disease_feature_evidence WHERE evidence_type = %s""",
                (EVIDENCE_TYPE,),
            )
            keys = ("stored_rows", "pending", "stored_cases", "conditions", "questions", "default_answers")
            facts.update(zip(keys, cur.fetchone(), strict=True))
    finally:
        engine.dispose()
    return facts


def check(facts: dict[str, Any]) -> list[str]:
    """Every gap between the answers counted and the facts stored; empty when there is none."""
    if not facts["ready"]:
        return ["no answer of the publisher's train set is stored; run load-answers first"]
    diffs = []
    if facts["stored_rows"] != facts["pairs"]:
        diffs.append(f"{facts['pairs']} answer and condition pairs counted, {facts['stored_rows']} stored")
    if facts["stored_cases"] != facts["answers"]:
        diffs.append(f"{facts['answers']} answers of the train set counted, {facts['stored_cases']} stored in the rows")
    if facts["cases_without_one_label"]:
        diffs.append(f"{facts['cases_without_one_label']} cases of the train set carry no single condition")
    return diffs
