"""M4.2: which sources may be used to train a model, and why (the data cards).

The plan row: per source, the origin of its labels, the meaning of its columns, the meaning of a zero and the
permitted use; a source whose rights or meaning are not documented is excluded from training, and the training
configuration refuses it.

What each card says is taken from what this repository has on record, each with its basis: the owner's
decisions (E30, E53, E87), the publisher's documentation of archive 15 (E55), the reviewers' approval of the
column mappings (M2.19, E102), and what M4.2 measured on archive 11 (`archive11.py`). Nothing here is a
clinical judgement. A source becomes eligible when what is missing is put on record, for example the owner's
statement of how a source's labels were assigned (open decision D-O1), and its card is changed with it.

    uv run python -m feeltriva_training.eligibility                         # the cards and the verdicts
    uv run python -m feeltriva_training.eligibility --write docs/DATA_CARDS.md
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]
CARDS_FILE = REPOSITORY / "docs" / "DATA_CARDS.md"


@dataclass(frozen=True)
class Fact:
    """One point of a card: what is on record, whether that is enough for training, and on what basis."""

    said: str
    documented: bool
    basis: str


@dataclass(frozen=True)
class DataCard:
    source: str  # the archive, as the handoff names it
    holds: str
    nature: str
    cases: bool  # whether it holds case rows at all (a label and what was observed)
    rights: Fact
    label_origin: Fact
    column_meanings: Fact
    zero_meaning: Fact
    # Found by measurement; any one of these excludes the source whatever else is on record.
    evidence_against: tuple[str, ...] = ()
    # How it may be used if it is eligible.
    conditions: tuple[str, ...] = ()
    notes: tuple[str, ...] = field(default=())

    def reasons(self) -> list[str]:
        """Why the source may not be used to train a model; empty when it may."""
        why = [] if self.cases else ["it holds no case rows: texts only, no label with what was observed"]
        for name, fact in (
            ("rights", self.rights),
            ("label origin", self.label_origin),
            ("column meanings", self.column_meanings),
            ("meaning of a zero", self.zero_meaning),
        ):
            if not fact.documented:
                why.append(f"{name} not documented: {fact.said}")
        return why + [f"measured: {finding}" for finding in self.evidence_against]

    @property
    def eligible(self) -> bool:
        return not self.reasons()


_OWNER_RIGHTS = Fact(
    "the owner approved its use for all sources on 2026-11-24; no licence was verified",
    True,
    "E87 (the owner's recorded decision on the rights)",
)
_LABELS_UNKNOWN = Fact(
    "how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not known",
    False,
    "open decision D-O1; the files cannot tell",
)
# The owner's answer of 2026-12-03 to "How were the disease labels in archives 12, 14 and 16 assigned (a doctor's
# diagnosis, patients' own report, or generated)?": "Disease labels were as mentioned in the Kaggle database"
# (E135). It says where the labels come from: they are the labels the datasets were published with on Kaggle,
# not labels made or changed afterwards. It does not say how the publishers assigned them. The owner decided that
# this is enough to train on (E135); the card says both.
_LABELS_AS_PUBLISHED = Fact(
    "the labels the dataset was published with on Kaggle, unchanged (the owner); how its publisher assigned them "
    "is not stated, and which Kaggle dataset it is has not been recorded",
    True,
    "E135 (the owner's answer of 2026-12-03, and the owner's decision that it is enough to train on)",
)
_MAPPINGS_APPROVED = Fact(
    "every column is mapped to an item with a kind (symptom, sign, history, risk factor, measurement, other)",
    True,
    "M2.19, E102: approved by the doctor named by the owner, for the whole list at once",
)
_ZERO_OWNER = Fact(
    "a zero is 'asked, and the answer was no', by the owner's statement; the files can neither confirm nor refute it",
    True,
    "E53 (the owner's statement; its scope over all archives is still to be confirmed by the owner, D-Z1)",
)

CARDS: dict[str, DataCard] = {
    "archive 11": DataCard(
        source="archive 11",
        holds="100,000 case rows: one condition label (46 different) and 174 yes/no columns",
        nature="real data, by the owner's statement",
        cases=True,
        rights=_OWNER_RIGHTS,
        label_origin=Fact(
            "how the condition labels were assigned (a clinician's diagnosis, a self-report, a generator) is not "
            "known; the owner decided to train on it and measure the result",
            True,
            'E154 (the owner\'s decision of 2026-12-10: "Add it and measure")',
        ),
        column_meanings=_MAPPINGS_APPROVED,
        zero_meaning=_ZERO_OWNER,
        conditions=(
            "trained and tested alone, in a manifest of its own, never pooled with other sources: a pooled split "
            "would be a new split of the others, whose test partitions were read once already (E154)",
            "what M4.2 measured is reported beside every score of it",
        ),
        notes=(
            "Measured (M4.2), reported beside every score: its labels do not sit on the columns where the same "
            "condition names sit in archives 12 and 16: of the 15 names it shares with archive 16 and the 12 it "
            "shares with archive 12, none has its own name as the closest match there (median rank 76 and 100 of "
            "several hundred), while archives 12 and 16 match each other on the same columns and names "
            "(archive11.py, docs/MODEL_RECORDS.md). Until E154 this excluded it from training.",
            "The supplied baseline was trained on it and is rejected (M4.1). Its two anomalies are explained by "
            "the same measurement (docs/MODEL_RECORDS.md, M4.2).",
        ),
    ),
    "archive 12": DataCard(
        source="archive 12",
        holds="a matrix of 246,945 rows (713 condition names, 377 yes/no columns) and a file of 192,715 rows that "
        "gives cases as lists of terms; M2.7 found that the two files hold the same cases",
        nature="real data, by the owner's statement",
        cases=True,
        rights=_OWNER_RIGHTS,
        label_origin=_LABELS_AS_PUBLISHED,
        column_meanings=_MAPPINGS_APPROVED,
        zero_meaning=Fact(
            "a zero is a term that is not listed for the case, which the owner states means 'asked, and no'",
            True,
            "M2.7 (what the files show) and E53",
        ),
        notes=(
            "Its condition names sit on the same columns as the same names in archive 16 (similarity close to 1 "
            "for 451 of 452 names): the two are not independent sources. M4.3 treats them so.",
        ),
    ),
    "archive 13": DataCard(
        source="archive 13",
        holds="texts about conditions: summaries, causes, symptoms, treatments and text files",
        nature="texts, collected by the owner",
        cases=False,
        rights=_OWNER_RIGHTS,
        label_origin=Fact("not applicable: no case rows", True, "M1.4"),
        column_meanings=Fact("not applicable: no columns of observations", True, "M1.4"),
        zero_meaning=Fact("not applicable", True, "M1.4"),
        notes=("Used as knowledge for review (statements, claims), not as training cases.",),
    ),
    "archive 14": DataCard(
        source="archive 14",
        holds="25,000 case rows with an identifier, age, gender, a list of symptoms in words, a count and a "
        "condition (30 different)",
        nature="real data, by the owner's statement",
        cases=True,
        rights=_OWNER_RIGHTS,
        label_origin=_LABELS_AS_PUBLISHED,
        column_meanings=_MAPPINGS_APPROVED,
        zero_meaning=Fact(
            "a symptom not in a case's list is not recorded, which the owner states means 'asked, and no'",
            True,
            "M2.7 and E53",
        ),
    ),
    "archive 15": DataCard(
        source="archive 15",
        holds="the publisher's DDXPlus release: 610,031 simulated cases with age, sex, a condition (49 different) "
        "and answers to 223 questions (208 yes/no, 15 with other answers)",
        nature="simulated patients, by the publisher's own statement (not real data)",
        cases=True,
        rights=Fact(
            "CC BY 4.0, crediting the publisher",
            True,
            "E55 (the publisher's record, DOI 10.6084/m9.figshare.22687585.v2)",
        ),
        label_origin=Fact(
            "the condition the simulator generated the case from", True, "E55 (the publisher's documentation)"
        ),
        column_meanings=Fact(
            "every column is a question of the publisher's dictionary, with its kind", True, "M2.12, M2.13a, E102"
        ),
        zero_meaning=Fact(
            "an unlisted yes/no question was not experienced, per the publisher's documentation; the 15 questions "
            "that are not yes/no have no 'no'",
            True,
            "M2.12, D-Z1 (closed for archive 15)",
        ),
        conditions=(
            "results on it are results on simulated cases and are described so",
            "the publisher's split is kept: its file `train.csv` holds the publisher's validation set (E55, M4.3)",
            "the 15 questions that are not yes/no are not used as yes/no inputs (M4.3)",
            "the publisher is credited (CC BY 4.0)",
        ),
    ),
    "archive 16": DataCard(
        source="archive 16",
        holds="a matrix of 190,672 rows (820 condition names, 654 columns, some headings repeated), and a "
        "description of each condition",
        nature="real data, by the owner's statement",
        cases=True,
        rights=_OWNER_RIGHTS,
        label_origin=_LABELS_AS_PUBLISHED,
        column_meanings=_MAPPINGS_APPROVED,
        zero_meaning=_ZERO_OWNER,
        notes=(
            "See archive 12: the two agree name by name and are not independent sources.",
            "A file name with 'verified' in it is not an independent clinical validation (the handoff's mapping).",
        ),
    ),
}


class IneligibleSource(ValueError):
    """A training configuration names a source that may not be used to train a model."""


def check_training_sources(sources: Iterable[str]) -> list[str]:
    """The sources of a training configuration, if every one may be used; otherwise IneligibleSource, naming
    each source that may not and why. An empty list, or a source without a card, is refused as well."""
    named = list(sources)
    if not named:
        raise IneligibleSource("a training configuration has to name at least one source")
    refused = []
    for source in named:
        card = CARDS.get(source)
        if card is None:
            refused.append(f"{source}: no data card")
        elif not card.eligible:
            refused.append(f"{source}: " + "; ".join(card.reasons()))
    if refused:
        raise IneligibleSource("not to be used for training: " + " | ".join(refused))
    return named


def eligible_sources() -> list[str]:
    return [name for name, card in CARDS.items() if card.eligible]


def markdown() -> str:
    """The cards as the document `docs/DATA_CARDS.md`, written from this module."""
    lines = [
        "# Data cards: which sources may train a model (M4.2)",
        "",
        "Written by `python -m feeltriva_training.eligibility --write docs/DATA_CARDS.md` from",
        "`pipelines/training/feeltriva_training/eligibility.py`; a test fails when this file and the module differ.",
        "A training configuration that names a source marked *not eligible* is refused.",
        "",
        "| Source | Eligible for training | Why not |",
        "|---|---|---|",
    ]
    for card in CARDS.values():
        lines.append(f"| {card.source} | {'yes' if card.eligible else 'no'} | {'; '.join(card.reasons()) or '—'} |")
    for card in CARDS.values():
        lines += ["", f"## {card.source}", "", f"- **What it holds:** {card.holds}", f"- **Nature:** {card.nature}"]
        for name, fact in (
            ("Rights", card.rights),
            ("Label origin", card.label_origin),
            ("Column meanings", card.column_meanings),
            ("Meaning of a zero", card.zero_meaning),
        ):
            state = "documented" if fact.documented else "**not documented**"
            lines.append(f"- **{name}** ({state}): {fact.said}. Basis: {fact.basis}")
        lines += [f"- **Measured against it:** {finding}" for finding in card.evidence_against]
        lines += [f"- **If used:** {condition}" for condition in card.conditions]
        lines += [f"- **Note:** {note}" for note in card.notes]
        lines.append(f"- **Verdict:** {'eligible' if card.eligible else 'not eligible'}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(prog="feeltriva_training.eligibility")
    parser.add_argument("--write", type=Path, help="write the cards as Markdown to this file")
    args = parser.parse_args()
    if args.write:
        args.write.write_text(markdown())
        print(f"written: {args.write}")
    for card in CARDS.values():
        print(f"{card.source}: {'eligible' if card.eligible else 'not eligible'}")
        for reason in card.reasons():
            print(f"    {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
