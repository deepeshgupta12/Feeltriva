import type { Consent } from '@/api/types';
import { INFO_PAGES, type InfoPageId } from '@/content/infoPages';
import { fetchPrivacy } from '@/api/privacy';
import { useAsync } from '@/lib/useAsync';
import { useServices } from '@/state/services';

import { Button } from './ui/Button';
import { Dialog } from './ui/Dialog';
import { StatusBadge } from './ui/StatusBadge';

interface InfoDialogProps {
  page: InfoPageId | null;
  onClose: () => void;
}

/** Draft About / Privacy / Terms / Contact content, clearly marked as draft. In the live service the privacy page and
 * the terms are the texts the owner approved, read from the service, and About and Contact are marked as a test version. */
export function InfoDialog({ page, onClose }: InfoDialogProps) {
  const { config, assessment } = useServices();
  const live = config.serviceMode === 'http';
  if (page === 'privacy' && live) {
    return <PrivacyDetailsDialog apiBaseUrl={config.apiBaseUrl} onClose={onClose} />;
  }
  if (page === 'terms' && live) {
    // BUG-078 (milestone 5): the live service has approved terms; they are shown, not the demo's placeholder.
    return <TermsDialog load={() => assessment.getConsent()} onClose={onClose} />;
  }
  const content = INFO_PAGES.find((item) => item.id === page);
  // BUG-078: the live service's own words are a test version's, not a draft's; the demo's placeholders stay drafts.
  const tested = live && content?.liveParagraphs !== undefined;
  const paragraphs = tested ? content?.liveParagraphs : content?.paragraphs;
  return (
    <Dialog
      open={content !== undefined}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={content?.title ?? ''}
      description={
        tested ? 'Clinical validation is pending.' : 'Draft content. Final wording has not been supplied or reviewed.'
      }
      footer={<Button onClick={onClose}>Close</Button>}
    >
      <StatusBadge tone="attention">{tested ? 'Test version' : 'Draft'}</StatusBadge>
      <div className="mt-3 space-y-3 text-ink-secondary">
        {paragraphs?.map((paragraph) => (
          <p key={paragraph}>{paragraph}</p>
        ))}
      </div>
    </Dialog>
  );
}

function PrivacyDetailsDialog({ apiBaseUrl, onClose }: { apiBaseUrl: string; onClose: () => void }) {
  const { state } = useAsync(`privacy:${apiBaseUrl}`, () => fetchPrivacy(apiBaseUrl));
  const details = state.status === 'loaded' ? state.data : null;
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title="Privacy details"
      description="How Feeltriva handles your personal data."
      footer={<Button onClick={onClose}>Close</Button>}
    >
      {state.status === 'loading' ? <p role="status">Loading the privacy details…</p> : null}
      {state.status !== 'loading' && !details ? (
        <p role="alert">The privacy details could not be loaded. Please try again later.</p>
      ) : null}
      {details ? (
        <div className="space-y-4 text-ink-secondary">
          {details.sections.map((section) => (
            <section key={section.heading}>
              <h3 className="font-display text-base font-bold text-ink">{section.heading}</h3>
              {section.blocks.map((block, index) =>
                block.kind === 'list' ? (
                  // The blocks of a section never change order.
                  <ul key={index} className="mt-1 list-disc space-y-1 pl-5">
                    {(block.items ?? []).map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                ) : (
                  <p key={index} className="mt-1">
                    {block.text}
                  </p>
                ),
              )}
            </section>
          ))}
        </div>
      ) : null}
    </Dialog>
  );
}

function TermsDialog({ load, onClose }: { load: () => Promise<Consent>; onClose: () => void }) {
  const { state } = useAsync('terms:live', load);
  const terms = state.status === 'loaded' ? state.data : null;
  return (
    <Dialog
      open
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={terms?.title ?? 'Terms'}
      description="The terms you agree to before a check starts."
      footer={<Button onClick={onClose}>Close</Button>}
    >
      {state.status === 'loading' ? <p role="status">Loading the terms…</p> : null}
      {state.status !== 'loading' && !terms ? (
        <p role="alert">The terms could not be loaded. Please try again later.</p>
      ) : null}
      {terms ? (
        <div className="space-y-4 text-ink-secondary">
          {terms.sections.map((section) => (
            <section key={section.heading}>
              <h3 className="font-semibold text-ink">{section.heading}</h3>
              {section.paragraphs.map((paragraph) => (
                <p key={paragraph} className="mt-1">
                  {paragraph}
                </p>
              ))}
            </section>
          ))}
        </div>
      ) : null}
    </Dialog>
  );
}
