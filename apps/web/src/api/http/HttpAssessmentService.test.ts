import { describe, expect, it, vi } from 'vitest';

import { ApiError } from '../errors';
import type { Session } from '../types';
import {
  DEV_CALLER_KEY,
  createAuthTokenProvider,
  createDevAuthTokenProvider,
  forgetDevSubject,
  rememberedDevSubject,
} from './auth';
import { HttpAssessmentService } from './HttpAssessmentService';

const SESSION_ID = '11111111-1111-4111-8111-111111111111';

const session: Session = {
  session_id: SESSION_ID,
  observation_version: 1,
  state: 'clarifying',
  expires_at: '2030-01-01T00:00:00Z',
  observations: [],
};

function json(body: unknown, status = 200, headers: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...headers } });
}

function errorBody(code: string, retryable = false) {
  return { code, message: `message for ${code}`, retryable, request_id: 'req-123' };
}

type FetchMock = ReturnType<typeof vi.fn<typeof fetch>>;

function createService(fetchMock: FetchMock, token: string | null = 'dev:test-subject') {
  return new HttpAssessmentService({
    baseUrl: 'http://api.test/',
    getAuthToken: () => token,
    fetchImpl: fetchMock,
  });
}

function headersOf(fetchMock: FetchMock, call: number): Record<string, string> {
  const init = fetchMock.mock.calls[call]?.[1];
  return (init?.headers ?? {}) as Record<string, string>;
}

async function rejection(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise;
  } catch (error) {
    expect(error).toBeInstanceOf(ApiError);
    return error as ApiError;
  }
  throw new Error('Expected the request to fail');
}

describe('HttpAssessmentService requests', () => {
  it('targets the OpenAPI paths with bearer auth and JSON bodies', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(session, 201)));
    const service = createService(fetchMock);

    await service.startSession({ consent_version: 'v1', demographics: { age_years: 40 } });

    const [url, init] = fetchMock.mock.calls[0] ?? [];
    expect(url).toBe('http://api.test/v1/sessions');
    expect(init?.method).toBe('POST');
    expect(JSON.parse(init?.body as string)).toEqual({ consent_version: 'v1', demographics: { age_years: 40 } });
    expect(headersOf(fetchMock, 0).Authorization).toBe('Bearer dev:test-subject');
    expect(headersOf(fetchMock, 0)['Content-Type']).toBe('application/json');
    // Health data is never cached and ambient cookies are never sent.
    expect(init?.cache).toBe('no-store');
    expect(init?.credentials).toBe('omit');
  });

  it('sends an Idempotency-Key on every mutation and none on reads', async () => {
    const fetchMock = vi.fn<typeof fetch>((_url, init) =>
      Promise.resolve(
        init?.method === 'DELETE'
          ? json({ session_id: SESSION_ID, status: 'deletion_scheduled', receipt_id: 'r1' })
          : json(session),
      ),
    );
    const service = createService(fetchMock);

    await service.getSession(SESSION_ID);
    await service.submitObservations(SESSION_ID, { observation_version: 1, text: 'sample text' });
    await service.submitAnswer(SESSION_ID, { observation_version: 1, question_id: 'q1', answer: 'yes' });
    await service.deleteSession(SESSION_ID);

    expect(headersOf(fetchMock, 0)['Idempotency-Key']).toBeUndefined();
    const keys = [1, 2, 3].map((call) => headersOf(fetchMock, call)['Idempotency-Key']);
    for (const key of keys) {
      expect(key).toMatch(/^[0-9a-f-]{36}$/);
    }
    expect(new Set(keys).size).toBe(3);
  });

  it('sends no Authorization header when no token is available', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(session)));
    const service = createService(fetchMock, null);

    await service.getSession(SESSION_ID);

    expect(headersOf(fetchMock, 0).Authorization).toBeUndefined();
  });

  it('carries observation_version as a query parameter for next-question', async () => {
    const question = {
      question_id: 'q1',
      wording: 'Sample?',
      answer_schema: { type: 'yes_no_unsure' },
      observation_version: 4,
    };
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(question)));
    const service = createService(fetchMock);

    const result = await service.getNextQuestion(SESSION_ID, 4);

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      `http://api.test/v1/sessions/${SESSION_ID}/next-question?observation_version=4`,
    );
    expect(result?.question_id).toBe('q1');
  });
});

