/**
 * Public build configuration. Everything read here is compiled into the browser bundle,
 * so it must never contain secrets.
 */
import type { IdentityConfig } from '@/auth/signIn';

export type ServiceMode = 'mock' | 'http';

export interface AppConfig {
  serviceMode: ServiceMode;
  apiBaseUrl: string;
  devAuth: boolean;
  /**
   * Local development only: the name decisions in the internal review workspace are recorded under. It is
   * sent as a development reviewer token, which the API accepts only when its own dev-auth switch is on.
   * `null` when not set; the live review workspace then says that reviewer sign-in is not configured.
   */
  devReviewer: string | null;
  demoTools: boolean;
  /** Milestone 2 (E196): whether people may create their own account; `VITE_SIGN_UP=false` for the pilot. */
  signUp: boolean;
  /**
   * Sign-in on a page of this app (M6.4a3): where the identity provider is and this app's client number
   * there. `null` when not set, or when the development sign-in is on: the two are never mixed.
   */
  identity: IdentityConfig | null;
}

export interface RawEnv {
  VITE_SERVICE_MODE?: string;
  VITE_API_BASE_URL?: string;
  VITE_DEV_AUTH?: string;
  VITE_DEV_REVIEWER?: string;
  VITE_DEMO_TOOLS?: string;
  VITE_SIGN_UP?: string;
  VITE_IDENTITY_URL?: string;
  VITE_IDENTITY_CLIENT_ID?: string;
  DEV?: boolean;
}

export const DEFAULT_API_BASE_URL = 'http://localhost:8000';

export function parseConfig(env: RawEnv): AppConfig {
  const serviceMode: ServiceMode = env.VITE_SERVICE_MODE === 'http' ? 'http' : 'mock';
  const apiBaseUrl = (env.VITE_API_BASE_URL?.trim() || DEFAULT_API_BASE_URL).replace(/\/+$/, '');
  const devAuth = env.VITE_DEV_AUTH === 'true';
  const reviewer = env.VITE_DEV_REVIEWER?.trim() ?? '';
  const devReviewer = devAuth && /^[A-Za-z0-9._-]{1,40}$/.test(reviewer) ? reviewer : null;

  let demoTools = serviceMode === 'mock' || env.DEV === true;
  if (env.VITE_DEMO_TOOLS === 'true') {
    demoTools = true;
  } else if (env.VITE_DEMO_TOOLS === 'false') {
    demoTools = false;
  }

  const identityUrl = (env.VITE_IDENTITY_URL?.trim() ?? '').replace(/\/+$/, '');
  const clientId = env.VITE_IDENTITY_CLIENT_ID?.trim() ?? '';
  const identity =
    serviceMode === 'http' &&
    !devAuth &&
    /^https?:\/\/\S+$/.test(identityUrl) &&
    /^[A-Za-z0-9@._-]{1,80}$/.test(clientId)
      ? { url: identityUrl, clientId }
      : null;

  const signUp = env.VITE_SIGN_UP !== 'false';
  return { serviceMode, apiBaseUrl, devAuth, devReviewer, demoTools, identity, signUp };
}

export const appConfig: AppConfig = parseConfig(import.meta.env);
