import { NotebookText, RotateCcw } from 'lucide-react';
import { useCallback, useEffect, useId, useState, type FormEvent } from 'react';
import { Link } from 'react-router';

import { toApiError } from '@/api/errors';
import type { DeletionReceipt, SessionListItem } from '@/api/types';
import { ConfirmDialog } from '@/components/ConfirmDialog';
import { DeletionReceiptPanel } from '@/components/DeletionReceiptPanel';
import { HistoryCard } from '@/components/HistoryCard';
import { PageHeading } from '@/components/PageHeading';
import { StatusPanel } from '@/components/StatusPanel';
import { Button, ButtonLink } from '@/components/ui/Button';
import { LINK_CLASSES } from '@/components/ui/buttonStyles';
import { Dialog } from '@/components/ui/Dialog';
import { SampleTag } from '@/components/ui/StatusBadge';
import { errorCopy } from '@/lib/errorCopy';
import { useDemo } from '@/state/demo';
import { useRegistryEntries, usePageMeta } from '@/state/hooks';
import { usePreferences } from '@/state/preferencesContext';
import { useServices } from '@/state/services';

/** What a kept check is called until the person gives it a title. Never taken from what they reported. */
const UNTITLED = 'Symptom check';

const titleOf = (item: SessionListItem) => item.title ?? UNTITLED;

/**
 * The checks the person chose to keep, as the service lists them: a title, a date, whether the check was
 * completed and whether a summary is available. Nothing of what they reported is shown here.
 */
