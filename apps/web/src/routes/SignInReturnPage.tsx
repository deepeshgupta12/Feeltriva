import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';

import { finishSignIn, sessionStore } from '@/auth/signIn';
import { PageHeading } from '@/components/PageHeading';
import { ButtonLink } from '@/components/ui/Button';
import { usePageMeta } from '@/state/hooks';
import { useServices } from '@/state/services';

// One return is finished once, however often the page's effect runs (React runs it twice in development).
let finishing: { code: string; done: Promise<string> } | null = null;

/** Where the identity provider sends the browser after a sign-in: the last step is made here (M6.4a3). */
export function SignInReturnPage() {
  usePageMeta('Signing you in', { noindex: true });
  const { config } = useServices();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [refused, setRefused] = useState(false);
  const code = params.get('code') ?? '';
  // Without sign-in set up or without a code there is nothing to finish.
  const failed = refused || !config.identity || !code;

  useEffect(() => {
    const store = sessionStore();
    if (!config.identity || !store || !code) {
      return;
    }
    if (finishing?.code !== code) {
      finishing = { code, done: finishSignIn(config.identity, store, params, window.location.origin) };
    }
    let current = true;
    finishing.done.then(
      (returnTo) => {
        if (current) {
          void navigate(returnTo, { replace: true });
        }
      },
      () => {
        if (current) {
          setRefused(true);
        }
      },
    );
    return () => {
      current = false;
    };
  }, [config.identity, code, params, navigate]);

  return (
    <div className="mx-auto max-w-[480px] px-4 py-16 sm:px-6">
      <PageHeading>{failed ? 'We could not finish signing you in' : 'Signing you in'}</PageHeading>
      {failed ? (
        <>
          <p role="alert" className="mt-3 text-ink-secondary">
            Nothing was changed. Please sign in again.
          </p>
          <div className="mt-6">
            <ButtonLink to="/sign-in/login">Sign in again</ButtonLink>
          </div>
        </>
      ) : (
        <p role="status" className="mt-3 text-ink-secondary">
          One moment…
        </p>
      )}
    </div>
  );
}
