import { useEffect, useId, useRef, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router';

import { AUTH_REQUEST, beginSignIn, sessionStore, submitSignIn, submitSignUp, type SignInOutcome } from '@/auth/signIn';
import { PageHeading } from '@/components/PageHeading';
import { appConfig } from '@/config/env';
import { Button } from '@/components/ui/Button';
import { loadPage } from '@/lib/pageLoad';
import { usePageMeta } from '@/state/hooks';
import { useServices } from '@/state/services';

type Problem = Exclude<SignInOutcome, { ok: true }>['reason'];

const SAID: Record<Problem, string> = {
  refused: 'The email address or the password is not right.',
  expired: 'This sign-in took too long or was already used. Start again.',
  unavailable: 'Sign-in is not available at the moment. Try again in a little while.',
  taken: 'There is already an account with this email address.',
  weak: 'Choose a password of at least 8 characters, with an upper-case letter, a lower-case letter, a number and a symbol.',
  address: 'This email address cannot be used. Check it and try again.',
};
const RULES = 'At least 8 characters, with an upper-case letter, a lower-case letter, a number and a symbol.';

/**
 * The sign-in page: an email address and a password, nothing else (M6.4a3, decision E129). The identity
 * provider sends the browser here with the number of the sign-in request; opened without one, the page
 * asks the provider for one first.
 */
export function SignInPage() {
  usePageMeta('Sign in', { noindex: true });
  const { config } = useServices();
  const [params] = useSearchParams();
  const id = useId();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  // M6.4a7 (E157): the same page creates an account.
  const [creating, setCreating] = useState(false);
  const [problem, setProblem] = useState<Problem | null>(null);
  const began = useRef(false);

  const identity = config.identity;
  const asked = params.get('authRequest') ?? '';
  const authRequest = AUTH_REQUEST.test(asked) ? asked : null;

  function startAgain() {
    const store = sessionStore();
    if (!identity || !store) {
      setProblem('unavailable');
      return;
    }
    void beginSignIn(identity, store, null, window.location.origin).then(loadPage, () => setProblem('unavailable'));
  }

  useEffect(() => {
    // Opened by hand, without a sign-in request: ask the provider for one. It sends the browser back here.
    if (identity && !authRequest && !began.current) {
      began.current = true;
      startAgain();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once per page
  }, [identity, authRequest]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!authRequest || busy) {
      return;
    }
    setBusy(true);
    setProblem(null);
    const submit = creating ? submitSignUp : submitSignIn;
    const outcome = await submit(config.apiBaseUrl, { authRequest, email: email.trim(), password });
    if (outcome.ok) {
      loadPage(outcome.callbackUrl);
      return;
    }
    setPassword('');
    setProblem(outcome.reason);
    setBusy(false);
  }

  if (!identity) {
    return (
      <div className="mx-auto max-w-[480px] px-4 py-16 sm:px-6">
        <PageHeading>Sign in</PageHeading>
        <p className="mt-3 text-ink-secondary">Sign-in is not set up in this version of the app.</p>
      </div>
    );
  }

  function switchTo(create: boolean) {
    setCreating(create);
    setProblem(null);
    setPassword('');
  }

  return (
    <div className="mx-auto max-w-[480px] px-4 py-16 sm:px-6">
      <PageHeading>{creating ? 'Create an account' : 'Sign in'}</PageHeading>
      <p className="mt-3 text-ink-secondary">
        {creating
          ? 'Choose the email address and the password you will sign in with.'
          : 'Use the email address and the password of your Feeltriva account.'}
      </p>

      {problem ? (
        <div role="alert" className="mt-5 rounded-control border border-line bg-surface p-4 font-medium text-ink">
          <p>{SAID[problem]}</p>
          {problem === 'taken' ? (
            <Button variant="secondary" size="sm" className="mt-3" onClick={() => switchTo(false)}>
              Sign in instead
            </Button>
          ) : null}
        </div>
      ) : null}

      {authRequest && problem !== 'expired' ? (
        <form className="mt-6 space-y-5" onSubmit={(event) => void onSubmit(event)} noValidate>
          <div>
            <label htmlFor={`${id}-email`} className="font-medium text-ink">
              Email address
            </label>
            <input
              id={`${id}-email`}
              name="email"
              type="email"
              autoComplete="username"
              required
              maxLength={320}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              className="field-control mt-1.5"
            />
          </div>
          <div>
            <label htmlFor={`${id}-password`} className="font-medium text-ink">
              Password
            </label>
            <input
              id={`${id}-password`}
              name="password"
              type="password"
              autoComplete={creating ? 'new-password' : 'current-password'}
              required
              maxLength={256}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="field-control mt-1.5"
              aria-describedby={creating ? `${id}-rules` : undefined}
            />
            {creating ? (
              <p id={`${id}-rules`} className="mt-1 text-[0.9375rem] text-ink-secondary">
                {RULES}
              </p>
            ) : null}
          </div>
          <Button
            type="submit"
            loading={busy}
            loadingLabel={creating ? 'Creating your account…' : 'Signing in…'}
            disabled={!email.trim() || !password}
          >
            {creating ? 'Create account' : 'Sign in'}
          </Button>
        </form>
      ) : problem === 'expired' ? (
        <div className="mt-6">
          <Button onClick={startAgain}>Start again</Button>
        </div>
      ) : problem ? null : (
        <p role="status" className="mt-6 text-ink-secondary">
          Getting sign-in ready…
        </p>
      )}

      {authRequest && problem !== 'expired' && !appConfig.signUp ? (
        <p className="mt-6 text-ink-secondary">Accounts are created by invitation only.</p>
      ) : null}
      {authRequest && problem !== 'expired' && appConfig.signUp ? (
        <p className="mt-6 text-ink-secondary">
          {creating ? 'Already have an account? ' : 'No account yet? '}
          <Button variant="ghost" size="sm" onClick={() => switchTo(!creating)}>
            {creating ? 'Sign in' : 'Create an account'}
          </Button>
        </p>
      ) : null}
      <p className="mt-8 text-[0.9375rem] text-ink-secondary">
        If you have forgotten your password, ask the person who runs this service.
      </p>
    </div>
  );
}