export function HistoryPage() {
  usePageMeta('Saved summaries', { noindex: true });
  const id = useId();
  const { assessment, registry, mock } = useServices();
  const demo = useDemo();
  const { historyEnabled } = usePreferences();
  // The checks of this visit. The list is the service's; these are read for the receipts of what was deleted.
  const entries = useRegistryEntries();

  // `null` until the first answer. A later reading keeps the list on screen while it is under way, and an
  // answer to an earlier reading is not used once a later one was asked for.
  const [saved, setSaved] = useState<SessionListItem[] | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [reading, setReading] = useState(0);
  const refresh = useCallback(() => setReading((value) => value + 1), []);
  useEffect(() => {
    let superseded = false;
    assessment.listSessions().then(
      (sessions) => {
        if (!superseded) {
          setSaved(sessions);
          setLoadFailed(false);
        }
      },
      () => {
        if (!superseded) setLoadFailed(true);
      },
    );
    return () => {
      superseded = true;
    };
  }, [assessment, reading]);

  const [creating, setCreating] = useState(false);
  const [renaming, setRenaming] = useState<SessionListItem | null>(null);
  const [renameValue, setRenameValue] = useState('');
  const [renamePending, setRenamePending] = useState(false);
  const [renameError, setRenameError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<SessionListItem | null>(null);
  const [deletePending, setDeletePending] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [resetOpen, setResetOpen] = useState(false);
  // Receipts for checks deleted on this page that this visit holds no view of (kept in an earlier visit).
  const [otherReceipts, setOtherReceipts] = useState<DeletionReceipt[]>([]);

  const visitReceipts = entries.flatMap((entry) => {
    const snapshot = entry.controller.getSnapshot();
    return entry.listed && snapshot.load === 'deleted' && snapshot.deletion ? [snapshot.deletion] : [];
  });
  const receipts = [
    ...visitReceipts,
    ...otherReceipts.filter((receipt) => !visitReceipts.some((shown) => shown.receipt_id === receipt.receipt_id)),
  ];

  const createSample = async () => {
    setCreating(true);
    try {
      await demo.createCompletedSample();
      refresh();
    } finally {
      setCreating(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleting) {
      return;
    }
    setDeletePending(true);
    setDeleteError(null);
    const fallback = 'The deletion request didn’t go through. Please try again.';
    let failure: string | null = null;
    const entry = registry.get(deleting.session_id);
    if (entry) {
      // A check this visit holds a view of is deleted through that view, so every page knows it is gone.
      const receipt = await entry.controller.deleteSession();
      if (!receipt) {
        const failed = entry.controller.getSnapshot().failure;
        failure = failed ? errorCopy(failed.error).message : fallback;
      } else if (!entry.listed) {
        setOtherReceipts((previous) => [receipt, ...previous]);
      }
    } else {
      try {
        const receipt = await assessment.deleteSession(deleting.session_id);
        setOtherReceipts((previous) => [receipt, ...previous]);
      } catch (error) {
        failure = errorCopy(toApiError(error)).message || fallback;
      }
    }
    setDeletePending(false);
    if (failure) {
      setDeleteError(failure);
      return;
    }
    setDeleting(null);
    refresh();
  };

  const submitRename = async (event: FormEvent) => {
    event.preventDefault();
    const title = renameValue.trim();
    if (!renaming || title.length === 0 || renamePending) {
      return;
    }
    setRenamePending(true);
    setRenameError(null);
    try {
      await assessment.updateSession(renaming.session_id, { title });
      // A view of the check that this visit holds reads it again, so that it shows the new title too.
      void registry.get(renaming.session_id)?.controller.refresh();
      setRenaming(null);
      refresh();
    } catch (error) {
      setRenameError(errorCopy(toApiError(error)).message);
    } finally {
      setRenamePending(false);
    }
  };

  const dismissReceipt = (receipt: DeletionReceipt) => {
    setOtherReceipts((previous) => previous.filter((other) => other.receipt_id !== receipt.receipt_id));
    registry.forget(receipt.session_id);
  };

  const finishDeletionInDemo = (receipt: DeletionReceipt) => {
    const updated = mock?.completeDeletion(receipt.session_id);
    if (!updated) {
      return;
    }
    registry.get(receipt.session_id)?.controller.applyDeletionReceipt(updated);
    setOtherReceipts((previous) =>
      previous.map((other) => (other.receipt_id === updated.receipt_id ? updated : other)),
    );
  };

  const startAction = mock ? (
    <Button onClick={() => void createSample()} loading={creating} loadingLabel="Creating a sample…">
      Start a sample assessment
    </Button>
  ) : (
    <ButtonLink to="/start">Start a symptom check</ButtonLink>
  );

  return (
    <div className="mx-auto w-full max-w-[860px] px-4 py-6 sm:px-6 sm:py-10">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <PageHeading>Saved summaries</PageHeading>
          <p className="mt-1 text-ink-secondary">
            {mock
              ? 'Assessments from this visit. In the demo they are kept in memory only and are cleared when the page reloads.'
              : 'The symptom checks you chose to keep. A check is kept only if saved history was on when you started it, and until you delete it or the time stated in the terms is over.'}
          </p>
        </div>
        {mock ? <SampleTag>Sample sessions</SampleTag> : null}
      </div>

      <div className="mt-6 space-y-5">
        {!historyEnabled ? (
          <StatusPanel tone="info" title="Saved history is off">
            <p>
              New assessments aren’t added to this list. You can change this in{' '}
              <Link to="/settings/privacy" className={LINK_CLASSES}>
                Privacy settings
              </Link>
              .
            </p>
          </StatusPanel>
        ) : null}

        {receipts.length > 0 ? (
          <section aria-label="Deletion receipts" className="space-y-3">
            {receipts.map((receipt) => (
              <DeletionReceiptPanel
                key={receipt.receipt_id}
                receipt={receipt}
                actions={
                  <>
                    {mock && receipt.status === 'deletion_scheduled' ? (
                      <Button variant="secondary" size="sm" onClick={() => finishDeletionInDemo(receipt)}>
                        Demo: simulate the service finishing deletion
                      </Button>
                    ) : null}
                    <Button variant="ghost" size="sm" onClick={() => dismissReceipt(receipt)}>
                      Dismiss receipt
                    </Button>
                  </>
                }
              />
            ))}
          </section>
        ) : null}

        {loadFailed ? (
          <StatusPanel tone="attention" title="We couldn’t load your saved checks" announce="alert">
            <p>Nothing was changed. {saved === null ? null : 'The list below may be out of date.'}</p>
            <p>
              <Button variant="secondary" size="sm" onClick={refresh}>
                Try again
              </Button>
            </p>
          </StatusPanel>
        ) : null}

        {saved === null ? (
          loadFailed ? null : (
            <p role="status" className="text-ink-secondary">
              Loading your saved checks…
            </p>
          )
        ) : saved.length === 0 ? (
          <StatusPanel
            title="No saved assessments yet"
            icon={<NotebookText aria-hidden="true" className="size-6" />}
            actions={startAction}
          >
            <p>
              When you complete a symptom check, it appears here with its date and a link to its consultation summary,
              so you can find it again or delete it.
            </p>
          </StatusPanel>
        ) : (
          <>
            <ul className="space-y-3">
              {saved.map((item) => (
                <HistoryCard
                  key={item.session_id}
                  sessionId={item.session_id}
                  title={titleOf(item)}
                  createdAt={new Date(item.started_at)}
                  completed={item.summary_available && item.state === 'result_ready'}
                  summaryAvailable={item.summary_available}
                  ended={item.ended}
                  sample={mock !== null}
                  onRename={() => {
                    setRenameValue(item.title ?? '');
                    setRenameError(null);
                    setRenaming(item);
                  }}
                  onDelete={() => {
                    setDeleteError(null);
                    setDeleting(item);
                  }}
                />
              ))}
            </ul>
            <div className="flex flex-col gap-2 sm:flex-row">{startAction}</div>
          </>
        )}

        {mock ? (
          <div className="border-t border-line pt-5">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setResetOpen(true)}
              icon={<RotateCcw aria-hidden="true" className="size-4 shrink-0" />}
            >
              Reset demo history
            </Button>
            <p className="mt-2 text-sm text-ink-secondary">
              Clears the sample sessions held in this page’s memory. It is a demo control, not a deletion request.
            </p>
          </div>
        ) : null}
      </div>

      <Dialog
        open={renaming !== null}
        onOpenChange={(open) => {
          if (!open) setRenaming(null);
        }}
        title="Rename this assessment"
        description="Choose a title that helps you find it. Avoid putting health details in the title."
        size="sm"
        footer={
          <>
            <Button variant="secondary" onClick={() => setRenaming(null)}>
              Cancel
            </Button>
            <Button
              type="submit"
              form={`${id}-rename`}
              disabled={renameValue.trim().length === 0}
              loading={renamePending}
              loadingLabel="Saving…"
            >
              Save title
            </Button>
          </>
        }
      >
        <form id={`${id}-rename`} onSubmit={(event) => void submitRename(event)}>
          <label htmlFor={`${id}-title`} className="mb-1 block font-medium text-ink">
            Title
          </label>
          <input
            id={`${id}-title`}
            type="text"
            value={renameValue}
            maxLength={80}
            autoComplete="off"
            onChange={(event) => setRenameValue(event.target.value)}
            className="field-control"
          />
          {renameError ? (
            <p role="alert" className="mt-2 font-medium text-urgent">
              {renameError}
            </p>
          ) : null}
        </form>
      </Dialog>

      <ConfirmDialog
        open={deleting !== null}
        onOpenChange={(open) => {
          if (!open && !deletePending) setDeleting(null);
        }}
        title="Delete this assessment?"
        description={`“${deleting ? titleOf(deleting) : ''}” and its summary will be queued for deletion. This can’t be undone.`}
        confirmLabel="Delete assessment"
        destructive
        pending={deletePending}
        pendingLabel="Requesting deletion…"
        onConfirm={() => void confirmDelete()}
      >
        {deleteError ? (
          <p role="alert" className="font-medium text-urgent">
            {deleteError}
          </p>
        ) : null}
      </ConfirmDialog>

      <ConfirmDialog
        open={resetOpen}
        onOpenChange={setResetOpen}
        title="Reset demo history?"
        description="Every sample session in this page’s memory will be cleared, along with the demo switches."
        confirmLabel="Reset"
        onConfirm={() => {
          demo.resetDemo();
          setOtherReceipts([]);
          setResetOpen(false);
          refresh();
        }}
      />
    </div>
  );
}
