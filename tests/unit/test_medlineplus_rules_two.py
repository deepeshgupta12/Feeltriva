"""E2E1g3c3 (E176): extraction rules version 2. The owner's four known misses (regression cases, kept apart from the
reference sample) are found; what states no relation still establishes nothing. Pages in MedlinePlus's form, the
sentences of the regression cases as MedlinePlus writes them, the rest invented; nothing read from disk or sent."""

from __future__ import annotations

from feeltriva_ingestion.medlineplus_evidence import Topic, _sentences, classify


def _page(title: str, html: str, also: tuple[str, ...] = ()) -> Topic:
    return Topic(title, f"https://example.org/{title.lower().replace(' ', '')}", also, tuple(_sentences(html)))


CANCER = _page("Cancer", "<p>Cancer is not just one disease but many diseases.</p>", ("Neoplasms",))
REGRESSION = [
    _page("Cervical Cancer", "<p>Cervical cancer is cancer that starts in the cells of the cervix.</p>"),
    _page("Colorectal Cancer", "<p>Colorectal cancer is cancer that develops in the tissues of the colon or rectum.</p>"),
    _page("Thyroid Cancer", "<p>Thyroid cancer is a cancer that starts in the tissues of the thyroid.</p>"),
    _page("HIV", "<p>The first signs of HIV infection may be flu-like symptoms:</p><ul><li>Fever</li></ul>"
                 "<p>These symptoms may come and go within two to four weeks. This stage is called acute HIV infection."
                 "</p>", ("AIDS",)),
]  # fmt: skip


def test_the_three_cancers_defined_as_cancer_are_directly_supported_subtypes():
    for name in ("cervical cancer", "colorectal cancer", "thyroid cancer"):
        found = classify("subtype_of", [name], ["cancer"], [CANCER, *REGRESSION])
        assert found["status"] == "directly_supported", name
        assert any(c["stance"] == "supports" and c["level"] == "sentence" for c in found["citations"]), name


def test_the_initial_hiv_infection_is_a_stage_only_through_its_reviewed_other_name():
    """MedlinePlus says "acute HIV infection"; the condition is "hiv (initial infection)". Without the other name,
    reviewed in E2E1g3c2, there is nothing to read; with it, the HIV page names the stage."""
    assert classify("stage_of", ["hiv (initial infection)"], ["hiv/aids"], REGRESSION)["status"] == "no_evidence_found"
    found = classify("stage_of", ["hiv (initial infection)", "acute HIV infection"], ["hiv/aids"], REGRESSION)
    assert found["status"] == "directly_supported"
    assert [c["passage"] for c in found["citations"] if c["stance"] == "supports"] == [
        "This stage is called acute HIV infection."
    ]


def test_lists_and_other_y_are_read_when_y_is_the_subject():
    page = _page("Thyroid Diseases", "<p>Some of the different thyroid diseases include:</p><ul><li>Goiter, an "
                                     "enlargement of the thyroid gland</li></ul>")  # fmt: skip
    assert classify("subtype_of", ["goiter"], ["thyroid disease"], [page])["status"] == "directly_supported"
    page = _page("Stroke", "<p>Atrial fibrillation and other heart diseases can cause blood clots.</p>")
    assert classify("subtype_of", ["atrial fibrillation"], ["heart disease"], [page])["status"] == "directly_supported"
    page = _page("Pulmonary Hypertension", "<p>Connective tissue disorders like scleroderma.</p>")
    found = classify("subtype_of", ["scleroderma"], ["connective tissue disorder"], [page])
    assert found["status"] == "directly_supported"


def test_what_states_no_relation_still_establishes_nothing():
    page = _page("Angina", "<p>Angina is a symptom of coronary artery disease. Gout is not cancer. "
                           "Complications of diabetes include: heart disease. People with asthma may also have COPD.</p>")  # fmt: skip
    assert classify("subtype_of", ["angina"], ["coronary artery disease"], [page])["status"] != "directly_supported"
    assert classify("subtype_of", ["gout"], ["cancer"], [page])["status"] == "no_evidence_found"
    assert classify("subtype_of", ["heart disease"], ["diabetes"], [page])["status"] == "no_evidence_found"
    assert classify("associated_with", ["asthma"], ["copd"], [page])["status"] == "no_evidence_found"
    # The reverse of a definition contradicts: "x is cancer that ..." against "cancer is a subtype of x".
    found = classify("subtype_of", ["cancer"], ["cervical cancer"], [CANCER, *REGRESSION])
    assert found["status"] == "contradicted"


def test_a_definition_is_read_only_when_the_condition_is_its_subject():
    """ "The most common type of arrhythmia is atrial fibrillation" is not "arrhythmia is atrial fibrillation"; a name
    given ("is called") or a likeness ("are like") is no definition."""
    page = _page("Arrhythmia", "<p>The most common type of arrhythmia is atrial fibrillation, which causes a fast "
                               "heartbeat. This type of diabetes is called gestational diabetes. These two cancers are "
                               "like ovarian cancer, and they have the same treatments.</p>")  # fmt: skip
    assert classify("subtype_of", ["atrial fibrillation"], ["arrhythmia"], [page])["status"] != "contradicted"
    assert classify("subtype_of", ["gestational diabetes"], ["diabetes"], [page])["status"] != "contradicted"
    assert classify("subtype_of", ["ovarian cancer"], ["cancer"], [page])["status"] != "contradicted"
