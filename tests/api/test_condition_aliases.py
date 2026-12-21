"""E2E1g3c2 (E176): an other name of a condition is proposed with its evidence, approved only with its clinical
implication, and its approval history kept; used for finding evidence only. Invented conditions."""

from __future__ import annotations

import pytest
from feeltriva_api.condition_aliases import approved, decide, listed, propose
from feeltriva_api.errors import ApiError
from feeltriva_api.models import Disease, ReviewNote
from sqlalchemy import select

from tests.api.test_serving_bundle import WHO, world  # noqa: F401

EVIDENCE = {"source": "Invented source 1", "url": "https://example.org/a", "passage": "This stage is called alpha."}


def _condition(db, disease_id="dis_alpha") -> str:
    with db.transaction(None, role="migration") as tx:
        tx.add(Disease(disease_id=disease_id, preferred_name="alpha (first stage)", status="approved"))
    return disease_id


def test_an_other_name_needs_its_evidence_and_is_proposed_once(world):  # noqa: F811
    disease = _condition(world)
    with pytest.raises(ValueError):
        propose(world, disease, "acute alpha", "exact_synonym", {**EVIDENCE, "passage": ""}, "invented")
    aid = propose(world, disease, "acute alpha", "exact_synonym", EVIDENCE, "invented")
    assert aid and propose(world, disease, "Acute Alpha", "exact_synonym", EVIDENCE, "invented") is None
    (row,) = listed(world, WHO)
    assert (row["says"], row["status"]) == ('"acute alpha" is another name for alpha (first stage)', "pending")
    assert approved(world) == {}  # a pending name finds nothing


def test_approval_needs_a_clinical_implication_and_keeps_its_history(world):  # noqa: F811
    disease = _condition(world)
    aid = propose(world, disease, "acute alpha", "exact_synonym", EVIDENCE, "invented")
    with pytest.raises(ApiError) as refused:
        decide(world, WHO, aid, "approved", "Agreed.")
    assert refused.value.code == "clinical_implication_required"
    decide(world, WHO, aid, "approved", "Agreed.", implication="Used to find passages only.")
    assert approved(world) == {disease: ["acute alpha"]}
    decide(world, WHO, aid, "rejected", "On second thought.")
    assert approved(world) == {}
    with world.transaction(None, role="migration") as tx:
        notes = tx.scalars(select(ReviewNote).where(ReviewNote.target_id == aid)).all()
        assert [(n.status_change, n.note) for n in notes] == [
            ("approved", "Agreed."),
            ("rejected", "On second thought."),
        ]


@pytest.mark.postgres
def test_only_a_reviewer_reads_or_decides_an_other_name_in_postgresql(db, owner_db):
    import uuid

    from feeltriva_api.models import ConditionAlias
    from sqlalchemy import update

    disease = _condition(owner_db, f"dis_alias_{uuid.uuid4().hex[:8]}")
    aid = propose(owner_db, disease, f"name {disease}", "exact_synonym", EVIDENCE, "invented")
    with db.transaction("dev:user") as tx:
        assert tx.scalars(select(ConditionAlias).where(ConditionAlias.disease_id == disease)).all() == []
        tx.execute(update(ConditionAlias).where(ConditionAlias.disease_id == disease).values(status="approved"))
    assert [r["status"] for r in listed(db, WHO) if r["id"] == aid] == ["pending"]
    decide(db, WHO, aid, "approved", "Agreed.", implication="Used to find passages only.")
    assert disease in approved(owner_db)
