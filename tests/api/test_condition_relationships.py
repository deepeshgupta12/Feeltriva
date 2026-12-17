"""E2E1g3a (E172 (3), E174): a relationship between conditions is stored pending, approved only with its clinical
implication, and passes nothing from one condition to the other: the serving bundle stays as it was. Invented
conditions."""

from __future__ import annotations

import pytest
from feeltriva_api import serving_bundle
from feeltriva_api.condition_relationships import decide, listed
from feeltriva_api.errors import ApiError
from feeltriva_api.models import Disease, KnowledgeRelease, PublishedKnowledge, ReviewNote
from feeltriva_ingestion.condition_relationships import store
from sqlalchemy import select

from tests.api.test_serving_bundle import NAMES, WHO, _approve_texts, _publish_features, _publish_rules, world  # noqa: F401

PROPOSAL = {"left": "dis_c", "relation": "subtype_of", "right": "dis_a", "implication": None,
            "evidence": [{"by": "MONDO", "says": "Invented evidence."}], "by": "MONDO invented"}  # fmt: skip


def _released(db) -> dict[str, str]:
    """dis_a: three links and a description, a possible explanation. dis_c: a description and two links, not one."""
    with db.transaction(None, role="migration") as tx:
        for disease_id in ("dis_a", "dis_c"):
            tx.add(Disease(disease_id=disease_id, preferred_name=f"{disease_id} condition", status="approved"))
    _publish_rules(db)
    mapping = _publish_features(db, *NAMES)
    _approve_texts(db)
    evidence = [{"evidence_id": f"ev{n}", "resolves_to": d, "disease_id": d, "feature_id": f"feat_{f}",
                 "relationship": "co_occurs_in_source_sample", "source_id": "src1", "statement_id": None}
                for n, (d, f) in enumerate([("dis_a", "hat"), ("dis_a", "scarf"), ("dis_a", "coat"),
                                            ("dis_c", "hat"), ("dis_c", "scarf")])]  # fmt: skip
    statements = [{"statement_id": f"st_{d}", "disease_id": d, "resolves_to": d, "statement_type": "description",
                   "text": f"Invented description of {d}.", "applicability": {}, "expires_at": None,
                   "sources": [{"source_id": "src1", "text_span": {"char_start": 0}}]} for d in ("dis_a", "dis_c")]  # fmt: skip
    with db.transaction(None, role="migration") as tx:
        tx.add(KnowledgeRelease(release_id="know-own", version="know-own-0", manifest_uri="test://know-own"))
        tx.flush()
        tx.add(PublishedKnowledge(release_id="know-own.r1", working_id="know-own", mapping_release=mapping, number=1,
                                  content={"statements": statements, "evidence": evidence,
                                           "sources": [{"source_id": "src1", "source_name": "Invented src1"}]},
                                  sha256="sample", published_by="dev-reviewer:someone", is_current=True))  # fmt: skip
    return {"dis_a": "dis_a condition", "dis_c": "dis_c condition"}


def test_a_relationship_is_stored_once_and_keeps_its_decision(world):  # noqa: F811
    names = _released(world)
    assert store(world, [PROPOSAL], names) == {"MONDO": 1}
    (row,) = listed(world, WHO)
    assert (row["says"], row["status"], row["evidence"]) == (
        "dis_c condition is a subtype of dis_a condition", "pending", ["Invented evidence."])  # fmt: skip
    decide(world, WHO, row["id"], "rejected", "Not so.")
    assert store(world, [PROPOSAL], names) == {}
    assert [r["status"] for r in listed(world, WHO)] == ["rejected"]


def test_approval_needs_a_clinical_implication_and_records_who_decided(world):  # noqa: F811
    names = _released(world)
    store(world, [PROPOSAL], names)
    (row,) = listed(world, WHO)
    with pytest.raises(ApiError) as refused:
        decide(world, WHO, row["id"], "approved", "Agreed.")
    assert refused.value.code == "clinical_implication_required"
    decide(world, WHO, row["id"], "approved", "Agreed.", implication="Invented implication.")
    (row,) = listed(world, WHO)
    assert (row["status"], row["clinical_implication"]) == ("approved", "Invented implication.")
    with world.transaction(None, role="migration") as tx:
        note = tx.scalars(select(ReviewNote).where(ReviewNote.target_id == row["id"])).all()[-1]
        assert (note.reviewer, note.status_change, note.note) == (WHO.subject, "approved", "Agreed.")


def test_an_approved_relationship_passes_nothing_from_one_condition_to_the_other(world):  # noqa: F811
    """E172: "a relationship should never automatically grant permission to inherit a description, urgency level or
    classifier score". dis_c, a subtype of dis_a, gets none of dis_a's links or its description."""
    names = _released(world)
    before, _ = serving_bundle.assemble(world)
    assert before is not None and [c.disease_id for c in before.candidates] == ["dis_a"]
    store(world, [PROPOSAL], names)
    (row,) = listed(world, WHO)
    decide(world, WHO, row["id"], "approved", "Agreed.", implication="Invented implication.")
    after, _ = serving_bundle.assemble(world)
    assert after == before
    serving_bundle.verify_serving(world, before)


@pytest.mark.postgres
def test_only_a_reviewer_reads_or_decides_a_relationship_in_postgresql(db, owner_db):
    """Migration 0032: the application's role reads the rows and sets a decision only inside a reviewer transaction."""
    import uuid

    from feeltriva_api.models import ConditionRelationship
    from sqlalchemy import update
    from sqlalchemy.exc import DBAPIError

    left, right = (f"dis_rel_{uuid.uuid4().hex[:8]}" for _ in range(2))
    with owner_db.transaction(None, role="migration") as tx:
        for disease_id in (left, right):
            tx.add(Disease(disease_id=disease_id, preferred_name=f"{disease_id} condition", status="approved"))
    added = store(owner_db, [{**PROPOSAL, "left": left, "right": right}], {left: left, right: right})
    assert added == {"MONDO": 1}
    with db.transaction("dev:user") as tx:
        assert tx.scalars(select(ConditionRelationship).where(ConditionRelationship.left_id == left)).all() == []
        tx.execute(update(ConditionRelationship).where(ConditionRelationship.left_id == left).values(status="approved"))
    mine = [r for r in listed(db, WHO) if r["says"] == f"{left} is a subtype of {right}"]  # this run's own
    assert [r["status"] for r in mine] == ["pending"]  # the update above reached no row
    decide(db, WHO, mine[0]["id"], "approved", "Agreed.", implication="Invented implication.")
    with pytest.raises(DBAPIError), db.transaction("dev:user") as tx:  # no column but these two may be changed
        tx.execute(update(ConditionRelationship).where(ConditionRelationship.left_id == left).values(left_label="x"))
    assert [r["status"] for r in listed(db, WHO) if r["says"] == f"{left} is a subtype of {right}"] == ["approved"]
