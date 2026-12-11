/**
 * Sign-in with an email address and a password, on a page of this app (M6.4a3).
 *
 * The accounts are kept by the identity provider (Zitadel). What happens, in order:
 *
 * 1. `beginSignIn`: the browser is sent to the provider with a sign-in request and one half of a proof key.
 *    The provider sends it straight back to this app's sign-in page with the number of that request.
 * 2. The page asks for the address and the password and gives them to the Feeltriva service
 *    (`submitSignIn`), which has the provider check them. Neither this app nor the service keeps the password.
 * 3. The answer is this app's return address with a one-time code. `finishSignIn` changes the code for a
 *    token at the provider, with the other half of the proof key, which only this browser has.
 *
 * The token is kept for the browser tab (session storage): it survives a reload and is gone when the tab is
 * closed. There is no registration, no password reset and no second factor (decision E129).
 */
import type { AuthTokenProvider } from '@/api/http/auth';

export interface IdentityConfig {
  /** Where the identity provider is reached. */
  url: string;
  /** This app's public client number at the provider. Not a secret. */
  clientId: string;
}

export const PENDING_KEY = 'feeltriva.signin.pending';
export const SESSION_KEY = 'feeltriva.signin.session';
/** The provider's number of a sign-in request, as it puts it into the address of the sign-in page. */
export const AUTH_REQUEST = /^V2_[0-9]{1,40}$/;
/** Where a person lands after signing in when they did not ask for a particular page. */
export const AFTER_SIGN_IN = '/start';
/** A token that is about to run out counts as run out. */
const MARGIN_MS = 30_000;

export type SignInStore = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;

/** The tab's own storage, or null where it cannot be used. */
export function sessionStore(): SignInStore | null {
  try {
    return globalThis.sessionStorage;
  } catch {
    return null;
  }
}

function base64Url(bytes: Uint8Array): string {
  let text = '';
  for (const byte of bytes) {
    text += String.fromCharCode(byte);
  }
  return btoa(text).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function random(length: number): string {
  return base64Url(crypto.getRandomValues(new Uint8Array(length)));
}

/** Only a page of this app, and not the sign-in pages themselves. Anything else becomes the usual page. */
export function safeReturnPath(path: string | null | undefined): string {
  if (!path || !path.startsWith('/') || path.startsWith('//') || path.includes('\\')) {
    return AFTER_SIGN_IN;
  }
  if (path === '/' || path.startsWith('/sign-in') || path.startsWith('/auth/')) {
    return AFTER_SIGN_IN;
  }
  return path;
}

export function returnAddress(origin: string): string {
  return `${origin}/auth/callback`;
}

/**
 * Prepares a sign-in and returns the address at the provider the browser has to go to. What is needed to
 * finish it (the secret half of the proof key, and where the person wanted to go) is kept for this tab.
 */
export async function beginSignIn(
  identity: IdentityConfig,
  store: SignInStore,
  returnTo: string | null,
  origin: string,
): Promise<string> {
  const verifier = random(48);
  const state = random(16);
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
  store.setItem(PENDING_KEY, JSON.stringify({ verifier, state, returnTo: safeReturnPath(returnTo) }));
  const query = new URLSearchParams({
    client_id: identity.clientId,
    redirect_uri: returnAddress(origin),
    response_type: 'code',
    scope: 'openid',
    code_challenge: base64Url(new Uint8Array(digest)),
    code_challenge_method: 'S256',
    state,
  });
  return `${identity.url}/oauth/v2/authorize?${query.toString()}`;
}

export type SignInOutcome =
  | { ok: true; callbackUrl: string }
  | { ok: false; reason: 'refused' | 'expired' | 'unavailable' | 'taken' | 'weak' | 'address' };

/** Gives what the person entered to the service. Nothing of it is kept here. */
export async function submitSignIn(
  apiBaseUrl: string,
  entered: { authRequest: string; email: string; password: string },
  fetcher: typeof fetch = fetch,
): Promise<SignInOutcome> {
  let answer: Response;
  try {
    answer = await fetcher(`${apiBaseUrl}/v1/auth/sign-in`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ auth_request: entered.authRequest, email: entered.email, password: entered.password }),
    });
  } catch {
    return { ok: false, reason: 'unavailable' };
  }
  if (answer.status === 401) {
    return { ok: false, reason: 'refused' };
  }
  if (answer.status === 400 || answer.status === 422) {
    return { ok: false, reason: 'expired' };
  }
  if (!answer.ok) {
    return { ok: false, reason: 'unavailable' };
  }
  const body = (await answer.json().catch(() => null)) as { callback_url?: unknown } | null;
  return typeof body?.callback_url === 'string'
    ? { ok: true, callbackUrl: body.callback_url }
    : { ok: false, reason: 'unavailable' };
}

