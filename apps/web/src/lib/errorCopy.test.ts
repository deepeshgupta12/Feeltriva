import { describe, expect, it } from 'vitest';

import { ApiError } from '@/api/errors';

import { errorCopy } from './errorCopy';

function refused(code: string) {
  return new ApiError({ kind: 'forbidden', status: 403, code, message: 'refused', retryable: false });
}

describe('the wording of a refusal (BUG-052)', () => {
  it('says that the account has no access, when that is the reason', () => {
    const copy = errorCopy(refused('insufficient_scope'));
    expect(copy.title).toBe('Your account can’t use Feeltriva yet');
    expect(copy.message).not.toMatch(/different session/);
  });

  it('keeps the wording for a conversation of another account', () => {
    expect(errorCopy(refused('forbidden')).message).toBe('This assessment belongs to a different session or account.');
  });
});

function unavailable(code: string) {
  return new ApiError({ kind: 'unavailable', status: 503, code, message: 'down', retryable: true });
}

describe('an outage says truthfully what was saved, and how to get help (BUG-077, E194)', () => {
  const SAFETY =
    'If you think you may be seriously ill or in danger, do not wait for this check: contact a doctor or your local emergency service now.';

  it('says nothing was saved when the message could not be read', () => {
    for (const code of ['extraction_unavailable', 'place_reading_unavailable']) {
      const copy = errorCopy(unavailable(code));
      expect(copy.message).toMatch(/Nothing from it was saved/);
      expect(copy.message).not.toMatch(/details are saved/);
      expect(copy.message).toContain(SAFETY);
    }
  });

  it('says no result was made because something written could not be read yet (E199)', () => {
    const copy = errorCopy(unavailable('reading_incomplete'));
    expect(copy.title).toBe('Some of what you wrote couldn’t be read yet');
    expect(copy.message).toMatch(/No result has been produced/);
    expect(copy.message).toContain(SAFETY);
    expect(copy.canRetry).toBe(true);
  });

  it('says the details are saved only when the result could not be made', () => {
    const copy = errorCopy(unavailable('assessment_unavailable'));
    expect(copy.message).toMatch(/Your details are saved/);
    expect(copy.message).toContain(SAFETY);
  });

  it('claims neither when it does not know', () => {
    const copy = errorCopy(unavailable('something_else'));
    expect(copy.message).not.toMatch(/saved/);
    expect(copy.message).toContain(SAFETY);
  });
});
