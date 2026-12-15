import type { components } from './generated/schema';

/** E2E1d (E166): the privacy details the owner approved, as the service gives them. */
export type PrivacyDetails = components['schemas']['PrivacyDetails'];

/** Read without an account (the details are read before signing up); null when they cannot be had. */
export async function fetchPrivacy(apiBaseUrl: string, fetcher: typeof fetch = fetch): Promise<PrivacyDetails | null> {
  try {
    const answer = await fetcher(`${apiBaseUrl}/v1/privacy`);
    return answer.ok ? ((await answer.json()) as PrivacyDetails) : null;
  } catch {
    return null;
  }
}