describe('HttpAssessmentService idempotency', () => {
  it('reuses the same key when the same payload is retried after a 503', async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(json(errorBody('assessment_unavailable', true), 503))
      .mockResolvedValueOnce(json(session));
    const service = createService(fetchMock);
    const payload = { observation_version: 1, text: 'sample text' };

    const first = await rejection(service.submitObservations(SESSION_ID, payload));
    expect(first.kind).toBe('unavailable');
    await service.submitObservations(SESSION_ID, payload);

    expect(headersOf(fetchMock, 0)['Idempotency-Key']).toBeDefined();
    expect(headersOf(fetchMock, 1)['Idempotency-Key']).toBe(headersOf(fetchMock, 0)['Idempotency-Key']);
  });

  it('reuses the same key when the network fails and the request is retried', async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockResolvedValueOnce(json(session));
    const service = createService(fetchMock);
    const payload = { observation_version: 1, question_id: 'q1', answer: 'no' };

    const first = await rejection(service.submitAnswer(SESSION_ID, payload));
    expect(first.kind).toBe('network');
    expect(first.retryable).toBe(true);
    await service.submitAnswer(SESSION_ID, payload);

    expect(headersOf(fetchMock, 1)['Idempotency-Key']).toBe(headersOf(fetchMock, 0)['Idempotency-Key']);
  });

  it('uses a new key for a new operation, including the same payload sent again after success', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(session)));
    const service = createService(fetchMock);

    await service.submitObservations(SESSION_ID, { observation_version: 1, text: 'first' });
    await service.submitObservations(SESSION_ID, { observation_version: 1, text: 'second' });
    await service.submitObservations(SESSION_ID, { observation_version: 1, text: 'second' });

    const keys = [0, 1, 2].map((call) => headersOf(fetchMock, call)['Idempotency-Key']);
    expect(new Set(keys).size).toBe(3);
  });

  it('does not keep a key after a version conflict: the resubmission is a new operation', async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(json(errorBody('stale_observation_version'), 409))
      .mockResolvedValueOnce(json(session));
    const service = createService(fetchMock);
    const payload = { observation_version: 1, text: 'sample text' };

    await rejection(service.submitObservations(SESSION_ID, payload));
    await service.submitObservations(SESSION_ID, payload);

    expect(headersOf(fetchMock, 1)['Idempotency-Key']).not.toBe(headersOf(fetchMock, 0)['Idempotency-Key']);
  });

  it('suppresses a duplicate submit while the first is still pending', async () => {
    let release: (response: Response) => void = () => {};
    const fetchMock = vi.fn<typeof fetch>(
      () =>
        new Promise<Response>((resolve) => {
          release = resolve;
        }),
    );
    const service = createService(fetchMock);
    const payload = { observation_version: 1, text: 'sample text' };

    const first = service.submitObservations(SESSION_ID, payload);
    const second = service.submitObservations(SESSION_ID, payload);
    await Promise.resolve();
    await Promise.resolve();
    expect(fetchMock).toHaveBeenCalledTimes(1);

    release(json(session));
    await expect(first).resolves.toMatchObject({ session_id: SESSION_ID });
    await expect(second).resolves.toMatchObject({ session_id: SESSION_ID });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});

