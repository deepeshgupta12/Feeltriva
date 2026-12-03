import { ArrowLeft, Lock, LogOut } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router';

import { ReviewApiError, type LiveReviewApi } from '@/api/liveReview';
import { forgetSession, sessionStore } from '@/auth/signIn';

import { Logo } from '@/components/Logo';
import { StatusPanel } from '@/components/StatusPanel';
import { ButtonLink } from '@/components/ui/Button';
import { StatusBadge } from '@/components/ui/StatusBadge';
import { cn } from '@/lib/cn';
import { loadPage } from '@/lib/pageLoad';
import { useDemo } from '@/state/demo';
import { usePageMeta } from '@/state/hooks';
import { useServices } from '@/state/services';

const SECTIONS = [
  { to: '/review', label: 'Overview', end: true },
  { to: '/review/diseases', label: 'Condition names', end: false },
  { to: '/review/features', label: 'Symptom and question names', end: false },
  { to: '/review/evidence', label: 'Texts and facts', end: false },
  { to: '/review/rules', label: 'Questions and rules', end: false },
  { to: '/review/releases', label: 'Published versions', end: false },
  { to: '/review/data', label: 'Repeated columns', end: false },
  { to: '/review/evaluation', label: 'Model test results', end: false },
] as const;

/** The sections in http mode, where every screen reads and writes through the review API. */
const LIVE_SECTIONS = [
  { to: '/review', label: 'Overview', end: true },
  { to: '/review/diseases', label: 'Condition names', end: false },
  { to: '/review/features', label: 'Symptom and question names', end: false },
  { to: '/review/data', label: 'Repeated columns', end: false },
  { to: '/review/links', label: 'Matches to reference lists', end: false },
  { to: '/review/suggestions', label: 'Suggested matches', end: false },
  { to: '/review/evidence', label: 'Texts about conditions', end: false },
  { to: '/review/rules', label: 'Urgency rules', end: false },
  { to: '/review/releases', label: 'Published versions', end: false },
  { to: '/review/more', label: 'More lists', end: false },
] as const;

type Access = 'checking' | 'reviewer' | 'not_reviewer' | 'unavailable';

/**
 * With sign-in (M6.4a4): asks the service once whether the signed-in account may open the workspace. The
 * answer only decides what is shown first; the service checks the reviewer's role on every request anyway.
 */
function useReviewerAccess(api: LiveReviewApi, signedIn: boolean): Access {
  const [access, setAccess] = useState<Access>('checking');
  useEffect(() => {
    if (!signedIn) {
      return;
    }
    let current = true;
    api.get('/overview').then(
      () => current && setAccess('reviewer'),
      (caught: unknown) => {
        if (current) {
          const status = caught instanceof ReviewApiError ? caught.status : 0;
          setAccess(status === 401 || status === 403 ? 'not_reviewer' : 'unavailable');
        }
      },
    );
    return () => {
      current = false;
    };
  }, [api, signedIn]);
  return signedIn ? access : 'reviewer';
}

function signOut() {
  forgetSession(sessionStore());
  loadPage('/');
}

/**
 * Internal reviewer workspace: a denser layout with its own navigation, clearly labelled
 * "Internal review".
 *
 * Access here is controlled by the "Reviewer preview" demo switch. That switch is a
 * preview convenience and NOT authorization. Production must enforce reviewer roles on
 * the backend and protect these routes; hiding navigation is never a security control.
 */