/** M6.4a7: creates the person's account and signs them in (E157). Nothing of what was entered is kept here. */
export async function submitSignUp(
  apiBaseUrl: string,
  entered: { authRequest: string; email: string; password: string },
  fetcher: typeof fetch = fetch,
): Promise<SignInOutcome> {
  let answer: Response;
  try {
    answer = await fetcher(`${apiBaseUrl}/v1/auth/sign-up`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ auth_request: entered.authRequest, email: entered.email, password: entered.password }),
    });
  } catch {
    return { ok: false, reason: 'unavailable' };
  }
  const body = (await answer.json().catch(() => null)) as { callback_url?: unknown; code?: unknown } | null;
  if (answer.status === 409) return { ok: false, reason: 'taken' };
  if (answer.status === 400 || answer.status === 422) {
    if (body?.code === 'password_not_accepted') return { ok: false, reason: 'weak' };
    if (body?.code === 'address_not_accepted' || answer.status === 422) return { ok: false, reason: 'address' };
    return { ok: false, reason: 'expired' };
  }
  if (answer.status === 401) return { ok: false, reason: 'refused' };
  if (!answer.ok) return { ok: false, reason: 'unavailable' };
  return typeof body?.callback_url === 'string'
    ? { ok: true, callbackUrl: body.callback_url }
    : { ok: false, reason: 'unavailable' };
}

interface Pending {
  verifier: string;
  state: string;
  returnTo: string;
}

function readPending(store: SignInStore): Pending | null {
  try {
    const held = JSON.parse(store.getItem(PENDING_KEY) ?? 'null') as Partial<Pending> | null;
    if (held && typeof held.verifier === 'string' && typeof held.state === 'string') {
      return { verifier: held.verifier, state: held.state, returnTo: safeReturnPath(held.returnTo) };
    }
  } catch {
    // Not something this app wrote.
  }
  return null;
}

/**
 * Finishes a sign-in on the return address: changes the one-time code for a token at the provider and keeps
 * the token for this tab. Returns the page the person wanted. Throws when the return does not belong to a
 * sign-in this tab began, or the provider does not give a token.
 */
export async function finishSignIn(
  identity: IdentityConfig,
  store: SignInStore,
  query: URLSearchParams,
  origin: string,
  fetcher: typeof fetch = fetch,
  now: () => number = Date.now,
): Promise<string> {
  const pending = readPending(store);
  store.removeItem(PENDING_KEY);
  const code = query.get('code');
  if (!pending || !code || query.get('state') !== pending.state) {
    throw new Error('This return does not belong to a sign-in that this tab began.');
  }
  const answer = await fetcher(`${identity.url}/oauth/v2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      code,
      redirect_uri: returnAddress(origin),
      client_id: identity.clientId,
      code_verifier: pending.verifier,
    }).toString(),
  });
  const tokens = answer.ok
    ? ((await answer.json().catch(() => null)) as { access_token?: unknown; expires_in?: unknown } | null)
    : null;
  if (typeof tokens?.access_token !== 'string' || typeof tokens.expires_in !== 'number') {
    throw new Error('The identity provider did not give a token.');
  }
  store.setItem(
    SESSION_KEY,
    JSON.stringify({ accessToken: tokens.access_token, expiresAt: now() + tokens.expires_in * 1000 }),
  );
  return pending.returnTo;
}

/** The token of the person signed in on this tab, or null when nobody is, or the token has run out. */
export function readSession(store: SignInStore | null, now: number = Date.now()): string | null {
  try {
    const held = JSON.parse(store?.getItem(SESSION_KEY) ?? 'null') as {
      accessToken?: unknown;
      expiresAt?: unknown;
    } | null;
    if (held && typeof held.accessToken === 'string' && typeof held.expiresAt === 'number') {
      return held.expiresAt - MARGIN_MS > now ? held.accessToken : null;
    }
  } catch {
    // Not something this app wrote.
  }
  return null;
}

/** Signs the person out of this tab. */
export function forgetSession(store: SignInStore | null): void {
  try {
    store?.removeItem(SESSION_KEY);
    store?.removeItem(PENDING_KEY);
  } catch {
    // Storage cannot be used: nothing was kept.
  }
}

/** The token for requests to the service: the signed-in person's, read afresh for every request. */
export function createSignInTokenProvider(store: SignInStore | null): AuthTokenProvider {
  return () => readSession(store);
}

/**
 * The account number a signed token names (`sub`), read without checking the token: for display only. The
 * service checks every token itself.
 */
export function subjectOf(token: string): string | null {
  try {
    const part = token.split('.')[1] ?? '';
    const padded = part.replace(/-/g, '+').replace(/_/g, '/') + '='.repeat((4 - (part.length % 4)) % 4);
    const claims = JSON.parse(atob(padded)) as { sub?: unknown };
    return typeof claims.sub === 'string' ? claims.sub : null;
  } catch {
    return null;
  }
}
