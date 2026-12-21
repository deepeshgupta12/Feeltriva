"""E2E1g3b (E175): what MedlinePlus says of a proposed relationship, read by rules. Invented pages in MedlinePlus's
form; nothing is read from disk and nothing is sent."""

from __future__ import annotations

from feeltriva_ingestion.medlineplus_evidence import Fetcher, Topic, _sentences, classify

ANGINA = Topic("Angina", "https://example.org/angina", ("Angina Pectoris",), tuple(_sentences(
    "<p>Angina is chest pain.</p><p>There are three types of angina:</p><ul>"
    "<li>Stable angina is the most common type. Rest helps.</li><li>Unstable angina is the most dangerous.</li></ul>"
    "<p>People with angina may also have asthma.</p><p class=\"attribution\">An institute</p>")))  # fmt: skip
STROKE = Topic("Stroke", "https://example.org/stroke", (), tuple(_sentences(
    "<p>There are two types of stroke:</p><ul><li>Hemorrhagic stroke is caused by a vessel that bleeds.</li></ul>")))  # fmt: skip
BLEED = Topic("Hemorrhagic Stroke", "https://example.org/bleed", ("Intracerebral hemorrhage",), ())
HIV = Topic("HIV", "https://example.org/hiv", ("Human immunodeficiency virus",), tuple(_sentences(
    "<p>AIDS stands for acquired immunodeficiency syndrome. It is the final stage of infection with HIV.</p>"
    "<p>Hearing aids help hearing loss.</p>")))  # fmt: skip
AIDS = Topic("AIDS", "https://example.org/aids", (), ())
CANCER = Topic("Throat Cancer", "https://example.org/throat", (), tuple(_sentences(
    "<p>Throat cancer is a type of head and neck cancer. Salivary gland cancer is a type of head and neck cancer. "
    "Lung cancer may not cause any signs until the cancer is advanced.</p>")))  # fmt: skip
GLAND = Topic("Salivary Gland Cancer", "https://example.org/gland", (), ())
LUNG = Topic("Collapsed Lung", "https://example.org/lung", (), (), pointed_from=("Pneumothorax",))
TOPICS = [ANGINA, STROKE, BLEED, HIV, AIDS, CANCER, GLAND, LUNG]


def test_a_list_of_types_supports_a_subtype_and_contradicts_the_other_direction_or_another_name():
    found = classify("subtype_of", ["unstable angina"], ["angina"], TOPICS)
    assert (found["status"], found["coverage"]) == ("directly_supported", "evidence_found")
    (cited,) = [c for c in found["citations"] if c["stance"] == "supports"]
    assert (cited["lead"], cited["passage"], cited["level"]) == (
        "There are three types of angina:", "Unstable angina is the most dangerous.", "sentence")  # fmt: skip
    assert classify("broader_than", ["unstable angina"], ["angina"], TOPICS)["status"] == "contradicted"
    assert classify("exact_synonym", ["unstable angina"], ["angina"], TOPICS)["status"] == "contradicted"


def test_the_page_names_one_condition_and_the_sentence_the_other():
    """ "Stable angina is the most common type." on the page "Angina": the type is the page's."""
    found = classify("subtype_of", ["stable angina"], ["angina"], TOPICS)
    assert found["status"] == "directly_supported"
    assert "Stable angina is the most common type." in [c["passage"] for c in found["citations"]]


def test_two_conditions_named_together_establish_nothing():
    found = classify("associated_with", ["asthma"], ["angina"], TOPICS)
    assert found["status"] == "no_evidence_found"
    assert [c["stance"] for c in found["citations"]] == ["names both, states no relation"]


def test_one_topic_named_by_both_is_another_name_and_only_a_connection_for_another_type():
    assert classify("exact_synonym", ["angina"], ["angina pectoris"], TOPICS)["status"] == "directly_supported"
    assert classify("subtype_of", ["angina pectoris"], ["angina"], TOPICS)["status"] == "partially_supported"


def test_consecutive_sentences_and_medlineplus_other_names_are_at_most_partial():
    stage = classify("stage_of", ["aids"], ["hiv"], TOPICS)  # "It is the final stage of infection with HIV."
    assert stage["status"] == "partially_supported"  # the two sentences say "stage" one step away
    assert any(c["level"] == "consecutive sentences" and c["stance"] == "supports" for c in stage["citations"])
    bleed = classify("subtype_of", ["intracerebral hemorrhage"], ["stroke"], TOPICS)
    assert bleed["status"] == "partially_supported"
    assert bleed["citations"][0]["level"] == "sentence, through MedlinePlus's other name for a condition"


def test_a_name_inside_a_longer_name_a_negation_and_a_lower_case_word_are_not_read_as_the_condition():
    assert classify("subtype_of", ["head and neck cancer"], ["cancer"], TOPICS)["status"] == "no_evidence_found"
    assert classify("associated_with", ["lung cancer"], ["cancer"], TOPICS)["status"] == "no_evidence_found"
    # "hiv/aids" is read as the pages "HIV" and "AIDS" in their own capitals: "Hearing aids" does not name it.
    assert classify("associated_with", ["hiv/aids"], ["hearing loss"], TOPICS)["citations"] == []


def test_coverage_says_whether_medlineplus_has_a_page_for_each_condition():
    assert classify("subtype_of", ["spontaneous pneumothorax"], ["pneumothorax"], TOPICS)["coverage"] == "topic_for_one"
    assert classify("subtype_of", ["x"], ["y"], TOPICS)["coverage"] == "topic_for_neither"
    both = classify("associated_with", ["stroke"], ["angina"], TOPICS)
    assert (both["status"], both["coverage"], both["topics"]["left"]) == (
        "no_evidence_found",
        "topics_for_both",
        ["Stroke"],
    )
    # A "see reference" points to a page that covers the name; it does not make the page's names the condition's.
    assert classify("subtype_of", ["pneumothorax"], ["x"], TOPICS)["topics"]["left_pointed_to"] == ["Collapsed Lung"]


def test_nothing_is_sent_offline(tmp_path):
    fetcher = Fetcher(online=False, cache=tmp_path)
    try:
        fetcher.get("https://medlineplus.gov/xml.html")
    except RuntimeError as refused:
        assert "not sent" in str(refused)
    assert (fetcher.sent, list(tmp_path.iterdir())) == (0, [])
