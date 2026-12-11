import { createContext, useContext } from 'react';

/**
 * Whether what the app shows is sample content (M5.8d): always in the design demo; in live mode as the service says
 * (`GET /v1/release`). Until the service has said, or when it cannot be asked, content is taken to be sample, so that
 * sample content is never shown as real.
 */
export const SampleContext = createContext<boolean>(true);

export function useSampleContent(): boolean {
  return useContext(SampleContext);
}
