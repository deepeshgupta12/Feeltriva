import { Download, Trash2 } from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router';

import { forgetDevSubject } from '@/api/http/auth';
import { ConfirmDialog } from '@/components/ConfirmDialog';
import { InfoDialog } from '@/components/InfoDialog';
import { PageHeading } from '@/components/PageHeading';
import { Button } from '@/components/ui/Button';
import { LINK_CLASSES } from '@/components/ui/buttonStyles';
import { Dialog } from '@/components/ui/Dialog';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { Switch } from '@/components/ui/Switch';
import { formatDateTime } from '@/lib/format';
import { loadPage } from '@/lib/pageLoad';
import { useRegistryEntries, usePageMeta } from '@/state/hooks';
import { browserStorage } from '@/state/preferences';
import { usePreferences } from '@/state/preferencesContext';
import { currentObservations, observationLabel } from '@/state/selectors';
import type { RegistryEntry } from '@/state/SessionRegistry';
import { useServices } from '@/state/services';

function SettingsSection({
  id,
  title,
  badge,
  children,
}: {
  id: string;
  title: string;
  badge?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section aria-labelledby={id} className="rounded-card border border-line bg-surface p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id={id} className="font-display text-xl font-bold text-ink">
          {title}
        </h2>
        {badge}
      </div>
      <div className="mt-3 space-y-3 text-ink-secondary">{children}</div>
    </section>
  );
}

function isActive(entry: RegistryEntry): boolean {
  return entry.controller.getSnapshot().session !== null;
}

/** Plain description of what an export would contain, built from what is in memory. */
function exportPreview(entries: readonly RegistryEntry[]): string {
  if (entries.length === 0) {
    return 'There are no assessments in this visit, so an export would be empty.';
  }
  return entries
    .map((entry) => {
      const snapshot = entry.controller.getSnapshot();
      const observations = currentObservations(snapshot.session);
      const lines = [
        // The title is the one the person gave the check, if any; nothing is made up from what they reported.
        `${snapshot.session?.title ?? 'Symptom check'} · ${formatDateTime(entry.createdAt)}`,
        `  State: ${snapshot.session?.state ?? 'unknown'}`,
        `  Saved details (${observations.length}):`,
        ...observations.map((observation) => `    - ${observationLabel(observation)} [${observation.presence}]`),
        `  Result: ${snapshot.assessment ? snapshot.assessment.status : 'none'}`,
        `  Summary prepared: ${snapshot.summary ? 'yes' : 'no'}`,
      ];
      return lines.join('\n');
    })
    .join('\n\n');
}

