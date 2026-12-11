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
