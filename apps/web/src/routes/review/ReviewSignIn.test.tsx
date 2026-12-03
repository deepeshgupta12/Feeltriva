/** The reviewer's sign-in (M6.4a4): the review workspace with sign-in set up, the service stood in. */
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { HttpLiveReviewApi, ReviewApiError, SIGNED_IN_REVIEWER, writtenBy } from '@/api/liveReview';
import { App } from '@/App';
import { PENDING_KEY, SESSION_KEY, subjectOf } from '@/auth/signIn';
import { loadPage } from '@/lib/pageLoad';
import { AppProviders } from '@/state/AppProviders';
import { createAppServices } from '@/state/services';
import { TEST_CONFIG } from '@/test/harness';

vi.mock('@/lib/pageLoad', () => ({ loadPage: vi.fn() }));

const IDENTITY = { url: 'http://localhost:8085', clientId: 'client-1' };
const CONFIG = { ...TEST_CONFIG, serviceMode: 'http' as const, demoTools: false, identity: IDENTITY };

/** A token as the provider signs it, for display tests: only its middle part is read here. */
function token(sub: string): string {
  const part = btoa(JSON.stringify({ sub, aud: ['x'] }))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '');
  return `eyJhbGciOiJSUzI1NiJ9.${part}.signature`;
}

function signIn(sub = '402158128906371078') {
  sessionStorage.setItem(SESSION_KEY, JSON.stringify({ accessToken: token(sub), expiresAt: Date.now() + 3_600_000 }));
}

/** The service: answers every review route with `status`, and records the Authorization it was sent. */
function service(status: number) {
  const sent: (string | null)[] = [];
  const fetcher = vi.fn((_: unknown, init?: RequestInit) => {
    sent.push(new Headers(init?.headers).get('Authorization'));
    const body =
      status === 200
        ? { sources: 14, disease_candidates: 960, statements: { pending: 2 } }
        : { code: 'forbidden', message: 'You do not have access to this resource.' };
    return Promise.resolve(new Response(JSON.stringify(body), { status }));
  });
  vi.stubGlobal('fetch', fetcher);
  return sent;
}

function renderReview(route = '/review') {
  const services = createAppServices(CONFIG);
  render(
    <MemoryRouter initialEntries={[route]}>
      <AppProviders services={services}>
        <App />
      </AppProviders>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

beforeEach(() => {
  sessionStorage.clear();
  vi.mocked(loadPage).mockClear();
});
afterEach(() => {
  vi.unstubAllGlobals();
});

describe('the review workspace with sign-in set up', () => {
  it('takes somebody who is not signed in to sign-in, and back to the workspace afterwards', async () => {
    const sent = service(200);
    renderReview('/review/diseases');
    expect(await screen.findByText('Taking you to sign in…')).toBeInTheDocument();
    await waitFor(() => expect(loadPage).toHaveBeenCalledTimes(1));
    expect(vi.mocked(loadPage).mock.calls[0]?.[0]).toMatch(/^http:\/\/localhost:8085\/oauth\/v2\/authorize\?/);
    expect(JSON.parse(sessionStorage.getItem(PENDING_KEY) ?? '{}')).toMatchObject({ returnTo: '/review/diseases' });
    expect(sent).toEqual([]); // the service was not asked
  });

  it('opens for an account the service accepts as a reviewer, and sends that account’s token', async () => {
    signIn();
    const sent = service(200);
    renderReview();
    expect(await screen.findByText('Your decisions are saved under your account')).toBeInTheDocument();
    expect(sent.length).toBeGreaterThan(0);
    expect(sent.every((value) => value === `Bearer ${token('402158128906371078')}`)).toBe(true);
    expect(sent.some((value) => value?.includes('dev-reviewer'))).toBe(false);
    const header = screen.getByRole('banner');
    expect(within(header).getByRole('button', { name: 'Sign out' })).toBeInTheDocument();
  });

  it('says in plain words that an account without the reviewer’s role cannot open it, and shows nothing of it', async () => {
    signIn();
    service(403);
    const user = renderReview();
    expect(
      await screen.findByRole('heading', { level: 1, name: 'This account cannot open the review workspace' }),
    ).toBeInTheDocument();
    expect(screen.getByText(/has not been given the reviewer’s role/)).toBeInTheDocument();
    expect(screen.queryByRole('navigation', { name: 'Internal review sections' })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Sign out' }));
    expect(sessionStorage.getItem(SESSION_KEY)).toBeNull();
    expect(loadPage).toHaveBeenCalledWith('/');
  });

  it('says so when the service cannot be reached, without calling the account a non-reviewer', async () => {
    signIn();
    service(503);
    renderReview();
    expect(
      await screen.findByRole('heading', { name: 'The review workspace cannot be reached at the moment' }),
    ).toBeInTheDocument();
  });
});

describe('the review client with sign-in', () => {
  it('sends the signed-in token, says decisions are saved under the account, and asks nothing when signed out', async () => {
    let current: string | null = token('acc-1');
    const fetchImpl = vi.fn<typeof fetch>(() => Promise.resolve(new Response('{}', { status: 200 })));
    const api = new HttpLiveReviewApi({
      baseUrl: 'http://api.test',
      devReviewer: 'owner', // not used when a token is given
      getAuthToken: () => current,
      fetchImpl,
    });
    expect(api.reviewer).toBe(SIGNED_IN_REVIEWER);
    await api.get('/overview');
    expect(fetchImpl.mock.calls[0]?.[1]?.headers).toEqual({ Authorization: `Bearer ${token('acc-1')}` });
    expect(api.account()).toBe('acc-1');
    expect(writtenBy(api, 'acc-1')).toBe('you');
    expect(writtenBy(api, 'acc-2')).toBe('acc-2');
    current = null;
    await expect(api.get('/overview')).rejects.toEqual(
      new ReviewApiError(401, 'signed_out', 'You are signed out. Sign in again to use the review workspace.'),
    );
    expect(fetchImpl).toHaveBeenCalledTimes(1);
    expect(api.account()).toBeNull();
  });

  it('reads the account number of a token for display, and nothing from a value that is not one', () => {
    expect(subjectOf(token('402158128906371078'))).toBe('402158128906371078');
    for (const bad of ['', 'not-a-token', 'a.b.c', 'a.e30.c']) {
      expect(subjectOf(bad)).toBeNull();
    }
  });
});
