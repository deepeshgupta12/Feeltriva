/** The sign-in pages and the pages that need a signed-in person (M6.4a3), with the service and the provider stood in. */
import { screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { PENDING_KEY, SESSION_KEY } from '@/auth/signIn';
import { loadPage } from '@/lib/pageLoad';
import { createAppServices } from '@/state/services';
import { createTestServices, renderApp, TEST_CONFIG } from '@/test/harness';

vi.mock('@/lib/pageLoad', () => ({ loadPage: vi.fn() }));

const IDENTITY = { url: 'http://localhost:8085', clientId: 'client-1' };

/** The app as it is with sign-in set up; the assessment itself stays the in-memory one. */
function signInServices() {
  const base = createTestServices();
  return { ...base, config: { ...TEST_CONFIG, serviceMode: 'http' as const, demoTools: false, identity: IDENTITY } };
}

function signedIn() {
  sessionStorage.setItem(
    SESSION_KEY,
    JSON.stringify({ accessToken: 'a.signed.token', expiresAt: Date.now() + 3_600_000 }),
  );
}

function fetchAnswers(status: number, body: unknown) {
  const fetcher = vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status })));
  vi.stubGlobal('fetch', fetcher);
  return fetcher;
}

beforeEach(() => {
  sessionStorage.clear();
  vi.mocked(loadPage).mockClear();
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe('the sign-in page', () => {
  it('asks for an email address and a password, and offers to create an account', async () => {
    renderApp('/sign-in/login?authRequest=V2_123', signInServices());
    expect(await screen.findByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByLabelText('Email address')).toHaveAttribute('autocomplete', 'username');
    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password');
    const main = screen.getByRole('main');
    expect(main.querySelectorAll('input')).toHaveLength(2);
    // No password reset and no other way in; creating an account is offered since E157 (it was not under E129).
    expect(main.textContent ?? '').not.toMatch(/reset|google|code from/i);
    expect(screen.getByRole('button', { name: 'Create an account' })).toBeInTheDocument();
    expect(main.querySelectorAll('form a')).toHaveLength(0);
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeDisabled(); // nothing entered yet
  });

  it('gives what was entered to the service and goes where the service says', async () => {
    const fetcher = fetchAnswers(200, { callback_url: 'http://localhost:5173/auth/callback?code=c&state=s' });
    const { user } = renderApp('/sign-in/login?authRequest=V2_123', signInServices());
    await user.type(await screen.findByLabelText('Email address'), ' person@example.test ');
    await user.type(screen.getByLabelText('Password'), 'Invented-Pw-1!');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));
    await waitFor(() => expect(loadPage).toHaveBeenCalledWith('http://localhost:5173/auth/callback?code=c&state=s'));
    const [url, init] = fetcher.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('http://localhost:8000/v1/auth/sign-in');
    expect(JSON.parse(init.body as string)).toEqual({
      auth_request: 'V2_123',
      email: 'person@example.test',
      password: 'Invented-Pw-1!',
    });
    // The password is nowhere the browser keeps things.
    expect(JSON.stringify({ ...sessionStorage }) + JSON.stringify({ ...localStorage })).not.toContain('Invented-Pw-1!');
  });

  it('says a refusal in one sentence, empties the password and lets the person try again', async () => {
    fetchAnswers(401, { code: 'sign_in_refused' });
    const { user } = renderApp('/sign-in/login?authRequest=V2_123', signInServices());
    await user.type(await screen.findByLabelText('Email address'), 'person@example.test');
    await user.type(screen.getByLabelText('Password'), 'wrong');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('The email address or the password is not right.');
    expect(screen.getByLabelText('Password')).toHaveValue('');
    expect(screen.getByLabelText('Email address')).toHaveValue('person@example.test');
    expect(loadPage).not.toHaveBeenCalled();
  });

  it('offers to start again when the sign-in ran out, and asks the provider for a new one', async () => {
    fetchAnswers(400, { code: 'sign_in_expired' });
    const { user } = renderApp('/sign-in/login?authRequest=V2_123', signInServices());
    await user.type(await screen.findByLabelText('Email address'), 'person@example.test');
    await user.type(screen.getByLabelText('Password'), 'Invented-Pw-1!');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('took too long or was already used');
    expect(screen.queryByLabelText('Password')).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Start again' }));
    await waitFor(() => expect(loadPage).toHaveBeenCalledTimes(1));
    expect(vi.mocked(loadPage).mock.calls[0]?.[0]).toMatch(/^http:\/\/localhost:8085\/oauth\/v2\/authorize\?/);
  });

  it('opened without a sign-in request, asks the provider for one', async () => {
    renderApp('/sign-in/login', signInServices());
    await waitFor(() => expect(loadPage).toHaveBeenCalledTimes(1));
    expect(vi.mocked(loadPage).mock.calls[0]?.[0]).toMatch(/^http:\/\/localhost:8085\/oauth\/v2\/authorize\?/);
    expect(screen.queryByLabelText('Password')).not.toBeInTheDocument();
  });

  it('creates an account: says the password rules, sends both to the service and goes where it says', async () => {
    const fetcher = fetchAnswers(200, { callback_url: 'http://localhost:5173/auth/callback?code=c&state=s' });
    const { user } = renderApp('/sign-in/login?authRequest=V2_123', signInServices());
    await user.click(await screen.findByRole('button', { name: 'Create an account' }));
    expect(screen.getByRole('heading', { level: 1, name: 'Create an account' })).toBeInTheDocument();
    expect(screen.getByLabelText('Password')).toHaveAttribute('autocomplete', 'new-password');
    expect(screen.getByText(/at least 8 characters/i)).toBeInTheDocument();
    await user.type(screen.getByLabelText('Email address'), 'new.person@example.test');
    await user.type(screen.getByLabelText('Password'), 'Invented-Pw-52!');
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await waitFor(() => expect(loadPage).toHaveBeenCalledWith('http://localhost:5173/auth/callback?code=c&state=s'));
    const [url] = fetcher.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('http://localhost:8000/v1/auth/sign-up');
  });

  it('says that an address is in use, and lets the person go back to sign in', async () => {
    fetchAnswers(409, { code: 'account_exists' });
    const { user } = renderApp('/sign-in/login?authRequest=V2_123', signInServices());
    await user.click(await screen.findByRole('button', { name: 'Create an account' }));
    await user.type(screen.getByLabelText('Email address'), 'person@example.test');
    await user.type(screen.getByLabelText('Password'), 'Invented-Pw-52!');
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('There is already an account with this email address.');
    await user.click(screen.getByRole('button', { name: 'Sign in instead' }));
    expect(screen.getByRole('heading', { level: 1, name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByLabelText('Email address')).toHaveValue('person@example.test');
  });

  it('says so where sign-in is not set up', async () => {
    renderApp('/sign-in/login?authRequest=V2_123');
    expect(await screen.findByText('Sign-in is not set up in this version of the app.')).toBeInTheDocument();
    expect(screen.queryByLabelText('Password')).not.toBeInTheDocument();
  });
});

describe('pages for a signed-in person', () => {
  it('take somebody who is not signed in to sign-in, and remember the page they asked for', async () => {
    renderApp('/history', signInServices());
    expect(await screen.findByText('Taking you to sign in…')).toBeInTheDocument();
    await waitFor(() => expect(loadPage).toHaveBeenCalledTimes(1));
    expect(vi.mocked(loadPage).mock.calls[0]?.[0]).toMatch(/^http:\/\/localhost:8085\/oauth\/v2\/authorize\?/);
    expect(JSON.parse(sessionStorage.getItem(PENDING_KEY) ?? '{}')).toMatchObject({ returnTo: '/history' });
    expect(screen.queryByRole('heading', { name: 'Saved summaries' })).not.toBeInTheDocument();
  });

  it('open for somebody who is signed in, with a way to sign out that forgets the token', async () => {
    signedIn();
    const { user } = renderApp('/history', signInServices());
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
    expect(loadPage).not.toHaveBeenCalled();
    await user.click(screen.getAllByRole('button', { name: 'Sign out' })[0] as HTMLElement);
    expect(sessionStorage.getItem(SESSION_KEY)).toBeNull();
    expect(loadPage).toHaveBeenCalledWith('/');
  });

  it('open as before where sign-in is not set up, and show no way to sign out', async () => {
    renderApp('/history');
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
    expect(loadPage).not.toHaveBeenCalled();
    expect(screen.queryByRole('button', { name: 'Sign out' })).not.toBeInTheDocument();
  });

  it('the introduction stays open to everybody', async () => {
    renderApp('/', signInServices());
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
    expect(loadPage).not.toHaveBeenCalled();
  });
});

describe('the return from the provider', () => {
  it('changes the code for a token, keeps it for the tab and goes to the page that was asked for', async () => {
    sessionStorage.setItem(
      PENDING_KEY,
      JSON.stringify({ verifier: 'v'.repeat(64), state: 'st-1', returnTo: '/history' }),
    );
    fetchAnswers(200, { access_token: 'a.signed.token', expires_in: 43199 });
    renderApp('/auth/callback?code=one-time-1&state=st-1', signInServices());
    expect(await screen.findByRole('heading', { level: 1, name: 'Saved summaries' })).toBeInTheDocument();
    expect(JSON.parse(sessionStorage.getItem(SESSION_KEY) ?? '{}')).toMatchObject({ accessToken: 'a.signed.token' });
    expect(sessionStorage.getItem(PENDING_KEY)).toBeNull();
  });

  it('says so when the return belongs to no sign-in of this tab, and keeps no token', async () => {
    const fetcher = fetchAnswers(200, { access_token: 'a.signed.token', expires_in: 43199 });
    renderApp('/auth/callback?code=one-time-2&state=someone-elses', signInServices());
    expect(await screen.findByRole('heading', { name: 'We could not finish signing you in' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Sign in again' })).toHaveAttribute('href', '/sign-in/login');
    expect(fetcher).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(SESSION_KEY)).toBeNull();
  });
});

describe('the token of requests to the service', () => {
  it("is the signed-in person's where sign-in is set up, and nothing when nobody is signed in", async () => {
    const config = { ...TEST_CONFIG, serviceMode: 'http' as const, identity: IDENTITY };
    const seen: (string | null)[] = [];
    const fetcher = vi.fn((_: unknown, init?: RequestInit) => {
      seen.push(new Headers(init?.headers).get('Authorization'));
      return Promise.resolve(new Response(JSON.stringify({ sessions: [] }), { status: 200 }));
    });
    vi.stubGlobal('fetch', fetcher);
    const services = createAppServices(config);
    await services.assessment.listSessions().catch(() => undefined);
    signedIn();
    await services.assessment.listSessions().catch(() => undefined);
    expect(seen).toEqual([null, 'Bearer a.signed.token']);
  });
});
