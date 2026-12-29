import { BookOpenText, ExternalLink } from 'lucide-react';

import type { Evidence } from '@/api/types';
import { safeExternalUrl } from '@/lib/format';

import { observationLabel, type CandidateView } from '@/state/selectors';

import { Button } from './ui/Button';
import { LINK_CLASSES } from './ui/buttonStyles';
import { SampleTag } from './ui/StatusBadge';
import { useSampleContent } from '@/state/sample';

interface PossibilityCardProps {
  view: CandidateView;
  onViewEvidence: () => void;
  /** The result this card belongs to is out of date; its actions are disabled. */
  stale?: boolean;
  /** The first card in the service's order: named the closest match to what the person described (M5.8c). */
  closest?: boolean;
}

function DetailList({ title, items, emptyText }: { title: string; items: string[]; emptyText: string }) {
  return (
    <div>
      <h4 className="font-display text-base font-bold text-ink">{title}</h4>
      {items.length > 0 ? (
        <ul className="mt-1 list-disc space-y-0.5 pl-5 text-ink-secondary">
          {items.map((item, index) => (
            <li key={`${item}-${index}`}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="mt-1 text-ink-secondary">{emptyText}</p>
      )}
    </div>
  );
}

/**
 * One possible explanation supplied by the assessment service. The first is headed "The closest
 * match to what you described", the others "Possible explanation"; none says "you have" it, and
 * none carries a probability, score or ranking bar: the service does not provide one and the
 * interface must not suggest one.
 */
export function PossibilityCard({ view, onViewEvidence, stale = false, closest = false }: PossibilityCardProps) {
  const sample = useSampleContent();
  const { candidate } = view;
  // The owner's audits of 2026-12-28: the reviewed description, and an explanation written by the model, each with the
  // sources the service names for it. A source is never inferred by comparing texts.
  const byId = (id: string) => view.evidence.find((item) => item.evidence_id === id);
  const generated = candidate.generated_explanation;
  const description = candidate.description ?? (generated ? undefined : candidate.explanation);
  const described = candidate.description_evidence_id ? byId(candidate.description_evidence_id) : undefined;
  return (
    <article className="rounded-card border border-line bg-surface p-5 sm:p-6">
      <div className="flex flex-wrap items-center gap-2">
        <p className="text-sm font-semibold uppercase tracking-wide text-ink-secondary">
          {closest ? 'The closest match to what you described' : 'Possible explanation'}
        </p>
        {sample ? <SampleTag>Sample · not a real condition</SampleTag> : null}
      </div>
      <h3 className="mt-1.5 font-display text-xl font-bold text-ink">{candidate.name}</h3>
      {description ? (
        <section className="mt-3" aria-labelledby={`about-${candidate.disease_id}`}>
          <h4 id={`about-${candidate.disease_id}`} className="font-display text-base font-bold text-ink">
            About this condition
          </h4>
          <p className="mt-1 text-ink-secondary">{description}</p>
          {described ? (
            <SourceLine item={described} />
          ) : (
            <p className="mt-1 text-sm text-ink-secondary">No source was named for this description.</p>
          )}
        </section>
      ) : (
        // E208: a description withheld after the owner's source review is sent as none.
        <section className="mt-3" aria-labelledby={`about-${candidate.disease_id}`}>
          <h4 id={`about-${candidate.disease_id}`} className="font-display text-base font-bold text-ink">
            About this condition
          </h4>
          <p className="mt-1 text-ink-secondary">No reliable description of this condition is available yet.</p>
        </section>
      )}
      {generated ? (
        <section className="mt-3" aria-labelledby={`why-${candidate.disease_id}`}>
          <h4 id={`why-${candidate.disease_id}`} className="font-display text-base font-bold text-ink">
            Why this might match
          </h4>
          <p className="mt-1 text-ink-secondary">{generated.text}</p>
          <p className="mt-1 text-sm text-ink-secondary">
            Written automatically from the sources below and checked against them; not reviewed by a clinician.
          </p>
          {generated.evidence_ids.map((id) => {
            const item = byId(id);
            return item ? <SourceLine key={id} item={item} /> : null;
          })}
        </section>
      ) : null}

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <DetailList title="Details that fit" items={view.fits.map(observationLabel)} emptyText="None listed." />
        <DetailList
          title="Details that need clarification"
          items={view.needsClarification.map(observationLabel)}
          emptyText="None listed."
        />
      </div>

      <div className="mt-5">
        <Button
          variant="secondary"
          size="sm"
          onClick={onViewEvidence}
          disabled={stale}
          icon={<BookOpenText aria-hidden="true" className="size-4 shrink-0" />}
          aria-label={`View supporting information for ${candidate.name}`}
        >
          View supporting information
        </Button>
      </div>
    </article>
  );
}

function SourceLine({ item }: { item: Evidence }) {
  const url = safeExternalUrl(item.source_url);
  return url ? (
    <a
      href={url}
      target="_blank"
      rel="noopener noreferrer"
      className={`mt-1 flex min-h-11 items-center gap-1.5 text-sm ${LINK_CLASSES}`}
    >
      <ExternalLink aria-hidden="true" className="size-4 shrink-0" />
      <span>Source: {item.source_title} (opens in a new tab)</span>
    </a>
  ) : (
    <p className="mt-1 text-sm text-ink-secondary">Source: {item.source_title} (no link was supplied)</p>
  );
}
