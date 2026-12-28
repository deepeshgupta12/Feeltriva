import type { CandidateView } from '@/state/selectors';

import { SourceList } from './SourceList';
import { Sheet } from './ui/Sheet';
import { SampleTag } from './ui/StatusBadge';
import { useSampleContent } from '@/state/sample';

interface EvidenceDrawerProps {
  /** The explanation whose supporting information is shown; null closes the drawer. */
  view: CandidateView | null;
  onClose: () => void;
  showInternalDetail?: boolean;
}

/** Supporting information for one possible explanation: right drawer on desktop, bottom sheet on phones. */
export function EvidenceDrawer({ view, onClose, showInternalDetail = false }: EvidenceDrawerProps) {
  const sample = useSampleContent();
  return (
    <Sheet
      open={view !== null}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title="Supporting information"
      description={view ? `For: ${view.candidate.name}` : undefined}
      side="responsive"
    >
      {view ? (
        <div className="space-y-4">
          {sample ? <SampleTag>Design demo · Sample information</SampleTag> : null}
          {/* BUG-093 (the owner's decision of 2026-12-28): no link to a condition page that would repeat the card's
              "About this condition". */}
          <SourceList evidence={view.evidence} showInternalDetail={showInternalDetail} defaultOpen />
        </div>
      ) : null}
    </Sheet>
  );
}