export function PrivacyPage() {
  usePageMeta('Privacy settings', { noindex: true });
  const { historyEnabled, setHistoryEnabled, trainingConsent, setTrainingConsent } = usePreferences();
  const { mock, config, assessment, registry } = useServices();
  const [forgetOpen, setForgetOpen] = useState(false);
  const [privacyOpen, setPrivacyOpen] = useState(false);
  const entries = useRegistryEntries();
  const active = entries.filter(isActive);

  const [exportOpen, setExportOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [outcome, setOutcome] = useState<{ deleted: number } | { failed: string } | null>(null);

  // BUG-080 and the owner's audit of 2026-12-24: whether the person has any conversation, kept in the list or not; the
  // service itself deletes them all, however many. "Nothing to delete" is said only when the service has said so.
  const [listing, setListing] = useState<'loading' | 'ready' | 'unavailable'>('loading');
  const [hasAny, setHasAny] = useState(false);
  const [reading, setReading] = useState(0);
  useEffect(() => {
    let superseded = false;
    assessment.listSessions({ includeUnsaved: true }).then(
      (sessions) => {
        if (superseded) return;
        setHasAny(sessions.length > 0);
        setListing('ready');
      },
      () => {
        if (!superseded) setListing('unavailable');
      },
    );
    return () => {
      superseded = true;
    };
  }, [assessment, reading]);
  const nothingToDelete = listing === 'ready' && !hasAny;
  const checkAgain = () => {
    setListing('loading');
    setReading((value) => value + 1);
  };

  const deleteAll = async () => {
    setDeleting(true);
    setOutcome(null);
    try {
      const { deleted } = await assessment.deleteAllSessions();
      // The checks this visit held a view of are gone with them: every page forgets them.
      for (const entry of entries) registry.forget(entry.controller.sessionId);
      setOutcome({ deleted });
    } catch {
      // Part may have been deleted before the failure: nothing is claimed either way.
      setOutcome({
        failed:
          'Not every conversation could be deleted, or we couldn’t confirm it. Some may already be deleted. Please try again.',
      });
    }
    setDeleting(false);
    setDeleteOpen(false);
    checkAgain();
  };

  return (
    <div className="mx-auto w-full max-w-[860px] px-4 py-6 sm:px-6 sm:py-10">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <PageHeading>Privacy</PageHeading>
          <p className="mt-1 text-ink-secondary">
            Choose what is kept, see what an export would contain, and delete your assessments.
          </p>
        </div>
        {mock ? <StatusBadge tone="attention">Draft policy</StatusBadge> : null}
      </div>

      {mock ? (
        <p className="mt-4 rounded-card border border-attention/30 bg-attention-soft p-4 text-attention">
          Final privacy and retention policies have not been supplied. The descriptions on this page are drafts and are
          not commitments.
        </p>
      ) : (
        // E2E1d: in the live service, the privacy details the owner approved.
        <p className="mt-4">
          <button type="button" onClick={() => setPrivacyOpen(true)} className={`min-h-11 text-left ${LINK_CLASSES}`}>
            Read the privacy details
          </button>
        </p>
      )}

      <div className="mt-6 space-y-4">
        <SettingsSection id="history-heading" title="Saved history">
          <Switch
            label="Keep new assessments under Saved summaries"
            description={
              mock
                ? 'Optional. In this demo, history lives in this page’s memory only and is cleared on reload.'
                : 'Optional, and off unless you turn it on. A check you start while this is on is kept in your list, so that you can find it again.'
            }
            checked={historyEnabled}
            onCheckedChange={setHistoryEnabled}
          />
          <p>
            Turning this off stops new assessments from being listed. It does not delete assessments that already exist;
            use the delete controls below for that.{' '}
            <Link to="/history" className={LINK_CLASSES}>
              View saved summaries
            </Link>
          </p>
          {config.devAuth ? (
            <>
              <p>
                There is no sign-in yet. Until there is, this browser is remembered as one anonymous visitor, so that
                the checks you keep are still listed when you come back. What is remembered is a random name; nothing
                you entered is stored in the browser.
              </p>
              <Button variant="secondary" size="sm" onClick={() => setForgetOpen(true)}>
                Forget this browser
              </Button>
            </>
          ) : null}
        </SettingsSection>

        <SettingsSection
          id="retention-heading"
          title="How long information is kept"
          badge={mock ? <StatusBadge tone="attention">Draft</StatusBadge> : undefined}
        >
          {mock ? (
            <>
              <p>
                <strong className="font-semibold text-ink">In this demo:</strong> sample sessions exist only in this
                page’s memory. Reloading or closing the page clears them. Health details are not written to browser
                storage.
              </p>
              <p>
                <strong className="font-semibold text-ink">In the live service:</strong> what is kept, and for how long,
                is written in the terms you agree to before a check starts.
              </p>
            </>
          ) : (
            <p>
              A conversation is kept for 30 days and then deleted; you can delete it sooner below. The privacy details
              say what else is kept, and for how long.
            </p>
          )}
        </SettingsSection>

        <SettingsSection id="export-heading" title="Export your information">
          <p>
            {mock
              ? 'Preview what an export would contain. The demo shows a preview only; it does not create or send a file.'
              : 'Preview what an export of this visit would contain. An export file is not available yet; nothing is downloaded or sent.'}
          </p>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => setExportOpen(true)}
            icon={<Download aria-hidden="true" className="size-4 shrink-0" />}
          >
            Preview export
          </Button>
        </SettingsSection>

        <SettingsSection id="delete-heading" title="Delete assessments">
          <p>
            Deleting asks the service to remove an assessment’s details, answers, results and summary. Deletion is
            queued and may take time. Copies in backups may be kept for a limited period under the retention policy;
            immediate removal from every backup is not promised.
          </p>
          <p>Deleting an assessment is also how you take back your agreement to the terms for it.</p>
          <Button
            variant="danger"
            size="sm"
            disabled={nothingToDelete}
            onClick={() => setDeleteOpen(true)}
            icon={<Trash2 aria-hidden="true" className="size-4 shrink-0" />}
          >
            Delete all my conversations
          </Button>
          {listing === 'loading' ? (
            <p role="status" className="text-sm">
              Checking your conversations…
            </p>
          ) : null}
          {listing === 'unavailable' ? (
            <>
              <p className="text-sm">We couldn’t check your conversations just now.</p>
              <Button variant="secondary" size="sm" onClick={checkAgain}>
                Check again
              </Button>
            </>
          ) : null}
          {nothingToDelete ? <p className="text-sm">There are no conversations to delete.</p> : null}
          {outcome && 'deleted' in outcome ? (
            <p role="status" className="font-medium text-ink">
              {outcome.deleted === 1 ? '1 conversation was' : `${outcome.deleted} conversations were`} queued for
              deletion.
            </p>
          ) : null}
          {outcome && 'failed' in outcome ? (
            <p role="alert" className="font-medium text-urgent">
              {outcome.failed}
            </p>
          ) : null}
        </SettingsSection>

        <SettingsSection id="training-heading" title="Helping improve Feeltriva">
          {mock ? (
            <>
              <Switch
                label="Allow my information to be used to improve the service"
                description="Separate from using the symptom check, and off unless you turn it on."
                checked={trainingConsent}
                onCheckedChange={setTrainingConsent}
              />
              <p>
                The choice is recorded with each check you start from now on, and you are asked again on the first step
                of a new check. It does not change a check you have already started. In the demo it has no effect:
                nothing you enter is used for training or analysis, whichever way it is set.
              </p>
            </>
          ) : (
            // E2E1d (E156): under the terms of version 2, improving Feeltriva is part of the terms; a switch here
            // would change nothing.
            <p>
              Your conversations are used to improve Feeltriva, as the terms you agreed to say: only a copy without what
              could identify you is used. There is nothing to turn on or off; to take back your agreement for a
              conversation, delete it above.
            </p>
          )}
        </SettingsSection>
      </div>

      <InfoDialog page={privacyOpen ? 'privacy' : null} onClose={() => setPrivacyOpen(false)} />
      <ConfirmDialog
        open={forgetOpen}
        onOpenChange={setForgetOpen}
        title="Forget this browser?"
        description="You will start over as a new visitor. The checks you kept will no longer be listed here; they stay on the service until they are 30 days old. To remove them now, delete them first."
        confirmLabel="Forget this browser"
        destructive
        onConfirm={() => {
          forgetDevSubject(browserStorage());
          // A new page load is a new visitor, and it clears what this page held in memory.
          loadPage('/');
        }}
      />

      <Dialog
        open={exportOpen}
        onOpenChange={setExportOpen}
        title="Export preview"
        description="What an export of this visit would contain. Nothing is downloaded or sent."
        size="lg"
        footer={<Button onClick={() => setExportOpen(false)}>Close</Button>}
      >
        <pre className="whitespace-pre-wrap rounded-control border border-line bg-page p-4 font-mono text-sm text-ink">
          {exportPreview(active)}
        </pre>
      </Dialog>

      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={(open) => {
          if (!deleting) setDeleteOpen(open);
        }}
        title="Delete all your conversations?"
        description="Every conversation you have will be queued for deletion, including any you didn’t keep in your list. This can’t be undone."
        confirmLabel="Delete all"
        destructive
        pending={deleting}
        pendingLabel="Requesting deletion…"
        onConfirm={() => void deleteAll()}
      />
    </div>
  );
}