describe('HttpAssessmentService responses', () => {
  it('treats 204 from next-question as "no question", not an error', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(new Response(null, { status: 204 })));
    const service = createService(fetchMock);

    await expect(service.getNextQuestion(SESSION_ID, 2)).resolves.toBeNull();
  });

  it('rejects a 204 where a body is required', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(new Response(null, { status: 204 })));
    const service = createService(fetchMock);

    const error = await rejection(service.getSession(SESSION_ID));
    expect(error.kind).toBe('invalid_response');
  });

  it('maps 409 to a version conflict using the Error schema', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('stale_observation_version'), 409)));
    const service = createService(fetchMock);

    const error = await rejection(service.assessSession(SESSION_ID, { observation_version: 1 }));

    expect(error).toMatchObject({
      kind: 'conflict',
      status: 409,
      code: 'stale_observation_version',
      message: 'message for stale_observation_version',
      retryable: false,
      requestId: 'req-123',
    });
  });

  it.each(['stale_observation_version', 'question_not_current', 'questioning_paused'])(
    'treats 409 %s as a conflict that needs the session re-read',
    async (code) => {
      const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody(code), 409)));
      const error = await rejection(
        createService(fetchMock).submitAnswer(SESSION_ID, { observation_version: 1, question_id: 'q1', answer: 'yes' }),
      );
      expect(error.kind).toBe('conflict');
    },
  );

  it('treats 403 session_expired as an ended session, not as a permission problem', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('session_expired'), 403)));
    const error = await rejection(createService(fetchMock).getSession(SESSION_ID));
    expect(error.kind).toBe('unauthenticated');
    expect(error.status).toBe(403);
  });

  it('keeps the key and asks for a retry when the same request is still in progress', async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValueOnce(json(errorBody('request_in_progress', true), 409))
      .mockResolvedValueOnce(json(session));
    const service = createService(fetchMock);
    const payload = { observation_version: 1, text: 'sample text' };

    const error = await rejection(service.submitObservations(SESSION_ID, payload));
    expect(error).toMatchObject({ kind: 'in_progress', retryable: true });
    await service.submitObservations(SESSION_ID, payload);
    expect(headersOf(fetchMock, 1)['Idempotency-Key']).toBe(headersOf(fetchMock, 0)['Idempotency-Key']);
  });

  it('distinguishes an idempotency-key conflict from a version conflict', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('idempotency_key_conflict'), 409)));
    const service = createService(fetchMock);

    const error = await rejection(service.assessSession(SESSION_ID, { observation_version: 1 }));
    expect(error.kind).toBe('idempotency_conflict');
  });

  it('maps 503 to "unavailable" and keeps the server retryable flag and request id', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('assessment_unavailable', true), 503)));
    const service = createService(fetchMock);

    const error = await rejection(service.assessSession(SESSION_ID, { observation_version: 1 }));

    expect(error).toMatchObject({ kind: 'unavailable', status: 503, retryable: true, requestId: 'req-123' });
  });

  it.each([
    [401, 'unauthenticated'],
    [403, 'forbidden'],
    [404, 'not_found'],
    [422, 'validation'],
    [400, 'validation'],
    [429, 'rate_limited'],
    [500, 'unavailable'],
  ] as const)('maps HTTP %i to "%s"', async (status, kind) => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('some_code'), status)));
    const service = createService(fetchMock);

    const error = await rejection(service.getSession(SESSION_ID));
    expect(error.kind).toBe(kind);
    expect(error.status).toBe(status);
  });

  it('reads the current assessment, and takes "none for these details" as an answer, not a failure', async () => {
    const none = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('no_current_assessment'), 404)));
    await expect(createService(none).getCurrentAssessment(SESSION_ID)).resolves.toBeNull();
    const [url, init] = none.mock.calls[0]!;
    expect(url).toBe(`http://api.test/v1/sessions/${SESSION_ID}/assessment`);
    expect(init?.method).toBe('GET');
    expect(headersOf(none, 0)['Idempotency-Key']).toBeUndefined();
    // A session that is missing answers 404 as well, with another code: that stays a failure.
    const gone = vi.fn<typeof fetch>(() => Promise.resolve(json(errorBody('session_not_found'), 404)));
    expect((await rejection(createService(gone).getCurrentAssessment(SESSION_ID))).kind).toBe('not_found');
  });

  it('reads Retry-After on 429', async () => {
    const fetchMock = vi.fn<typeof fetch>(() =>
      Promise.resolve(json(errorBody('rate_limited', true), 429, { 'Retry-After': '12' })),
    );
    const service = createService(fetchMock);

    const error = await rejection(service.getSession(SESSION_ID));
    expect(error.retryAfterSeconds).toBe(12);
  });

  it('falls back safely when an error response is not the Error schema', async () => {
    const fetchMock = vi.fn<typeof fetch>(() =>
      Promise.resolve(new Response('<html>Bad gateway</html>', { status: 502 })),
    );
    const service = createService(fetchMock);

    const error = await rejection(service.getSession(SESSION_ID));
    expect(error).toMatchObject({ kind: 'unavailable', status: 502, code: 'http_502', retryable: true });
  });

  it('rejects a 2xx body that does not match the contract instead of rendering it', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json({ session_id: SESSION_ID, state: 'clarifying' })));
    const service = createService(fetchMock);

    const error = await rejection(service.getSession(SESSION_ID));
    expect(error.kind).toBe('invalid_response');
  });

  it('rejects an assessment with more than three candidates', async () => {
    const candidate = {
      disease_id: 'd',
      name: 'n',
      explanation: 'e',
      supporting_observation_ids: [],
      conflicting_observation_ids: [],
      evidence_ids: [],
    };
    const assessment = {
      assessment_id: 'a',
      session_id: SESSION_ID,
      observation_version: 1,
      status: 'provisional',
      urgency: 'not_assessed',
      candidates: [candidate, candidate, candidate, candidate],
      unknowns: [],
      next_action: { type: 'show_summary', text: 't' },
      evidence_ids: [],
      versions: { knowledge: null, rules: null, model: null, prompt: null },
      evidence: [],
    };
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(assessment)));
    const service = createService(fetchMock);

    const error = await rejection(service.assessSession(SESSION_ID, { observation_version: 1 }));
    expect(error.kind).toBe('invalid_response');
  });
});

