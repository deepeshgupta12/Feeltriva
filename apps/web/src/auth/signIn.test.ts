import { describe, expect, it, vi } from 'vitest';

import {
  AFTER_SIGN_IN,
  beginSignIn,
  createSignInTokenProvider,
  finishSignIn,
  forgetSession,
  PENDING_KEY,
  readSession,
  safeReturnPath,
  SESSION_KEY,
  submitSignIn,
  submitSignUp,
  type SignInStore,
} from './signIn';

const IDENTITY = { url: 'http://localhost:8085', clientId: 'client-1' };
const ORIGIN = 'http://localhost:5173';

function memory(): SignInStore & { held: Map<string, string> } {
  const held = new Map<string, string>();
  return {
    held,
    getItem: (key) => held.get(key) ?? null,
    setItem: (key, value) => void held.set(key, value),
    removeItem: (key) => void held.delete(key),
  };
}

function answering(status: number, body: unknown): typeof fetch {
  return vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status })));
}

describe('beginning a sign-in', () => {
  it('asks the provider for a one-time code with a proof key, and keeps the secret half for this tab', async () => {
    const store = memory();
    const url = new URL(await beginSignIn(IDENTITY, store, '/history', ORIGIN));
    expect(url.origin + url.pathname).toBe('http://localhost:8085/oauth/v2/authorize');
    const asked = Object.fromEntries(url.searchParams);
    expect(asked).toMatchObject({
      client_id: 'client-1',
      redirect_uri: 'http://localhost:5173/auth/callback',
      response_type: 'code',
      scope: 'openid',
      code_challenge_method: 'S256',
    });
    const pending = JSON.parse(store.held.get(PENDING_KEY) ?? '{}') as Record<string, string>;
    expect(pending.returnTo).toBe('/history');
    expect(pending.state).toBe(asked.state);
    // The address carries the fingerprint of the secret, never the secret itself.
    expect(pending.verifier?.length).toBeGreaterThanOrEqual(43);
    expect(url.toString()).not.toContain(pending.verifier);
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(pending.verifier));
    const fingerprint = btoa(String.fromCharCode(...new Uint8Array(digest)))
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=+$/, '');
    expect(asked.code_challenge).toBe(fingerprint);
    // Two sign-ins never share a secret.
    await beginSignIn(IDENTITY, store, null, ORIGIN);
    expect((JSON.parse(store.held.get(PENDING_KEY) ?? '{}') as Record<string, string>).verifier).not.toBe(
      pending.verifier,
    );
  });

  it('comes back only to a page of this app', () => {
    expect(safeReturnPath('/results/abc?x=1')).toBe('/results/abc?x=1');
    for (const elsewhere of [null, '', '/', 'https://elsewhere.example', '//elsewhere.example', '/\\elsewhere']) {
      expect(safeReturnPath(elsewhere)).toBe(AFTER_SIGN_IN);
    }
    // Not back into sign-in itself.
    expect(safeReturnPath('/sign-in/login?authRequest=V2_1')).toBe(AFTER_SIGN_IN);
    expect(safeReturnPath('/auth/callback?code=x')).toBe(AFTER_SIGN_IN);
  });
});

