"""E2E1g3b (E175): MedlinePlus evidence stored per relationship and source version, never changed, a newer version
naming what changed; no relationship decided; nothing served changes. Invented conditions and pages."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from feeltriva_api import serving_bundle
from feeltriva_api.condition_relationships import listed
from feeltriva_api.models import ConditionRelationship, RelationshipEvidence
from feeltriva_ingestion.condition_relationships import store
from feeltriva_ingestion.medlineplus_audit import audit, gather, latest
from feeltriva_ingestion.medlineplus_evidence import Topic, _sentences
from sqlalchemy import select

from tests.api.test_condition_relationships import PROPOSAL, _released
from tests.api.test_serving_bundle import WHO, world  # noqa: F401

NAMES = {"dis_a": ["alpha condition"], "dis_c": ["gamma condition"]}  # the names the evidence is read by (invented)
SAYS = Topic("Alpha Condition", "https://example.org/a", (), tuple(_sentences(
    "<p>There are two types of alpha condition:</p><ul><li>Gamma condition is the rarer one.</li></ul>")))  # fmt: skip
SILENT = Topic("Alpha Condition", "https://example.org/a", (), tuple(_sentences("<p>Alpha condition is rare.</p>")))
WHEN = datetime(2026, 12, 19, tzinfo=UTC)


def test_evidence_is_stored_once_per_version_and_a_newer_version_names_what_changed(world):  # noqa: F811
    _released(world)
    store(world, [PROPOSAL], {"dis_a": "dis_a condition", "dis_c": "dis_c condition"})
    before, _ = serving_bundle.assemble(world)
    assert gather(world, NAMES, [SAYS], "2026-12-19", "sha-1", WHEN) == {"stored": 1}
    assert gather(world, NAMES, [SAYS], "2026-12-19", "sha-1", WHEN) == {"already stored": 1}
    ((r, e),) = latest(world)
    assert (e.status, e.coverage, e.source_version, e.file_sha256, e.changes) == (
        "directly_supported", "evidence_found", "2026-12-19", "sha-1", None)  # fmt: skip
    assert e.citations[0]["passage"] == "Gamma condition is the rarer one."
    assert gather(world, NAMES, [SILENT], "2026-12-20", "sha-2", WHEN) == {"stored": 1}
    ((r, e),) = latest(world)
    assert e.changes == (
        "to be reviewed again: status directly_supported in 2026-12-19 (medlineplus-rules-2), now no_evidence_found; "
        "1 supporting or contradicting passage(s) no longer found"
    )
    with world.transaction(None, role="migration") as tx:
        assert len(tx.scalars(select(RelationshipEvidence)).all()) == 2  # the first is kept as it was
        (relationship,) = tx.scalars(select(ConditionRelationship)).all()
        assert (relationship.status, relationship.clinical_implication) == ("pending", None)  # nothing decided
    after, _ = serving_bundle.assemble(world)
    assert after == before  # nothing served changes


def test_the_review_list_shows_the_evidence_and_the_audit_counts_it(world):  # noqa: F811
    _released(world)
    store(world, [PROPOSAL], {"dis_a": "dis_a condition", "dis_c": "dis_c condition"})
    gather(world, NAMES, [SAYS], "2026-12-19", "sha-1", WHEN)
    (row,) = listed(world, WHO)
    assert (row["outside"]["source"], row["outside"]["status"]) == ("MedlinePlus 2026-12-19", "directly_supported")
    assert row["outside"]["passages"] == [
        'supports: "There are two types of alpha condition: Gamma condition is the rarer one." (https://example.org/a)'
    ]
    report = audit(latest(world), {"sent": 0, "failed": 0, "downloaded": False, "all": 2, "all_failed": 0})
    assert "- 1 relationships: directly supported 1" in report and "This run: 0 sent, 0 failed" in report


@pytest.mark.postgres
def test_only_a_reviewer_reads_the_evidence_and_the_application_writes_none_in_postgresql(db, owner_db):
    """Migration 0033: the application's role reads the rows only as a reviewer, and adds or changes none."""
    import uuid

    from feeltriva_api.models import Disease
    from sqlalchemy.exc import DBAPIError

    run = uuid.uuid4().hex[:8]
    left, right = f"dis_ev_l{run}", f"dis_ev_r{run}"
    with owner_db.transaction(None, role="migration") as tx:
        for disease_id in (left, right):
            tx.add(Disease(disease_id=disease_id, preferred_name=f"{disease_id} condition", status="approved"))
    store(owner_db, [{**PROPOSAL, "left": left, "right": right}], {left: left, right: right})
    names = {left: [f"gamma{run} condition"], right: [f"alpha{run} condition"]}
    page = Topic("Alpha", "https://example.org/x", (), tuple(_sentences(
        f"<p>There are two types of alpha{run} condition:</p><ul><li>Gamma{run} condition is rare.</li></ul>")))  # fmt: skip
    assert gather(owner_db, names, [page], f"v{run}", "sha", WHEN)["stored"] >= 1
    with db.transaction("dev:user") as tx:
        assert tx.scalars(select(RelationshipEvidence)).all() == []
    with db.transaction("dev:reviewer", role="reviewer") as tx:
        (mine,) = [e for e in tx.scalars(select(RelationshipEvidence)) if e.source_version == f"v{run}" and
                   e.status == "directly_supported"]  # fmt: skip
        relationship_id = mine.relationship_id
    with pytest.raises(DBAPIError), db.transaction("dev:reviewer", role="reviewer") as tx:
        tx.add(RelationshipEvidence(evidence_id=f"rev_{run}", relationship_id=relationship_id, source="x",
                                    source_version="x", method="x", file_sha256="x", retrieved_at=WHEN,
                                    status="ambiguous", coverage="evidence_found", licence="x", attribution="x"))  # fmt: skip