describe('dev auth token provider', () => {
  it('issues one anonymous dev:<uuid> token per provider and holds it in memory only', async () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem');
    const provider = createDevAuthTokenProvider();

    const first = await provider();
    const second = await provider();

    expect(first).toMatch(/^dev:[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    expect(second).toBe(first);
    expect(await createDevAuthTokenProvider()()).not.toBe(first);
    expect(setItem).not.toHaveBeenCalled();
  });

  it('does not fake a token when dev auth is off', async () => {
    expect(await createAuthTokenProvider({ devAuth: false })()).toBeNull();
    expect(await createAuthTokenProvider({ devAuth: true })()).toMatch(/^dev:/);
  });
});

describe('the terms', () => {
  const terms = {
    consent_id: 'terms',
    version: 'terms-1',
    status: 'draft',
    language: 'en',
    region: 'IN',
    title: 'Before you start',
    sections: [{ heading: 'What this is', paragraphs: ['One paragraph.'] }],
    acknowledgement: 'I agree.',
    training: { label: 'You may also use it.', explanation: 'A separate choice.' },
  };

  it('are read from the service without an Idempotency-Key', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(terms)));
    await expect(createService(fetchMock).getConsent()).resolves.toEqual(terms);
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe('http://api.test/v1/consent');
    expect(init?.method).toBe('GET');
    expect(headersOf(fetchMock, 0)['Idempotency-Key']).toBeUndefined();
  });

  it.each([
    ['no version', { ...terms, version: '' }],
    ['no sections', { ...terms, sections: [] }],
    ['a section without paragraphs', { ...terms, sections: [{ heading: 'What this is' }] }],
    ['no acknowledgement', { ...terms, acknowledgement: undefined }],
    ['no separate choice', { ...terms, training: undefined }],
    ['an unknown status', { ...terms, status: 'final' }],
  ])('are not shown in part: %s', async (_name, incomplete) => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(incomplete)));
    expect((await rejection(createService(fetchMock).getConsent())).kind).toBe('invalid_response');
  });

  it('send the separate choice with the start only when the caller gives it', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(session, 201)));
    await createService(fetchMock).startSession({ consent_version: 'terms-1', training_consent: true });
    expect(JSON.parse(fetchMock.mock.calls[0]?.[1]?.body as string)).toEqual({
      consent_version: 'terms-1',
      training_consent: true,
    });
  });
});

