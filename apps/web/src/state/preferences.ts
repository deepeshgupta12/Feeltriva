/**
 * What this app writes to browser storage, and nothing else:
 *
 * - interface preferences that say nothing about a person's health (the navigation, and whether new checks
 *   are kept in the person's list);
 * - with the development sign-in only, the random name this browser was given (`DEV_CALLER_KEY`), so that the
 *   same caller comes back after a reload.
 *
 * Health information (symptoms, answers, results, summaries, session ids) must never be
 * stored here or anywhere else that survives a reload. Add a key to this allow-list only
 * if its value says nothing about a person's health.
 */
import { DEV_CALLER_KEY } from '@/api/http/auth';

export const NAV_COLLAPSED_KEY = 'feeltriva.ui.navCollapsed';
export const SAVED_HISTORY_KEY = 'feeltriva.ui.savedHistory';

export const ALLOWED_STORAGE_KEYS: readonly string[] = [NAV_COLLAPSED_KEY, SAVED_HISTORY_KEY, DEV_CALLER_KEY];

export function readNavCollapsed(): boolean {
  try {
    return globalThis.localStorage.getItem(NAV_COLLAPSED_KEY) === 'true';
  } catch {
    // Storage can be unavailable (private mode, blocked cookies). The default is fine.
    return false;
  }
}

export function writeNavCollapsed(collapsed: boolean): void {
  try {
    globalThis.localStorage.setItem(NAV_COLLAPSED_KEY, collapsed ? 'true' : 'false');
  } catch {
    // Ignore: the preference simply will not persist.
  }
}

/** Whether new checks are kept in the person's list: what they chose last, or `fallback` if they never chose. */
export function readSavedHistory(fallback: boolean): boolean {
  try {
    const stored = globalThis.localStorage.getItem(SAVED_HISTORY_KEY);
    return stored === null ? fallback : stored === 'true';
  } catch {
    return fallback;
  }
}

export function writeSavedHistory(enabled: boolean): void {
  try {
    globalThis.localStorage.setItem(SAVED_HISTORY_KEY, enabled ? 'true' : 'false');
  } catch {
    // Ignore: the preference simply will not persist.
  }
}

/** The browser's storage, or none where it cannot be used (private mode, blocked storage). */
export function browserStorage(): Storage | null {
  try {
    return globalThis.localStorage;
  } catch {
    return null;
  }
}
