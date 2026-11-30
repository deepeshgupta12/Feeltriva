import { uuid } from '@/lib/uuid';

/**
 * Supplies the bearer token for API requests. Returning `null` sends no Authorization
 * header; the API then answers 401 and the UI shows its signed-out state.
 */
export type AuthTokenProvider = () => string | null | Promise<string | null>;

/**
 * Local development auth (`VITE_DEV_AUTH=true`).
 *
 * The subject is a random UUID. It is anonymous and is not an account. The backend accepts
 * `Bearer dev:<subject>` only when its own dev-auth switch is on, which the service refuses
 * outside development and test.
 */
export function createDevAuthTokenProvider(subject: string = uuid()): AuthTokenProvider {
  const token = `dev:${subject}`;
  return () => token;
}

/** Where the development sign-in keeps the name it gave this browser. */
export const DEV_CALLER_KEY = 'feeltriva.dev.caller';
const DEV_CALLER = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

/**
 * The development caller of this browser: the one it was given before, or a new one that is remembered
 * from now on (M3.10a). Without it every page load was a new caller, and the checks a person chose to keep
 * could not be found again after a reload.
 *
 * What is stored is a random name. It says nothing about a person or their health; the checks themselves
 * stay on the service. Where storage cannot be used, the name lasts for the page, as it did before.
 */
export function rememberedDevSubject(storage: Pick<Storage, 'getItem' | 'setItem'> | null): string {
  try {
    const known = storage?.getItem(DEV_CALLER_KEY);
    if (known && DEV_CALLER.test(known)) {
      return known;
    }
    const fresh = uuid();
    storage?.setItem(DEV_CALLER_KEY, fresh);
    return fresh;
  } catch {
    return uuid();
  }
}

/** Forgets the development caller of this browser. The next page load is a new caller. */
export function forgetDevSubject(storage: Pick<Storage, 'removeItem'> | null): void {
  try {
    storage?.removeItem(DEV_CALLER_KEY);
  } catch {
    // Nothing was stored, or storage cannot be used: there is nothing to forget.
  }
}

/**
 * TODO(auth): real authentication boundary.
 *
 * Production needs a token provider backed by the product's identity provider (for example
 * an OIDC session that yields a short-lived JWT for the API audience). That integration
 * does not exist yet and is deliberately not faked here. Until it does, non-dev builds send
 * no Authorization header, so a protected API responds 401 and nothing private is rendered.
 *
 * Replace this function; `HttpAssessmentService` needs no other change.
 */
export function createUnconfiguredAuthTokenProvider(): AuthTokenProvider {
  return () => null;
}

export function createAuthTokenProvider(options: {
  devAuth: boolean;
  /** Where the development caller is remembered. Left out, it lasts for the page only. */
  storage?: Pick<Storage, 'getItem' | 'setItem'> | null;
}): AuthTokenProvider {
  if (!options.devAuth) {
    return createUnconfiguredAuthTokenProvider();
  }
  return createDevAuthTokenProvider(options.storage ? rememberedDevSubject(options.storage) : uuid());
}
