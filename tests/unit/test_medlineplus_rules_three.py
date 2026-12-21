"""E2E1g3d1 (E182): rules version 3 on invented pages. Each new reading in the direction it states, the reverse read as
the reverse, a denial read as nothing; nested lists and headings; a comparison beside a support makes it ambiguous;
rules version 2 reads the same pages as before. Nothing is sent."""

from __future__ import annotations

import pytest
from feeltriva_ingestion.medlineplus_evidence import Topic, classify
from feeltriva_ingestion.medlineplus_rules_three import classify3, sentences


def _page(
    html: str, title: str = "Other Page", url: str = "https://example.org/o", also: tuple[str, ...] = ()
) -> Topic:
    return Topic(title, url, also, tuple(sentences(html)))


def _status(html: str, relation: str = "subtype_of", left: str = "gamma", right: str = "delta", **page) -> str:
    return classify3(relation, [left], [right], [_page(html, **page)])["status"]


@pytest.mark.parametrize("text", [
    "<p>Pollen can trigger a type of delta called gamma.</p>",
    "<p>Some people have gamma, a more serious type of delta in winter.</p>",
    "<p>There are different types of delta, including gamma.</p>",
    "<p>There are many kinds of delta:</p><ul><li>Diseases caused by viruses, such as alpha, gamma, and beta.</li></ul>",
    "<p>You may have gamma or other types of delta that you are born with.</p>",
    "<p>There are other deltas that start in the head, such as gamma, alpha and beta.</p>",
    "<p>Gamma is the name for deltas that start in the head.</p>",
    "<p>This raises your chance of developing deltas, including:</p><ul><li>Gamma.</li></ul>",
])  # fmt: skip
def test_each_new_form_supports_the_subtype_and_reads_the_reverse_as_the_reverse(text):
    assert _status(text) == "directly_supported"
    assert (
        _status(text, left="delta", right="gamma") == "contradicted"
    )  # delta subtype of gamma: what it says is the reverse
    assert (
        classify("subtype_of", ["gamma"], ["delta"], [_page(text)])["status"] != "directly_supported"
    )  # version 2 did not


@pytest.mark.parametrize("text", [
    "<p>Pollen can trigger something that is not a type of delta called gamma.</p>",
    "<p>Gamma is not a type of delta.</p>",
    "<p>Gamma is like a delta, and it is not one.</p>",
    "<p>There are no types of delta, including gamma.</p>",
])  # fmt: skip
def test_a_denial_or_a_comparison_alone_supports_nothing(text):
    assert _status(text) in ("no_evidence_found", "partially_supported")
    assert _status(text) != "directly_supported"


def test_a_nested_list_is_led_by_its_item_and_the_items_after_it_keep_their_lead():
    read = sentences("<p>There are two kinds of delta:</p><ul><li>Gamma.<ul><li>It is rare.</li><li>It is mild.</li>"
                     "</ul></li><li>Alpha.</li></ul><p>After the list.</p>")  # fmt: skip
    assert [(s.lead, s.text) for s in read] == [
        ("", "There are two kinds of delta:"), ("There are two kinds of delta:", "Gamma."), ("Gamma.", "It is rare."),
        ("Gamma.", "It is mild."), ("There are two kinds of delta:", "Alpha."), ("", "After the list.")]  # fmt: skip


def test_a_heading_and_a_pronoun_sentence_give_partial_support_citing_every_sentence_read():
    heading = classify3("subtype_of", ["gamma"], ["delta"], [_page("<h3>What are the types of delta?</h3><p>Gamma "
                        "is rare. It starts early.</p>")])  # fmt: skip
    assert heading["status"] == "partially_supported"
    assert any(c["level"] == "heading" and c["passage"].startswith("What are the types of delta?")
               for c in heading["citations"])  # fmt: skip
    item = classify3("subtype_of", ["gamma"], ["delta"], [_page("<ul><li><strong>Gamma.</strong> Bleeding occurs in "
                     "the brain. This is the most common type of delta.</li></ul>")])  # fmt: skip
    assert item["status"] == "partially_supported"
    (cited,) = [c for c in item["citations"] if c["level"] == "consecutive sentences"]
    assert cited["passage"] == "Gamma. This is the most common type of delta."  # the sentences as written


def test_a_name_both_reach_through_one_page_stays_the_own_name_of_its_condition():
    page = "<p>There are two types of delta cancer:</p><ul><li>Gamma cancer is the most common type.</li></ul>"
    topic = _page(page, title="Delta Cancer", url="https://example.org/d", also=("Gamma cancer",))
    assert classify3("subtype_of", ["gamma cancer"], ["delta cancer"], [topic])["status"] == "directly_supported"
    assert classify("subtype_of", ["gamma cancer"], ["delta cancer"], [topic])["status"] == "partially_supported"


def test_a_comparison_beside_a_support_on_another_page_makes_it_ambiguous_with_both_cited():
    supports = _page(
        "<p>A gamma is a delta that lasts only a few minutes.</p>", title="Gamma", url="https://example.org/g"
    )
    compares = _page("<p>Another condition that's similar to a delta is a gamma.</p>", title="Delta",
                     url="https://example.org/d")  # fmt: skip
    alone = classify3("subtype_of", ["gamma"], ["delta"], [supports])
    both = classify3("subtype_of", ["gamma"], ["delta"], [supports, compares])
    assert (alone["status"], both["status"]) == ("directly_supported", "ambiguous")
    assert {(c["url"], c["stance"]) for c in both["citations"]} >= {
        ("https://example.org/g", "supports"), ("https://example.org/d", "compares")}  # fmt: skip
    own = _page("<p>Gamma is common. Its symptoms are like those of other disorders, such as delta.</p>", title="Gamma",
                url="https://example.org/g2")  # fmt: skip
    listed = _page("<ul><li>Deltas, including gamma and alpha</li></ul>")
    assert classify3("subtype_of", ["gamma"], ["delta"], [own, listed])["status"] == "ambiguous"


def test_not_the_same_as_is_a_comparison_and_a_support_beside_it_is_ambiguous():
    supports = _page("<ul><li>Deltas, including gamma and alpha</li></ul>")
    differs = _page("<p>Gamma is rare, and it is not the same thing as delta.</p>", url="https://example.org/n")
    assert classify3("subtype_of", ["gamma"], ["delta"], [supports, differs])["status"] == "ambiguous"


def test_a_condition_named_inside_a_longer_name_or_after_a_determiner_is_not_read():
    """Found reading the real changes (E182): "Wheat allergy, a type of food allergy, ..." and "These two cancers are
    like ovarian cancer" say nothing of allergy or of cancer."""
    assert _status("<p>Wheat delta, a type of gamma, is different from celiac disease.</p>") != "contradicted"
    both = [_page("<ul><li>Deltas, including gamma and alpha</li></ul>"),
            _page("<p>These two deltas are like gamma, and they have the same treatments.</p>", url="https://example.org/t")]  # fmt: skip
    assert classify3("subtype_of", ["gamma"], ["delta"], both)["status"] == "directly_supported"
