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

/** Draft About / Privacy / Terms / Contact content, clearly marked as draft. In the live service the privacy page is
 * the text the owner approved (E2E1d), read from the service. */
export function InfoDialog({ page, onClose }: InfoDialogProps) {
  const { config } = useServices();
  if (page === 'privacy' && config.serviceMode === 'http') {
    return <PrivacyDetailsDialog apiBaseUrl={config.apiBaseUrl} onClose={onClose} />;
  }
  const content = INFO_PAGES.find((item) => item.id === page);
  return (
    <Dialog
      open={content !== undefined}
      onOpenChange={(open) => {
        if (!open) onClose();
      }}
      title={content?.title ?? ''}
      description="Draft content. Final wording has not been supplied or reviewed."
      footer={<Button onClick={onClose}>Close</Button>}
    >
      <StatusBadge tone="attention">Draft</StatusBadge>
      <div className="mt-3 space-y-3 text-ink-secondary">
        {content?.paragraphs.map((paragraph) => (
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