describe('saved history', () => {
  const item = {
    session_id: SESSION_ID,
    title: 'A kept check',
    started_at: '2026-01-05T09:30:00Z',
    state: 'result_ready',
    ended: false,
    summary_available: true,
  };

  it('reads the list of kept conversations', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json({ sessions: [item] })));
    await expect(createService(fetchMock).listSessions()).resolves.toEqual([item]);
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe('http://api.test/v1/sessions');
    expect(init?.method).toBe('GET');
  });

  it.each([
    ['no list', {}],
    ['an entry without a start', { sessions: [{ ...item, started_at: undefined }] }],
    ['an entry whose start is not a time', { sessions: [{ ...item, started_at: 'soon' }] }],
    ['an entry that does not say whether it has ended', { sessions: [{ ...item, ended: 'no' }] }],
    ['a title that is not text', { sessions: [{ ...item, title: 7 }] }],
  ])('does not show a list in part: %s', async (_name, body) => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(body)));
    expect((await rejection(createService(fetchMock).listSessions())).kind).toBe('invalid_response');
  });

  it('asks for every conversation, kept or not, when the person is to delete them (BUG-080)', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json({ sessions: [item] })));
    await expect(createService(fetchMock).listSessions({ includeUnsaved: true })).resolves.toEqual([item]);
    expect(fetchMock.mock.calls[0]![0]).toBe('http://api.test/v1/sessions?include_unsaved=true');
  });

  it('asks the service to delete every conversation of the caller at once (the owner’s audit)', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json({ status: 'deletion_scheduled', deleted: 101 })));
    await expect(createService(fetchMock).deleteAllSessions()).resolves.toEqual({
      status: 'deletion_scheduled',
      deleted: 101,
    });
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe('http://api.test/v1/sessions');
    expect(init?.method).toBe('DELETE');
    const broken = vi.fn<typeof fetch>(() => Promise.resolve(json({ status: 'deletion_scheduled' })));
    expect((await rejection(createService(broken).deleteAllSessions())).kind).toBe('invalid_response');
  });

  it('reads the person’s own words and answers of a conversation opened again (BUG-084)', async () => {
    const body = {
      session_id: SESSION_ID,
      entries: [
        { kind: 'message', text: 'sample words', created_at: '2026-01-05T09:30:00Z' },
        { kind: 'answer', question: 'A question?', text: 'Yes', created_at: '2026-01-05T09:31:00Z' },
      ],
    };
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json(body)));
    await expect(createService(fetchMock).getTranscript(SESSION_ID)).resolves.toEqual(body);
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe(`http://api.test/v1/sessions/${SESSION_ID}/transcript`);
    expect(init?.method).toBe('GET');
    const broken = vi.fn<typeof fetch>(() =>
      Promise.resolve(json({ session_id: SESSION_ID, entries: [{ kind: 'x' }] })),
    );
    expect((await rejection(createService(broken).getTranscript(SESSION_ID))).kind).toBe('invalid_response');
  });

  it('changes the title or the choice to keep with PATCH and no Idempotency-Key', async () => {
    const fetchMock = vi.fn<typeof fetch>(() => Promise.resolve(json({ ...session, saved: true, title: 'New' })));
    const updated = await createService(fetchMock).updateSession(SESSION_ID, { title: 'New' });
    expect(updated.title).toBe('New');
    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe(`http://api.test/v1/sessions/${SESSION_ID}`);
    expect(init?.method).toBe('PATCH');
    expect(JSON.parse(init?.body as string)).toEqual({ title: 'New' });
    expect(headersOf(fetchMock, 0)['Idempotency-Key']).toBeUndefined();
  });
});

describe('the development caller of a browser', () => {
  const NAME = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

  it('is the same after a reload, and a new one once it is forgotten', async () => {
    const first = await createAuthTokenProvider({ devAuth: true, storage: window.localStorage })();
    expect(first).toMatch(/^dev:/);
    expect(window.localStorage.getItem(DEV_CALLER_KEY)).toMatch(NAME);
    // A reload builds the provider again; the browser still has the name.
    expect(await createAuthTokenProvider({ devAuth: true, storage: window.localStorage })()).toBe(first);

    forgetDevSubject(window.localStorage);
    expect(window.localStorage.getItem(DEV_CALLER_KEY)).toBeNull();
    expect(await createAuthTokenProvider({ devAuth: true, storage: window.localStorage })()).not.toBe(first);
  });

  it('stores a random name and nothing else, and only with the development sign-in', async () => {
    await createAuthTokenProvider({ devAuth: false, storage: window.localStorage })();
    expect(window.localStorage).toHaveLength(0);
    await createAuthTokenProvider({ devAuth: true, storage: window.localStorage })();
    expect(Object.keys(window.localStorage)).toEqual([DEV_CALLER_KEY]);
  });

  it('does not take a stored value that is not a name it gave', () => {
    window.localStorage.setItem(DEV_CALLER_KEY, 'someone-else"; drop');
    const name = rememberedDevSubject(window.localStorage);
    expect(name).toMatch(NAME);
    expect(window.localStorage.getItem(DEV_CALLER_KEY)).toBe(name);
  });

  it('lasts for the page where storage cannot be used', () => {
    const blocked = {
      getItem: () => {
        throw new Error('storage is blocked');
      },
      setItem: () => {
        throw new Error('storage is blocked');
      },
      removeItem: () => {
        throw new Error('storage is blocked');
      },
    };
    expect(rememberedDevSubject(blocked)).toMatch(NAME);
    expect(rememberedDevSubject(null)).toMatch(NAME);
    expect(() => forgetDevSubject(blocked)).not.toThrow();
  });
});
