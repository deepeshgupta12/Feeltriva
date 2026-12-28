"""Candidate provider boundary.

The only implementation matches reviewer-authored candidate conditions from the loaded
bundle. No statistical model is wired in: the archive-11 baseline scored below the majority
comparator and is rejected for serving. Scores are never exposed to callers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from feeltriva_clinical.bundle import CandidateDef, ReleaseBundle
from feeltriva_clinical.rules import Facts, evaluate, referenced_features


@dataclass(frozen=True)
class CandidateMatch:
    disease_id: str
    name: str
    explanation: str
    evidence_ids: tuple[str, ...]
    supporting_features: tuple[str, ...]
    conflicting_features: tuple[str, ...]


class CandidateProvider(Protocol):
    def candidates(self, confirmed: Facts) -> list[CandidateMatch]: ...


class BundleCandidateProvider:
    def __init__(self, bundle: ReleaseBundle, *, clinical_mode: bool, alike: dict[str, str] | None = None) -> None:
        self._defs = [c for c in bundle.candidates if not clinical_mode or c.status == "approved"]
        # Milestone 4B: concepts shown in the same words, counted once (`feeltriva_clinical.engine.standing_groups`).
        self._alike = alike or {}

    def candidates(self, confirmed: Facts) -> list[CandidateMatch]:
        """The possible explanations the confirmed details satisfy, in the order of E153 and E162: more of the person's
        details first, then more of them linked by a source other than archives 11 and 14, then fewer details the
        person said are not there, then more reviewed sources behind the details that fit, then the name."""
        out = []
        sources, reliable = {}, {}
        for c in self._defs:
            if not self._satisfied(c, confirmed):
                continue
            refs = list(dict.fromkeys(referenced_features(c.condition_ast)))
            out.append(
                CandidateMatch(
                    c.disease_id,
                    c.name,
                    c.explanation,
                    tuple(c.evidence_ids),
                    tuple(f for f in refs if confirmed.presence.get(f) == "present"),
                    tuple(
                        f
                        for f in refs
                        if confirmed.presence.get(f) == "absent"
                        and (c.counts_against is None or f in c.counts_against)  # E160
                    ),
                )
            )
            sources[c.disease_id] = len({s for f in out[-1].supporting_features for s in c.link_sources.get(f, [])})
            # E162: of the details that fit, those a source other than archives 11 and 14 links (as for a "no", E160)
            reliable[c.disease_id] = len(
                {
                    self._key(f, confirmed)
                    for f in out[-1].supporting_features
                    if c.counts_against is None or f in c.counts_against
                }
            )
        return sorted(
            out,
            key=lambda m: (
                -len({self._key(f, confirmed) for f in m.supporting_features}),
                -reliable[m.disease_id],
                len(m.conflicting_features),
                -sources[m.disease_id],
                m.name.lower(),  # milestone 5: names are shown with capitals; the order stays that of the stored names
            ),
        )

    def _key(self, feature: str, confirmed: Facts) -> str:
        """Concepts shown alike, or read from one expression of the person (`Facts.same_expression`), count once."""
        feature = confirmed.same_expression.get(feature, feature)
        return self._alike.get(feature, feature)

    def _satisfied(self, candidate: CandidateDef, confirmed: Facts) -> bool:
        """Whether the confirmed details meet the condition; for a count of details, concepts shown alike count once."""
        ast = candidate.condition_ast
        if ast.get("op") == "at_least" and (self._alike or confirmed.same_expression):
            present = {self._key(f, confirmed) for f in ast["features"] if confirmed.presence.get(f) == "present"}
            return len(present) >= ast["n"]
        return evaluate(ast, confirmed) is True
