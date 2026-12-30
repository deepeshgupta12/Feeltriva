"""The owner's independent tests of be9c47b (2026-12-30), kept as written; only this note, the skip when this machine lacks the data
they read, and the expected-failure mark on the signs-first gate were added (it records the variant's rejection: it loses one handoff). Assertions unchanged.

Independent offline checks for Feeltriva be9c47b.
Run with the project interpreter from the repository root using python -m pytest.
Temporary files only. The provider and HTTP transport are blocked or replaced for all tests.
"""

import json
import socket
from types import SimpleNamespace

import pytest

from evaluations import consultation as q
from evaluations import extraction_online as e
from evaluations import histories as h
from evaluations import selection_experiments as s

_DATA = [
    q.SERVING,
    q.OUT / "withheld.json",
    h.KEPT / "product.json",
    h.KEPT / "signs-first.json",
    h.KEPT / "minimum-two.json",
]
if not all(p.exists() for p in _DATA):
    pytest.skip(
        "needs the local serving bundle, the kept frozen run and the complete-history runs", allow_module_level=True
    )


@pytest.fixture(autouse=True)
def no_external_calls(monkeypatch):
    def reject(*args, **kwargs):
        raise AssertionError("Network disabled in this test")

    monkeypatch.setattr(socket.socket, "connect", reject)
    monkeypatch.setattr(socket.socket, "connect_ex", reject)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.xfail(
    strict=True,
    reason="E212: signs-first loses df1c052be914fd0b on the complete histories; rejected for activation (the owner's decision)",
)
def test_signs_first_cannot_ship_with_a_lost_handoff():
    """A failing gate rejects this experiment. Keep the product unchanged."""
    base = load(h.KEPT / "product.json")
    variant = load(h.KEPT / "signs-first.json")
    assert base["cases"] == variant["cases"]
    lost = []
    for x, y in zip(base["results"], variant["results"], strict=True):
        assert x["case_id"] == y["case_id"]
        if s.RANK.get(y.get("urgency"), 0) < s.RANK.get(x.get("urgency"), 0):
            lost.append((x["case_id"], x["urgency"], y.get("urgency")))
    assert not lost, lost


def test_every_shared_alternative_group_counted(tmp_path, monkeypatch):
    monkeypatch.setattr(s, "_CACHE", {})
    groups = s._alternatives(q._bundle())
    runs = load(q.OUT / "withheld.json")["results"]
    pairs = set()
    for row in runs:
        seen = set()
        for question in row["questions"]:
            key = question["feature"]
            if question["reason"] == "safety" and key:
                for group in groups:
                    if key in group:
                        pairs.update((f, key) for f in seen & group if f != key)
            seen.add(key)
    out = tmp_path / "alternatives.md"
    s.alternatives_review(out)
    count = sum(line.endswith("| pending |") for line in out.read_text().splitlines())
    assert count == len(pairs), (count, len(pairs))


def test_minimum_two_report_uses_its_own_bundle(tmp_path, monkeypatch):
    d = load(h.KEPT / "minimum-two.json")
    expected = h.layers(d["results"], s.minimum_two(q._bundle()))
    key = next(k for k in expected if k.startswith("3. routine"))
    report = tmp_path / "layers.md"
    monkeypatch.setattr(h, "KEPT", tmp_path)
    (tmp_path / "minimum-two.json").write_text(json.dumps(d))
    h.main(["--report", str(report)])
    actual = next(line for line in report.read_text().splitlines() if key in line)
    assert expected[key] in actual


def test_extraction_uses_frozen_reference_ids():
    frozen = {
        c["messages"][0]: c["truth"] for c in load(q.OUT / "withheld.json")["cases"] if c["kind"] == "natural complaint"
    }
    items = [c for c in e.cases(q._bundle()) if c["id"].startswith("natural-")]
    assert len(items) == len(frozen) == 16
    assert [c["id"] for c in items if set(c["named"]) != set(frozen[c["text"]])] == []


def test_presence_is_not_inferred_from_an_id_alone(tmp_path, monkeypatch):
    from feeltriva_api import container
    from feeltriva_llm import ExtractedObservation, ExtractionResult

    items = e.cases(q._bundle())[:1]

    class Fake:
        calls = []

        def extract(self, message, vocabulary):
            self.calls.append(dict(input_tokens=1, output_tokens=1))
            return ExtractionResult(
                (ExtractedObservation(items[0]["named"][0], 0, len(message), message, "absent"),), "fake"
            )

    monkeypatch.setattr(e, "cases", lambda bundle: items)
    monkeypatch.setattr(container, "build_extractor", lambda settings: Fake())
    monkeypatch.setattr(e, "KEPT", tmp_path / "output")
    prices = tmp_path / "prices.json"
    prices.write_text(json.dumps(dict(input=1, output=1, cache_read=1, cache_write_5m=1, cache_write_1h=1)))
    e.main(["--online", "--prices", str(prices), "--max-usd", "1"])
    report = load(next(e.KEPT.glob("*.json")))
    assert report["online"]["read"] == 0


@pytest.mark.parametrize("scenario", ["model_prices", "too_small", "unknown_cache_price", "nonfinite"])
def test_spending_guard(tmp_path, monkeypatch, scenario):
    """All calls resolve to an in-process fake. The price numbers are invented."""
    from feeltriva_api import container
    from feeltriva_api.settings import Settings

    calls = []

    class Fake:
        def extract(self, message, vocabulary):
            calls.append(dict(input_tokens=10000, output_tokens=500, cache_write_1h_input_tokens=1000))
            return SimpleNamespace(observations=())

    fake = Fake()
    fake.calls = calls
    monkeypatch.setattr(container, "build_extractor", lambda settings: fake)
    monkeypatch.setattr(e, "KEPT", tmp_path / "output")
    prices = tmp_path / "prices.json"
    rate = dict(input=1, output=1, cache_read=1, cache_write_5m=1, cache_write_1h=1)
    if scenario == "unknown_cache_price":
        rate.pop("cache_write_1h")
    if scenario == "model_prices":
        rate = {"per_million_tokens": {Settings().llm_model_id: rate}}
    prices.write_text(json.dumps(rate))
    cap = "nan" if scenario == "nonfinite" else "0.001"
    try:
        e.main(["--online", "--prices", str(prices), "--max-usd", cap])
    except (SystemExit, ValueError):
        pass
    assert len(calls) == 0, (scenario, len(calls), "first simulated request costs $0.0115")