describe('giving the address and the password to the service', () => {
  const entered = { authRequest: 'V2_1', email: 'person@example.test', password: 'Invented-Pw-1!' };

  it('sends them once and returns where the browser goes next', async () => {
    const fetcher = answering(200, { callback_url: 'http://localhost:5173/auth/callback?code=c&state=s' });
    await expect(submitSignIn('http://localhost:8000', entered, fetcher)).resolves.toEqual({
      ok: true,
      callbackUrl: 'http://localhost:5173/auth/callback?code=c&state=s',
    });
    const [url, init] = (fetcher as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(url).toBe('http://localhost:8000/v1/auth/sign-in');
    expect(JSON.parse(init.body as string)).toEqual({
      auth_request: 'V2_1',
      email: 'person@example.test',
      password: 'Invented-Pw-1!',
    });
    expect(new Headers(init.headers).has('Authorization')).toBe(false);
  });

  it('tells a refusal, a sign-in that ran out and a service that cannot be reached apart', async () => {
    const outcome = (status: number, body: unknown = {}) =>
      submitSignIn('http://localhost:8000', entered, answering(status, body));
    await expect(outcome(401)).resolves.toEqual({ ok: false, reason: 'refused' });
    await expect(outcome(400)).resolves.toEqual({ ok: false, reason: 'expired' });
    await expect(outcome(503)).resolves.toEqual({ ok: false, reason: 'unavailable' });
    await expect(outcome(200, { something: 'else' })).resolves.toEqual({ ok: false, reason: 'unavailable' });
    const offline = vi.fn(() => Promise.reject(new TypeError('Failed to fetch'))) as unknown as typeof fetch;
    await expect(submitSignIn('http://localhost:8000', entered, offline)).resolves.toEqual({
      ok: false,
      reason: 'unavailable',
    });
  });
});

describe('creating an account (M6.4a7)', () => {
  const entered = { authRequest: 'V2_1', email: 'new.person@example.test', password: 'Invented-Pw-52!' };

  it('sends the address and the password to sign-up and tells each answer apart', async () => {
    const fetcher = answering(200, { callback_url: 'http://localhost:5173/auth/callback?code=c&state=s' });
    await expect(submitSignUp('http://localhost:8000', entered, fetcher)).resolves.toEqual({
      ok: true,
      callbackUrl: 'http://localhost:5173/auth/callback?code=c&state=s',
    });
    const [url] = (fetcher as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(url).toBe('http://localhost:8000/v1/auth/sign-up');
    const outcome = (status: number, body: unknown = {}) =>
      submitSignUp('http://localhost:8000', entered, answering(status, body));
    await expect(outcome(409, { code: 'account_exists' })).resolves.toEqual({ ok: false, reason: 'taken' });
    await expect(outcome(400, { code: 'password_not_accepted' })).resolves.toEqual({ ok: false, reason: 'weak' });
    await expect(outcome(400, { code: 'address_not_accepted' })).resolves.toEqual({ ok: false, reason: 'address' });
    await expect(outcome(400, { code: 'sign_in_expired' })).resolves.toEqual({ ok: false, reason: 'expired' });
    await expect(outcome(503)).resolves.toEqual({ ok: false, reason: 'unavailable' });
  });
});

describe('finishing a sign-in', () => {
  async function begun(returnTo = '/history') {
    const store = memory();
    const url = new URL(await beginSignIn(IDENTITY, store, returnTo, ORIGIN));
    const pending = JSON.parse(store.held.get(PENDING_KEY) ?? '{}') as { verifier: string; state: string };
    return { store, state: url.searchParams.get('state') ?? '', verifier: pending.verifier };
  }

  it('changes the code for a token with the secret half of the proof key and keeps the token for the tab', async () => {
    const { store, state, verifier } = await begun();
    const fetcher = answering(200, { access_token: 'signed.token.here', expires_in: 43199, token_type: 'Bearer' });
    const query = new URLSearchParams({ code: 'one-time', state });
    await expect(finishSignIn(IDENTITY, store, query, ORIGIN, fetcher, () => 1_000_000)).resolves.toBe('/history');
    const [url, init] = (fetcher as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(url).toBe('http://localhost:8085/oauth/v2/token');
    expect(Object.fromEntries(new URLSearchParams(init.body as string))).toEqual({
      grant_type: 'authorization_code',
      code: 'one-time',
      redirect_uri: 'http://localhost:5173/auth/callback',
      client_id: 'client-1',
      code_verifier: verifier,
    });
    // The secret is used once and is gone; the token is there until it runs out.
    expect(store.held.has(PENDING_KEY)).toBe(false);
    expect(readSession(store, 1_000_000)).toBe('signed.token.here');
    expect(createSignInTokenProvider(store)()).toBeNull(); // by the real clock it ran out long ago
    expect(readSession(store, 1_000_000 + 43_199_000 - 31_000)).toBe('signed.token.here');
    expect(readSession(store, 1_000_000 + 43_199_000 - 29_000)).toBeNull();
  });

  it('refuses a return that this tab did not begin, and keeps nothing', async () => {
    const { store } = await begun();
    const fetcher = answering(200, { access_token: 't', expires_in: 60 });
    await expect(
      finishSignIn(IDENTITY, store, new URLSearchParams({ code: 'c', state: 'someone-elses' }), ORIGIN, fetcher),
    ).rejects.toThrow();
    expect(fetcher).not.toHaveBeenCalled();
    expect(readSession(store)).toBeNull();
    // The same return a second time finds nothing begun.
    const again = await begun();
    const query = new URLSearchParams({ code: 'c', state: again.state });
    await finishSignIn(IDENTITY, again.store, query, ORIGIN, fetcher);
    await expect(finishSignIn(IDENTITY, again.store, query, ORIGIN, fetcher)).rejects.toThrow();
    // No code, or a provider that gives no token.
    const third = await begun();
    await expect(
      finishSignIn(IDENTITY, third.store, new URLSearchParams({ state: third.state }), ORIGIN, fetcher),
    ).rejects.toThrow();
    const fourth = await begun();
    await expect(
      finishSignIn(
        IDENTITY,
        fourth.store,
        new URLSearchParams({ code: 'c', state: fourth.state }),
        ORIGIN,
        answering(400, { error: 'invalid_grant' }),
      ),
    ).rejects.toThrow();
    expect(readSession(fourth.store)).toBeNull();
  });
});

describe('the signed-in person of this tab', () => {
  it('is nobody when nothing is kept, when what is kept is not ours, and after signing out', () => {
    const store = memory();
    expect(readSession(store)).toBeNull();
    expect(readSession(null)).toBeNull();
    store.setItem(SESSION_KEY, 'not json');
    expect(readSession(store)).toBeNull();
    store.setItem(SESSION_KEY, JSON.stringify({ accessToken: 5, expiresAt: 'soon' }));
    expect(readSession(store)).toBeNull();
    store.setItem(SESSION_KEY, JSON.stringify({ accessToken: 't', expiresAt: Date.now() + 3_600_000 }));
    expect(createSignInTokenProvider(store)()).toBe('t');
    forgetSession(store);
    expect(createSignInTokenProvider(store)()).toBeNull();
    expect(store.held.size).toBe(0);
  });
});
