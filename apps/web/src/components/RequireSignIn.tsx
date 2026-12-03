import { LogOut } from 'lucide-react';
import { useEffect, useRef } from 'react';
import { Outlet, useLocation } from 'react-router';

import { beginSignIn, forgetSession, readSession, sessionStore } from '@/auth/signIn';
import { cn } from '@/lib/cn';
import { loadPage } from '@/lib/pageLoad';
import { useServices } from '@/state/services';

/**
 * The pages below this are for a signed-in person. Where sign-in is set up and nobody is signed in on this
 * tab, the browser is taken to sign-in and comes back to the page that was asked for. Where sign-in is not
 * set up (the design demo, the development sign-in), the pages are shown as before.
 */
export function RequireSignIn() {
  const { config } = useServices();
  const location = useLocation();
  const began = useRef(false);
  const identity = config.identity;
  const signedIn = !identity || readSession(sessionStore()) !== null;

  useEffect(() => {
    const store = sessionStore();
    if (signedIn || !identity || !store || began.current) {
      return;
    }
    began.current = true;
    void beginSignIn(identity, store, location.pathname + location.search, window.location.origin).then(loadPage, () =>
      loadPage('/sign-in/login'),
    );
  }, [signedIn, identity, location.pathname, location.search]);

  if (signedIn) {
    return <Outlet />;
  }
  return (
    <main id="main-content" className="mx-auto w-full max-w-[760px] flex-1 px-4 py-10 sm:px-6">
      <h1 className="sr-only">Sign in</h1>
      <p role="status" className="text-ink-secondary">
        Taking you to sign in…
      </p>
    </main>
  );
}

/** Signs the person out of this tab and loads the introduction afresh. Shown only where sign-in is set up. */
export function SignOutButton({ collapsed = false }: { collapsed?: boolean }) {
  const { config } = useServices();
  if (!config.identity) {
    return null;
  }
  return (
    <button
      type="button"
      title={collapsed ? 'Sign out' : undefined}
      onClick={() => {
        forgetSession(sessionStore());
        loadPage('/');
      }}
      className={cn(
        'mt-1 flex min-h-11 w-full items-center gap-3 rounded-control px-3 py-2 font-medium text-ink-secondary transition-colors duration-150 hover:bg-page hover:text-ink',
        collapsed && 'justify-center px-0',
      )}
    >
      <LogOut aria-hidden="true" className="size-5 shrink-0" />
      <span className={cn(collapsed && 'sr-only')}>Sign out</span>
    </button>
  );
}
