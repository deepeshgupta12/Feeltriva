"""E2E1f2a (E168): the questions with several answers in a doctor's words, and their answers in everyday words, written
by the model and checked here. Invented questions and answers; nothing is sent anywhere."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from feeltriva_ingestion import choice_words as cw
from feeltriva_llm import anthropic_provider as ap

ALLOWED = ap.ProviderConfig(
    api_key="test-key", model="claude-opus-5-5", allow_external_health_data=True, data_terms_record="test record"
)
CONDITIONS = ["Pericarditis", "Pneumonia"]
PLACES = {f"V_{n}": (f"place {n}(R)", f"endroit {n}(D)") for n in range(cw.PLACES_OVER + 1)}
DICTIONARY = {
    "E_1": {"question_en": "Do you have a fever?", "question_fr": "Avez-vous de la fièvre?", "data_type": "B"},
    "E_2": {
        "question_en": "Characterize your pain:",
        "question_fr": "Caractérisez votre douleur:",
        "data_type": "M",
        "possible-values": ["V_71", "V_181"],
        "value_meaning": {
            "V_71": {"en": "heartbreaking", "fr": "déchirante"},
            "V_181": {"en": "burning", "fr": "une brûlure"},
        },
    },
    "E_3": {
        "question_en": "How intense is the pain?",
        "question_fr": "Quelle est l'intensité de la douleur?",
        "data_type": "C",
        "possible-values": list(range(11)),
        "value_meaning": {},
    },
    "E_4": {
        "question_en": "Do you feel pain somewhere?",
        "question_fr": "Avez-vous de la douleur quelque part?",
        "data_type": "M",
        "possible-values": list(PLACES),
        "value_meaning": {code: {"en": en, "fr": fr} for code, (en, fr) in PLACES.items()},
    },
}
FEATURES = {"E_1": "f.fever", "E_2": "f.character", "E_3": "f.intensity", "E_4": "f.where"}


def test_the_questions_with_several_answers_are_read_from_the_dictionary():
    found = {q.code: q for q in cw.questions(DICTIONARY, FEATURES)}
    assert sorted(found) == ["E_2", "E_3", "E_4"]  # a yes / no question is not one of them
    assert found["E_2"].answers == {"V_71": ("heartbreaking", "déchirante"), "V_181": ("burning", "une brûlure")}
    assert (found["E_3"].scale, found["E_3"].answers) == (True, {})  # 0 to 10, no words in the source
    assert (found["E_4"].scale, found["E_4"].places) == (False, True)
    assert cw.places_of(list(found.values())) == PLACES


@pytest.mark.parametrize(
    ("code", "words", "reason"),
    [
        ("E_2", "How would you describe your pain?", None),
        ("E_2", "How would you describe your pain", "question mark"),
        ("E_2", "How does it feel? Is it sharp?", "one sentence"),
        ("E_2", "Does it feel like pericarditis?", "pericarditis"),
        ("E_2", "Should you see a doctor about the pain?", "doctor"),
        ("E_2", "How would you describe your pain (HP:0012531)?", "code"),
        ("E_3", "On a scale from 0 to 10, how strong is the pain, 10 being the strongest?", None),
        ("E_3", "How strong is the pain?", "0 to 10"),
    ],
)
def test_a_question_is_refused_by_rule_with_its_reason(code, words, reason):
    question = {q.code: q for q in cw.questions(DICTIONARY, FEATURES)}[code]
    problems = cw.question_problems(question, words, CONDITIONS)
    assert (problems == []) if reason is None else any(reason in p for p in problems)


@pytest.mark.parametrize(
    ("source", "words", "place", "reason"),
    [
        (("heartbreaking", "déchirante"), "tearing", False, None),
        (("heartbreaking", "déchirante"), "tearing?", False, "question mark"),
        (("heartbreaking", "déchirante"), "a tearing pain like in pneumonia", False, "pneumonia"),
        (("heartbreaking", "déchirante"), "a tearing pain that comes and goes all day long", False, "long"),
        (("iliac wing(R)", "aile iliaque(D)"), "top of the right hip bone", True, None),
        (("iliac wing(R)", "aile iliaque(D)"), "top of the hip bone", True, "right"),
        (("iliac wing(L)", "aile iliaque(G)"), "top of the right hip bone", True, "left"),
        (("lower chest", "bas du thorax"), "lower part of the chest", True, None),
    ],
)
def test_an_answer_is_refused_by_rule_with_its_reason(source, words, place, reason):
    problems = cw.answer_problems(source, words, CONDITIONS, place=place)
    assert (problems == []) if reason is None else any(reason in p for p in problems)


def _client(payloads, asked):
    def create(**kwargs):
        asked.append(kwargs)
        text = json.dumps(payloads.pop(0))
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=text)], stop_reason="end_turn", stop_details=None,
            model="claude-opus-5-5", _request_id="req_test", usage=None,
        )  # fmt: skip

    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))


def test_the_provider_asks_for_the_wording_and_refuses_what_it_was_not_given():
    asked: list[dict] = []
    good = {
        "questions": [{"id": "f.character", "question": "How does the pain feel?", "answers": [{"answer": "V_71", "words": "tearing"}]}],
        "places": [{"answer": "V_1", "words": "right hip"}],
    }  # fmt: skip
    provider = ap.AnthropicProvider(ALLOWED, client=_client([good, {"questions": [{"id": "f.other", "question": "x?", "answers": []}], "places": []}], asked))  # fmt: skip
    questions = [{"id": "f.character", "question_en": "Characterize your pain:", "answers": [{"answer": "V_71"}]}]
    places = [{"answer": "V_1", "en": "iliac wing(R)", "fr": "aile iliaque(D)"}]
    assert provider.word_choices(questions, places) == (
        {"f.character": ("How does the pain feel?", {"V_71": "tearing"})},
        {"V_1": "right hip"},
    )
    assert json.loads(asked[0]["messages"][0]["content"]) == {"questions": questions, "places": places}
    assert asked[0]["system"] == ap.CHOICE_SYSTEM
    with pytest.raises(ap.RewordError):  # a question it was not given
        provider.word_choices(questions, places)


def test_the_provider_reads_each_line_as_the_places_it_names_and_refuses_an_unknown_place():
    asked: list[dict] = []
    answers = [
        {"lines": [{"line": 0, "places": ["V_1"]}, {"line": 1, "places": []}]},
        {"lines": [{"line": 0, "places": ["V_9"]}]},
    ]
    provider = ap.AnthropicProvider(ALLOWED, client=_client(answers, asked))
    places = [{"answer": "V_1", "en": "iliac wing(R)", "fr": "aile iliaque(D)"}]
    assert provider.match_places(["It is here: right hip.", "It is here: nowhere I know."], places) == [{"V_1"}, set()]
    assert asked[0]["system"] == ap.PLACE_SYSTEM
    with pytest.raises(ap.RewordError):
        provider.match_places(["It is here: right hip."], places)


def test_without_online_the_command_counts_and_sends_nothing():
    db = _db()
    report = cw.run(db, None, DICTIONARY, FEATURES, CONDITIONS, online=False)
    assert report == {"questions": 3, "with_words": 0, "to_write": 3, "requests": 0}


def _db():
    from feeltriva_api.db import Database
    from feeltriva_api.models import Base, Feature

    db = Database("sqlite://")
    Base.metadata.create_all(db.engine)
    with db.transaction(None, role="migration") as tx:
        for code, feature_id in FEATURES.items():
            tx.add(Feature(feature_id=feature_id, preferred_name=code, kind="symptom", value_type="boolean"))
    return db


def test_online_what_passes_is_stored_what_fails_is_set_aside_and_every_request_is_counted(monkeypatch, tmp_path):
    from feeltriva_api.models import ChoiceWords

    db = _db()
    monkeypatch.setattr(cw, "REPORT_DIR", tmp_path)

    class StandIn:
        version = "stand-in:model"

        def word_choices(self, questions, places):
            if not questions:  # the second request: the places
                words = {code: f"spot {code} on the right" for code in PLACES}
                words["V_2"] = "spot two"  # no side: refused by rule
                return {}, words
            assert [q["id"] for q in questions] == ["f.character", "f.intensity", "f.where"] and places == []
            return {
                "f.character": ("How does the pain feel?", {"V_71": "tearing", "V_181": "like pneumonia"}),
                "f.intensity": ("How strong is the pain?", {}),  # no 0 to 10: refused by rule
                "f.where": ("Where do you feel the pain?", {}),
            }, {}

        def match_places(self, lines, places):
            assert len(lines) == len(PLACES) - 1  # the place refused by rule is not read back
            return [{"V_0"} if "V_3 " in line else {line.split("spot ")[1].split(" ")[0]} for line in lines]

    report = cw.run(db, StandIn(), DICTIONARY, FEATURES, CONDITIONS, online=True)
    assert report["requests"] == 3  # the questions, the places, the reading back
    assert (report["written"], report["answers_set_aside"], report["questions_set_aside"]) == (2, 3, 1)
    with db.transaction(None) as tx:
        character, where = tx.get(ChoiceWords, "f.character"), tx.get(ChoiceWords, "f.where")
        assert (character.question, character.answers) == ("How does the pain feel?", {"V_71": "tearing"})
        assert (character.written_by, len(where.answers)) == ("stand-in:model", len(PLACES) - 2)
        assert "V_2" not in where.answers and "V_3" not in where.answers  # by rule; read back as another place
        assert tx.get(ChoiceWords, "f.intensity") is None
    aside = json.loads((tmp_path / "set_aside.json").read_text())
    assert {item["id"] for item in aside} == {"f.intensity", "f.character:V_181", "places:V_2", "places:V_3"}
    again = cw.run(db, None, DICTIONARY, FEATURES, CONDITIONS, online=False)
    assert (again["with_words"], again["to_write"]) == (2, 1)


def test_the_detail_a_question_is_asked_after_is_stored_from_the_dictionary_and_sends_nothing():
    """E2E1f3a (E169): the publisher names the question each one is asked after (`code_question`); a question that
    names itself, or one that is not ours, follows none. Stored beside the wording; a second run changes nothing."""
    from feeltriva_api.models import ChoiceWords

    dictionary = {
        "E_1": {**DICTIONARY["E_1"], "code_question": "E_1"},
        "E_2": {**DICTIONARY["E_2"], "code_question": "E_1"},
        "E_3": {**DICTIONARY["E_3"], "code_question": "E_3"},
        "E_4": {**DICTIONARY["E_4"], "code_question": "E_9"},
    }
    assert cw.follows(dictionary, FEATURES) == {"f.character": "f.fever", "f.intensity": None, "f.where": None}
    db = _db()
    with db.transaction(None, role="migration") as tx:
        for feature_id in ("f.character", "f.intensity"):
            tx.add(ChoiceWords(feature_id=feature_id, question="x?", answers={}, written_by="stand-in"))
    assert cw.store_follows(db, cw.follows(dictionary, FEATURES)) == 1  # f.where has no wording: nothing to add it to
    assert cw.store_follows(db, cw.follows(dictionary, FEATURES)) == 0
    with db.transaction(None) as tx:
        assert [tx.get(ChoiceWords, f).follows for f in ("f.character", "f.intensity")] == ["f.fever", None]
