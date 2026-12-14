"""E2E1c1 (E165): everyday words for each symptom, written by the model and checked here. Invented names; nothing is
sent anywhere."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from feeltriva_api import plain_words as pw
from feeltriva_llm import ExtractedObservation, ExtractionResult
from feeltriva_llm import anthropic_provider as ap

ALLOWED = ap.ProviderConfig(
    api_key="test-key", model="claude-opus-5-5", allow_external_health_data=True, data_terms_record="test record"
)
CONDITIONS = ["common cold", "asthma"]


@pytest.mark.parametrize(
    ("original", "name", "question", "reason"),
    [
        (["polyphagia"], "feeling hungry much more than usual", "Do you feel hungry much more than usual?", None),
        (["polyphagia"], "", "Do you feel hungry?", "name"),
        (["polyphagia"], "feeling hungry?", "Do you feel hungry?", "name"),
        (["polyphagia"], "feeling hungry", "Do you feel hungry", "question"),
        (["polyphagia"], "feeling hungry", "Do you feel hungry? Is it often?", "question"),
        (["polyphagia"], "feeling hungry", "Do you feel hungry, as with asthma?", "asthma"),
        (["polyphagia"], "feeling hungry", "Do you feel hungry? You should see a doctor?", "question"),
        (["polyphagia"], "feeling hungry", "Should you take medicine for feeling hungry?", "medicine"),
        (["polyphagia"], "feeling hungry HP:0002591", "Do you feel hungry?", "code"),
        (["history of asthma"], "having had asthma", "Have you ever had asthma?", None),  # the original names it
        (
            ["e 147 treated in hospital", "Have you been treated in hospital recently?"],
            "a recent hospital stay",
            "Have you been treated in hospital recently?",
            None,
        ),  # fmt: skip
    ],
)
def test_the_wording_names_nothing_the_original_does_not(original, name, question, reason):
    reasons = pw.refused(original, name, question, CONDITIONS)
    assert (reasons == []) if reason is None else any(reason in r for r in reasons), reasons


def _observation(message, quote, feature):
    start = message.index(quote)
    return ExtractedObservation(feature, start, start + len(quote), quote, "present")


def test_each_wording_must_be_read_back_as_its_own_detail_and_nothing_else():
    wordings = [
        pw.Wording("f.hungry", "feeling hungry", "Do you feel hungry?"),
        pw.Wording("f.chest", "chest pain when breathing in", "Does your chest hurt when you breathe in?"),
        pw.Wording("f.tired", "tiredness", "Do you feel tired?"),
    ]
    seen = []

    def extract(message):
        seen.append(message)
        read = [
            ("feeling hungry", "f.hungry"),
            ("Do you feel hungry?", "f.hungry"),
            ("chest pain", "f.chest_pain"),  # read as another detail
            ("breathing in", "f.chest"),
            ("Does your chest hurt when you breathe in?", "f.chest"),
            ("tiredness", "f.tired"),  # its question is not recognised
        ]
        found = tuple(_observation(message, quote, feature) for quote, feature in read if quote in message)
        return ExtractionResult(found, "stand-in")

    verdict = pw.read_back(wordings, extract)
    # Each line said as a person says it (a list of names alone is read as no detail at all); the names in one message
    # and the questions in another, since a detail already found in a message is not given twice (measured).
    assert seen == [
        "\n".join(pw.SAID.format(w.name) for w in wordings),
        "\n".join(pw.ANSWERED.format(w.question) for w in wordings),
    ]
    assert verdict["f.hungry"] is None
    assert "another" in verdict["f.chest"]
    assert "not recognised" in verdict["f.tired"]


def _answer(payload):
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=json.dumps(payload))],
        stop_reason="end_turn",
        model="claude-opus-5-5",
        _request_id="req_test",
        usage=SimpleNamespace(input_tokens=10, output_tokens=5),
    )


def test_the_model_is_asked_for_a_name_and_a_question_for_each_item_and_only_for_those():
    asked = []
    payload = {"items": [{"feature_id": "f.hungry", "name": "feeling hungry", "question": "Do you feel hungry?"}]}

    def create(**kwargs):
        asked.append(kwargs)
        return _answer(payload)

    provider = ap.AnthropicProvider(
        ALLOWED, client=SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
    )
    items = [{"feature_id": "f.hungry", "names": ["polyphagia"], "kind": "symptom"}]
    assert provider.reword(items) == [
        {"feature_id": "f.hungry", "name": "feeling hungry", "question": "Do you feel hungry?"}
    ]
    assert json.loads(asked[0]["messages"][0]["content"]) == {"items": items}
    assert asked[0]["system"] == ap.REWORD_SYSTEM
    for bad in (
        {"items": [{"feature_id": "f.other", "name": "x", "question": "x?"}]},  # an item it was not given
        {"items": [{"feature_id": "f.hungry", "name": 3, "question": "x?"}]},
        {"nothing": []},
    ):
        payload.clear()
        payload.update(bad)
        with pytest.raises(ap.RewordError):
            provider.reword(items)


def test_without_online_the_command_counts_and_sends_nothing(monkeypatch):
    bundle = SimpleNamespace(features=[SimpleNamespace(feature_id="f.a"), SimpleNamespace(feature_id="f.b")])
    monkeypatch.setattr(pw.serving_bundle, "assemble", lambda db: (bundle, {}))
    monkeypatch.setattr(pw, "stored", lambda db: {"f.a"})
    report = pw.run(object(), provider=None, online=False)  # type: ignore[arg-type]
    assert report == {"features": 2, "with_plain_words": 1, "to_write": 1, "requests": 0}


def test_online_what_passes_is_stored_what_fails_is_set_aside_and_every_request_is_counted(monkeypatch, tmp_path):
    from feeltriva_api.db import Database
    from feeltriva_api.models import Base, Feature, PlainWords

    db = Database("sqlite://")
    Base.metadata.create_all(db.engine)
    with db.transaction(None, role="migration") as tx:
        for feature_id, name in (("f.a", "polyphagia"), ("f.b", "melena")):
            tx.add(Feature(feature_id=feature_id, preferred_name=name, kind="symptom", value_type="boolean"))
    features = [
        SimpleNamespace(feature_id="f.a", preferred_name="polyphagia", aliases=["polyphagia"], kind="symptom"),
        SimpleNamespace(feature_id="f.b", preferred_name="melena", aliases=["melena"], kind="symptom"),
    ]
    bundle = SimpleNamespace(features=features, candidates=[SimpleNamespace(name="asthma")])
    monkeypatch.setattr(pw.serving_bundle, "assemble", lambda db: (bundle, {}))
    monkeypatch.setattr(pw, "REPORT_DIR", tmp_path)

    class StandIn:
        version = "stand-in:model"

        def reword(self, items):
            assert [i["feature_id"] for i in items] == ["f.a", "f.b"]
            return [
                {"feature_id": "f.a", "name": "feeling hungry", "question": "Do you feel hungry?"},
                {"feature_id": "f.b", "name": "black stools, as in asthma", "question": "Are your stools black?"},
            ]

        def extract(self, message, vocabulary):
            quote = "feeling hungry" if "feeling hungry" in message else "Do you feel hungry?"
            return ExtractionResult((_observation(message, quote, "f.a"),), "stand-in")

    report = pw.run(db, StandIn(), online=True)
    assert (report["written"], report["set_aside"], report["requests"]) == (1, 1, 3)  # wording, names, questions
    with db.transaction(None) as tx:
        row = tx.get(PlainWords, "f.a")
        assert (row.name, row.question, row.written_by) == ("feeling hungry", "Do you feel hungry?", "stand-in:model")
        assert tx.get(PlainWords, "f.b") is None  # refused by rule: it names an illness its own names do not
    (aside,) = json.loads((tmp_path / "set_aside.json").read_text())
    assert aside["feature_id"] == "f.b" and "asthma" in aside["reasons"][0]