def test_an_approved_other_name_gives_a_new_reading_and_a_rejected_one_another_the_earlier_rows_kept(world):  # noqa: F811
    """E2E1g3c3b (E178): the evidence depends on the conditions' approved other names. Approving one re-reads the
    relationship without a new file; rejecting it re-reads it again; a run with nothing new adds nothing."""
    _released(world)
    store(world, [PROPOSAL], {"dis_a": "dis_a condition", "dis_c": "dis_c condition"})
    page = Topic("Alpha Condition", "https://example.org/a", (), tuple(_sentences(
        "<p>There are two types of alpha condition:</p><ul><li>Delta condition is the rarer one.</li></ul>")))  # fmt: skip
    other = {"dis_c": ["delta condition"]}  # an approved other name of dis_c
    assert gather(world, NAMES, [page], "2026-12-19", "sha-1", WHEN) == {"stored": 1}
    assert gather(world, NAMES, [page], "2026-12-19", "sha-1", WHEN, aliases=other) == {"stored": 1}
    ((_, e),) = latest(world)
    assert (e.status, bool(e.alias_fingerprint)) == ("directly_supported", True)
    assert e.changes and "no_evidence_found" in e.changes and "now directly_supported" in e.changes
    assert gather(world, NAMES, [page], "2026-12-19", "sha-1", WHEN, aliases=other) == {"already stored": 1}
    assert gather(world, NAMES, [page], "2026-12-19", "sha-1", WHEN) == {"stored": 1}  # the name rejected again
    ((_, e),) = latest(world)
    assert (e.status, e.alias_fingerprint) == ("no_evidence_found", "") and e.changes
    with world.transaction(None, role="migration") as tx:
        rows = tx.scalars(select(RelationshipEvidence).order_by(RelationshipEvidence.checked_at)).all()
        assert [(r.status, bool(r.alias_fingerprint)) for r in rows] == [
            ("no_evidence_found", False), ("directly_supported", True), ("no_evidence_found", False)]  # fmt: skip
        assert len({r.evidence_id for r in rows}) == 3