export function ReviewShell() {
  usePageMeta('Internal review', { noindex: true });
  const { reviewerPreview, toolsEnabled } = useDemo();
  const { config, liveReview } = useServices();
  const live = config.serviceMode === 'http';
  const signedIn = live && config.identity !== null;
  const access = useReviewerAccess(liveReview, signedIn);

  if (live && liveReview.reviewer === null) {
    return (
      <main id="main-content" className="mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-6">
        <StatusPanel
          tone="attention"
          title="Reviewer sign-in is not set up"
          headingLevel="h1"
          icon={<Lock aria-hidden="true" className="size-6" />}
          actions={<ButtonLink to="/">Back to Feeltriva</ButtonLink>}
        >
          <p>This area is for the people who check the stored information. It isn’t part of the symptom check.</p>
          <p>
            This version of the app has no reviewer sign-in, so it asks the service for nothing. The service itself
            checks on every request that the person is a reviewer; nothing in the browser decides that.
          </p>
        </StatusPanel>
      </main>
    );
  }

  if (signedIn && access !== 'reviewer') {
    return (
      <main id="main-content" className="mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-6">
        {access === 'checking' ? (
          <>
            <h1 className="sr-only">Internal review</h1>
            <p role="status" className="text-ink-secondary">
              Checking that this account may open the review workspace…
            </p>
          </>
        ) : (
          <StatusPanel
            tone="attention"
            title={
              access === 'not_reviewer'
                ? 'This account cannot open the review workspace'
                : 'The review workspace cannot be reached at the moment'
            }
            headingLevel="h1"
            icon={<Lock aria-hidden="true" className="size-6" />}
            actions={
              <>
                <ButtonLink to="/">Back to Feeltriva</ButtonLink>
                <button
                  type="button"
                  onClick={signOut}
                  className="inline-flex min-h-11 items-center rounded-control px-3 font-medium underline underline-offset-4"
                >
                  Sign out
                </button>
              </>
            }
          >
            {access === 'not_reviewer' ? (
              <>
                <p>
                  You are signed in, but this account has not been given the reviewer’s role. Only reviewers check the
                  stored information here.
                </p>
                <p>
                  If you should be a reviewer, ask the person who runs this service to give your account the role
                  “reviewer”. The service checks this on every request; nothing in the browser decides it.
                </p>
              </>
            ) : (
              <p>Nothing was changed. Try again in a little while.</p>
            )}
          </StatusPanel>
        )}
      </main>
    );
  }

  if (!live && !reviewerPreview) {
    return (
      <main id="main-content" className="mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-6">
        <StatusPanel
          tone="attention"
          title="Reviewer access is required"
          headingLevel="h1"
          icon={<Lock aria-hidden="true" className="size-6" />}
          actions={<ButtonLink to="/">Back to Feeltriva</ButtonLink>}
        >
          <p>This area is for the people who check the stored information. It isn’t part of the symptom check.</p>
          <p>
            {toolsEnabled
              ? 'In this demo, turn on “Reviewer preview” in Demo tools to look at it.'
              : 'Reviewer preview is not switched on in this version of the app.'}{' '}
            That switch is only for looking around: it is not a real permission. In the real product the service itself
            must check that a person is a reviewer before it shows any of this.
          </p>
        </StatusPanel>
      </main>
    );
  }

  return (
    <div className="flex flex-1 flex-col">
      <header className="border-b border-ink bg-ink text-white print:hidden">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-2.5 sm:px-6">
          <div className="flex flex-wrap items-center gap-3">
            <span className="rounded-control bg-white px-2 py-1">
              <Logo />
            </span>
            <span className="font-display text-lg font-bold">Internal review</span>
            {signedIn ? (
              <StatusBadge tone="info">Your decisions are saved under your account</StatusBadge>
            ) : live ? (
              <StatusBadge tone="info">Your decisions are saved under the name {liveReview.reviewer}</StatusBadge>
            ) : (
              <StatusBadge tone="sample">Reviewer preview · not a real permission</StatusBadge>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <Link to="/" className="inline-flex min-h-11 items-center gap-1.5 font-medium underline underline-offset-4">
              <ArrowLeft aria-hidden="true" className="size-4" />
              Back to the app
            </Link>
            {signedIn ? (
              <button
                type="button"
                onClick={signOut}
                className="inline-flex min-h-11 items-center gap-1.5 font-medium underline underline-offset-4"
              >
                <LogOut aria-hidden="true" className="size-4" />
                Sign out
              </button>
            ) : null}
          </div>
        </div>
        <nav aria-label="Internal review sections" className="mx-auto max-w-[1440px] overflow-x-auto px-2 sm:px-4">
          <ul className="flex min-w-max gap-1 pb-1.5">
            {(live ? LIVE_SECTIONS : SECTIONS).map((section) => (
              <li key={section.to}>
                <NavLink
                  to={section.to}
                  end={section.end}
                  className={({ isActive }) =>
                    cn(
                      'inline-flex min-h-11 items-center rounded-control px-3 text-[0.9375rem] font-medium',
                      isActive ? 'bg-white text-ink' : 'text-white hover:bg-white/15',
                    )
                  }
                >
                  {section.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main id="main-content" className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-5 sm:px-6">
        <Outlet />
      </main>
    </div>
  );
}
