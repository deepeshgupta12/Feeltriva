"""Candidate provider boundary.

The only implementation matches reviewer-authored candidate conditions from the loaded
bundle. No statistical model is wired in: the archive-11 baseline scored below the majority
comparator and is rejected for serving. Scores are never exposed to callers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from feeltriva_clinical.bundle import ReleaseBundle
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
    def __init__(self, bundle: ReleaseBundle, *, clinical_mode: bool) -> None:
        self._defs = [c for c in bundle.candidates if not clinical_mode or c.status == "approved"]

    def candidates(self, confirmed: Facts) -> list[CandidateMatch]:
        """The possible explanations the confirmed details satisfy, in the order of E153 and E162: more of the person's
        details first, then more of them linked by a source other than archives 11 and 14, then fewer details the
        person said are not there, then more reviewed sources behind the details that fit, then the name."""
        out = []
        sources, reliable = {}, {}
        for c in self._defs:
            if evaluate(c.condition_ast, confirmed) is not True:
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
            reliable[c.disease_id] = sum(
                c.counts_against is None or f in c.counts_against for f in out[-1].supporting_features
            )
        return sorted(
            out,
            key=lambda m: (
                -len(m.supporting_features),
                -reliable[m.disease_id],
                len(m.conflicting_features),
                -sources[m.disease_id],
                m.name,
            ),
        )
