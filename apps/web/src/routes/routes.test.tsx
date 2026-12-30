/**
 * Route-level render tests: the whole app is rendered against the in-memory mock service
 * and driven the way a person would use it.
 */
import { screen, waitFor, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import { ApiError } from '@/api/errors';
import { DEMO_BANNER_TEXT } from '@/components/DemoBanner';
import { MockAssessmentService } from '@/api/mock/MockAssessmentService';
import { DEMO_CONSENT } from '@/fixtures/demoConsent';
import { SAMPLE_INTAKE_TEXT } from '@/fixtures/sampleContent';
import { DEV_CALLER_KEY } from '@/api/http/auth';
import { loadPage } from '@/lib/pageLoad';
import { ALLOWED_STORAGE_KEYS, NAV_COLLAPSED_KEY, SAVED_HISTORY_KEY } from '@/state/preferences';
import { currentObservations } from '@/state/selectors';
import { createAppServices } from '@/state/services';
import { createTestServices, renderApp, seedScenario, TEST_CONFIG } from '@/test/harness';

// A fresh page load cannot happen inside a test; what matters is that it is asked for.
vi.mock('@/lib/pageLoad', () => ({ loadPage: vi.fn() }));

const RESULT_ORDER = [
  'What to do next',
  'What we understood',
  'Possible explanations',
  'What is still uncertain',
  'Your consultation summary',
  'Sources',
];

/** E212: after the first message the person is asked for anything else; these tests go on to the questions. */
async function nothingElse(user: { click: (element: Element) => Promise<void> }) {
  await screen.findByRole('heading', { name: 'Is there anything else you’ve noticed?' });
  await user.click(screen.getByRole('button', { name: 'Nothing else' }));
}

function sectionHeadings(): string[] {
  return within(screen.getByRole('main'))
    .getAllByRole('heading', { level: 2 })
    .map((heading) => heading.textContent ?? '');
}

describe('demo banner', () => {
  it.each([
    '/',
    '/start',
    '/history',
    '/settings/privacy',
    '/conditions/demo.possibility_a',
    '/review',
    '/no-such-page',
  ])('is present on %s', async (route) => {
    renderApp(route);
    expect(await screen.findByText(DEMO_BANNER_TEXT)).toBeInTheDocument();
    expect(screen.getByRole('region', { name: 'Demo notice' })).toBeInTheDocument();
    expect(await screen.findByRole('heading', { level: 1 })).toBeInTheDocument();
  });

  it('stays present on a result and on the consultation summary', async () => {
    const { services, sessionId } = await seedScenario('correction');
    const view = renderApp(`/results/${sessionId}`, services);
    expect(await screen.findByText(DEMO_BANNER_TEXT)).toBeInTheDocument();
    view.unmount();

    renderApp(`/summary/${sessionId}`, services);
    expect(await screen.findByText(DEMO_BANNER_TEXT)).toBeInTheDocument();
    // The export itself carries the demo label in its header and footer.
    const document_ = await screen.findByRole('article', { name: 'Consultation summary document' });
    expect(within(document_).getAllByText('Design demo · Sample information')).toHaveLength(2);
  });
});

describe('results screen', () => {
  it('renders the six sections in the required order', async () => {
    const { services, route } = await seedScenario('correction');
    renderApp(route, services);

    await screen.findByRole('heading', { level: 2, name: 'What to do next' });
    expect(sectionHeadings()).toEqual(RESULT_ORDER);
  });

  it('labels explanations as possible and sample, with no probability or diagnosis wording', async () => {
    const { services, route } = await seedScenario('correction');
    renderApp(route, services);

    const card = (await screen.findByRole('heading', { level: 3, name: 'Illustrative possibility A' })).closest(
      'article',
    )!;
    // The first card, in the service's order, is named the closest match (M5.8c); the others stay possible.
    expect(within(card).getByText('The closest match to what you described')).toBeInTheDocument();
    const cards = screen.getAllByRole('article').filter((item) => within(item).queryByText('Details that fit'));
    expect(screen.getAllByText('The closest match to what you described')).toHaveLength(1);
    expect(screen.queryAllByText('Possible explanation')).toHaveLength(cards.length - 1);
    expect(within(card).getByText('Sample · not a real condition')).toBeInTheDocument();
    expect(within(card).getByRole('heading', { name: 'Details that fit' })).toBeInTheDocument();
    expect(within(card).getByRole('heading', { name: 'Details that need clarification' })).toBeInTheDocument();
    expect(within(card).getByRole('button', { name: /View supporting information/ })).toBeEnabled();

    const text = screen.getByRole('main').textContent ?? '';
    expect(text).not.toMatch(/\d\s?%/);
    expect(text).not.toMatch(/You have |Diagnosis confirmed|likely|probab/i);
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument();
    expect(screen.queryByRole('meter')).not.toBeInTheDocument();
  });

  it('marks the result stale after a correction and refreshes it on request', async () => {
    const { services, route, sessionId } = await seedScenario('correction');
    const { user } = renderApp(route, services);
    await screen.findByRole('heading', { level: 3, name: 'Illustrative possibility B' });

    await user.click(screen.getByRole('button', { name: 'Remove or correct: Sample symptom B' }));
    const dialog = await screen.findByRole('dialog', { name: 'Remove or correct this detail' });
    // Nothing is preselected in a correction.
    for (const radio of within(dialog).getAllByRole('radio')) {
      expect(radio).not.toBeChecked();
    }
    await user.click(within(dialog).getByRole('radio', { name: /I don’t have this/ }));
    await user.click(within(dialog).getByRole('button', { name: 'Save change' }));

    expect(await screen.findByRole('heading', { name: 'This result needs updating' })).toBeInTheDocument();
    // A stale result cannot imply it is current: no primary action, explanation actions disabled.
    expect(screen.queryByRole('link', { name: 'Prepare consultation summary' })).not.toBeInTheDocument();
    for (const button of screen.getAllByRole('button', { name: /View supporting information/ })) {
      expect(button).toBeDisabled();
    }
    const requestsBefore = services.mock.requestLog.filter((entry) => entry.path.endsWith('/assessments')).length;

    await user.click(screen.getByRole('button', { name: 'Update result' }));

    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'This result needs updating' })).not.toBeInTheDocument(),
    );
    expect(services.mock.requestLog.filter((entry) => entry.path.endsWith('/assessments'))).toHaveLength(
      requestsBefore + 1,
    );
    expect(screen.queryByRole('heading', { level: 3, name: 'Illustrative possibility B' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Prepare consultation summary' })).toBeInTheDocument();
    expect(services.registry.get(sessionId)?.controller.getSnapshot().session?.state).toBe('result_ready');
  });

  it('shows no reassurance when information is insufficient', async () => {
    const { services, route } = await seedScenario('insufficient');
    renderApp(route, services);

    await screen.findByRole('heading', { level: 2, name: 'What to do next' });
    const main = screen.getByRole('main');
    expect(within(main).getByText(/This is an incomplete result, not a\s+reassuring one/)).toBeInTheDocument();
    expect(within(main).getAllByText('Urgency not assessed').length).toBeGreaterThan(0);
    expect(within(main).getByText(/This does not mean your situation is low urgency/)).toBeInTheDocument();
    // No normal / routine / low-risk badge anywhere.
    expect(within(main).queryByText('Routine')).not.toBeInTheDocument();
    expect(within(main).queryByText(/low risk|looks fine|nothing to worry|normal result/i)).not.toBeInTheDocument();
    // No explanation cards; what is missing is explained and the next approved question is offered.
    expect(screen.queryByRole('article')).not.toBeInTheDocument();
    expect(within(main).getByText(/None are shown, because there isn’t enough information/)).toBeInTheDocument();
    expect(
      within(main).getByText(/Sample missing detail: the sample measurement has not been provided/),
    ).toBeInTheDocument();
    expect(within(main).getByRole('link', { name: 'Answer the next question' })).toBeInTheDocument();
  });

  it('says what would help and leads back to add it when no explanation can be shown (E212)', async () => {
    const { services, route, sessionId } = await seedScenario('insufficient');
    renderApp(route, services);
    const section = (await screen.findByRole('heading', { level: 2, name: 'Possible explanations' })).closest(
      'section',
    )!;
    expect(
      within(section).getByText(/Another symptom, when it started, or what makes it better or worse can help/),
    ).toBeInTheDocument();
    expect(within(section).getByRole('link', { name: 'Add or correct details' })).toHaveAttribute(
      'href',
      `/assess/${sessionId}`,
    );
  });

  it('withholds a candidate explanation when its evidence is missing', async () => {
    const { services, route, sessionId } = await seedScenario('evidence_missing');
    renderApp(route, services);

    expect(await screen.findByRole('heading', { name: 'Incomplete result' })).toBeInTheDocument();
    // The service did send the candidate; the screen refuses to render it without support.
    const assessment = services.registry.get(sessionId)?.controller.getSnapshot().assessment;
    expect(assessment?.candidates.map((candidate) => candidate.name)).toEqual(['Illustrative possibility A']);
    expect(screen.queryByRole('heading', { name: 'Illustrative possibility A' })).not.toBeInTheDocument();
    expect(screen.queryByRole('article')).not.toBeInTheDocument();
    expect(screen.getByText('No sources were supplied with this result.')).toBeInTheDocument();
  });

  it('shows no result and no guess when the assessment service is unavailable', async () => {
    const { services, route } = await seedScenario('unavailable');
    const { user } = renderApp(route, services);

    expect(await screen.findByRole('heading', { name: 'We couldn’t complete this assessment' })).toBeInTheDocument();
    expect(sectionHeadings()).toEqual(['We couldn’t complete this assessment', 'What we understood']);
    expect(screen.queryByRole('article')).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'View consultation summary' })).toBeInTheDocument();

    // Opening the page did not trigger a hidden retry, and a manual retry still invents nothing.
    const attempts = () => services.mock.requestLog.filter((entry) => entry.path.endsWith('/assessments')).length;
    const before = attempts();
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(attempts()).toBe(before + 1));
    expect(screen.getByRole('heading', { name: 'We couldn’t complete this assessment' })).toBeInTheDocument();

    services.mock.setOutage(false);
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('heading', { level: 2, name: 'What to do next' })).toBeInTheDocument();
  });
});

describe('urgent handoff', () => {
  it('stops routine questioning in the conversation and announces the urgent state once', async () => {
    const { services, route } = await seedScenario('urgent');
    renderApp(route, services);

    const alert = await screen.findByRole('alert');
    expect(within(alert).getByRole('heading', { name: 'This needs urgent attention' })).toBeInTheDocument();
    expect(within(alert).getByText('Urgent-state preview')).toBeInTheDocument();
    expect(within(alert).getByText('Sample action text')).toBeInTheDocument();
    expect(within(alert).getByText(/Sample urgent action: placeholder text/)).toBeInTheDocument();
    expect(screen.getAllByRole('alert')).toHaveLength(1);

    expect(screen.queryByText('Follow-up question')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Send answer' })).not.toBeInTheDocument();
    // E213: another warning sign can still be told; routine questions stay paused.
    expect(screen.getByLabelText('Tell us about any other warning sign')).toBeInTheDocument();
    expect(screen.getAllByText(/Routine questions are paused/).length).toBeGreaterThan(0);
    // No hardcoded emergency number, and no claim that anyone was called.
    expect(screen.getByRole('main').textContent).not.toMatch(/\b(911|999|112|000)\b|we(’|')ve called|calling/i);
  });

  it('keeps the urgent guidance on screen while another warning sign is told and checked (E213)', async () => {
    const { services, route, sessionId } = await seedScenario('urgent');
    const { user } = renderApp(route, services);
    await screen.findByText(/Sample urgent action: placeholder text/);
    const before = services.registry.get(sessionId)!.controller.getSnapshot().session!.observation_version;
    await user.type(screen.getByLabelText('Tell us about any other warning sign'), 'and now I feel faint');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    await screen.findByText('and now I feel faint');
    expect(screen.getByText(/Sample urgent action: placeholder text/)).toBeInTheDocument();
    expect(screen.queryByText('Loading the recommended action…')).not.toBeInTheDocument();
    await waitFor(() => {
      const snapshot = services.registry.get(sessionId)!.controller.getSnapshot();
      expect(snapshot.session!.observation_version).toBeGreaterThan(before);
      expect(snapshot.assessment?.observation_version).toBe(snapshot.session!.observation_version); // checked again
    });
    expect(screen.getAllByRole('alert')).toHaveLength(1);
    expect(screen.getByText(/Sample urgent action: placeholder text/)).toBeInTheDocument();
    // The guidance is checked again by itself: nothing tells the person it no longer applies.
    expect(screen.queryByText(/earlier result no longer applies/)).not.toBeInTheDocument();
  });

  it('shows no explanation cards on the urgent result', async () => {
    const { services, sessionId } = await seedScenario('urgent');
    renderApp(`/results/${sessionId}`, services);

    await screen.findByRole('heading', { level: 2, name: 'What to do next' });
    expect(sectionHeadings()).toEqual(['What to do next', 'What we understood', 'Your consultation summary']);
    expect(screen.queryByRole('article')).not.toBeInTheDocument();
  });
});

describe('version conflict in the conversation', () => {
  it('refreshes, keeps the unsent answer and asks for it to be sent again', async () => {
    const { services, route, sessionId } = await seedScenario('conflict');
    const { user } = renderApp(route, services);

    await nothingElse(user); // E212: the invitation to add more comes first
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });
    await user.click(screen.getByRole('radio', { name: 'Yes' }));
    await user.click(screen.getByRole('button', { name: 'Send answer' }));

    expect((await screen.findAllByText('Your details changed. Refreshing this assessment…')).length).toBeGreaterThan(0);
    expect(
      await screen.findByText('Your answer wasn’t sent. Check it still applies, then send it again.'),
    ).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Yes' })).toBeChecked();
    const controller = services.registry.get(sessionId)!.controller;
    // Nothing was attached to the session by the rejected answer.
    expect(
      currentObservations(controller.getSnapshot().session).some((item) => item.feature_id === 'fx.signal_gamma'),
    ).toBe(false);

    await user.click(screen.getByRole('button', { name: 'Send answer' }));
    expect(await screen.findByRole('heading', { name: /how long have you had sample symptom A/ })).toBeInTheDocument();
    expect(
      currentObservations(controller.getSnapshot().session).some((item) => item.feature_id === 'fx.signal_gamma'),
    ).toBe(true);
  });
});

describe('start screen', () => {
  it('requires an explicit acknowledgement and never preselects context answers', async () => {
    const { user, services } = renderApp('/start');

    // The terms are read from the service; until they are on screen there is nothing to agree to.
    const acknowledgement = await screen.findByRole('checkbox', { name: /I understand that this is a demo/ });
    expect(acknowledgement).not.toBeChecked();
    expect(screen.getByRole('heading', { level: 2, name: 'Before you start' })).toBeInTheDocument();
    // The choice about improving the product is a separate box, and it is not ticked for the person.
    expect(screen.getByRole('checkbox', { name: /You may also use my conversation/ })).not.toBeChecked();
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Tick the box to confirm');
    expect(screen.getByRole('heading', { level: 1, name: 'About this check' })).toBeInTheDocument();

    await user.click(acknowledgement);
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByRole('heading', { level: 1, name: 'A little context' })).toBeInTheDocument();
    for (const radio of screen.getAllByRole('radio')) {
      expect(radio).not.toBeChecked();
    }
    expect(screen.getByLabelText('Age in years')).toHaveValue('');
    expect(screen.getByRole('checkbox', { name: 'Prefer not to answer' })).not.toBeChecked();

    // Caregiver / minor flows get an explicit unsupported state, not silent adult treatment.
    await user.click(screen.getByRole('radio', { name: /Someone else/ }));
    expect(
      screen.getByRole('heading', { name: 'This check isn’t available for this situation yet' }),
    ).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Continue' })).not.toBeInTheDocument();
    // Reading the terms is the only request: no session was created and nothing the person entered was sent.
    expect(services.mock.requestLog.map((entry) => `${entry.method} ${entry.path}`)).toEqual(['GET /v1/consent']);
    // Milestone 2 (E196): the emergency guidance stays, and a warning sign can still be described.
    expect(screen.getByText(/call 112 now/)).toBeInTheDocument();
    expect(screen.getByText(/14416/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Describe a warning sign' }));
    expect(screen.getByRole('heading', { level: 1, name: 'Your symptoms' })).toBeInTheDocument();
  });

  it('asks about pregnancy as an optional question and never infers it (E196)', async () => {
    const { user } = renderApp('/start');
    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    const question = screen.getByLabelText(/Are you pregnant, or could you be/);
    expect(question).toHaveValue('');
    expect(screen.getByText(/Nothing about this is assumed from your gender/)).toBeInTheDocument();
  });

  it('uses the latest context after a failed submission, not the session made before it (E197)', async () => {
    const { user, services } = renderApp('/start');
    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await user.type(screen.getByLabelText('Age in years'), '40');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    const started = vi.spyOn(services.mock, 'startSession');
    vi.spyOn(services.mock, 'submitObservations').mockRejectedValueOnce(
      new ApiError({
        kind: 'unavailable',
        status: 503,
        code: 'extraction_unavailable',
        message: 'down',
        retryable: true,
      }),
    );
    await user.type(screen.getByLabelText('What have you been feeling?'), 'I have a cough.');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    expect(await screen.findByText(/Nothing from it was saved/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Back' }));
    await user.click(screen.getByRole('radio', { name: /Someone else/ }));
    await user.click(screen.getByRole('button', { name: 'Describe a warning sign' }));
    await user.click(screen.getByRole('button', { name: /^(Continue|Try again)$/ }));
    await waitFor(() => expect(started).toHaveBeenCalledTimes(2));
    expect(started.mock.calls[0]?.[0].demographics?.for_someone_else).toBeUndefined();
    expect(started.mock.calls[1]?.[0].demographics?.for_someone_else).toBe(true);
  });

  it('loads the example without submitting it, and keeps the text when the request fails', async () => {
    const { user, services } = renderApp('/start');
    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await user.click(screen.getByRole('checkbox', { name: 'Prefer not to answer' }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));

    await user.click(screen.getByRole('button', { name: 'Try an example conversation' }));
    const textarea = screen.getByLabelText('What have you been feeling?');
    expect(textarea).toHaveValue(SAMPLE_INTAKE_TEXT);
    expect(screen.getByText(/Sample text loaded/)).toBeInTheDocument();
    // Loading the chip created no session and sent nothing: the only request so far read the terms.
    expect(services.mock.requestLog.map((entry) => `${entry.method} ${entry.path}`)).toEqual(['GET /v1/consent']);
    expect(screen.getByRole('heading', { level: 1, name: 'Your symptoms' })).toBeInTheDocument();

    services.mock.setOffline(true);
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    expect(await screen.findByRole('heading', { name: 'You appear to be offline' })).toBeInTheDocument();
    expect(textarea).toHaveValue(SAMPLE_INTAKE_TEXT);

    services.mock.setOffline(false);
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    await nothingElse(user); // E212: the invitation to add more comes first
    expect(await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ })).toBeInTheDocument();
    // "Prefer not to answer" means no age was sent or guessed.
    const [entry] = services.registry.getSnapshot();
    expect(entry?.controller.getSnapshot().session?.demographics).toBeUndefined();
  });
});

describe('browser storage', () => {
  it('writes no health data to storage across a full assessment', async () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem');
    const { user } = renderApp('/start');

    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await user.type(screen.getByLabelText('Age in years'), '41');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.type(screen.getByLabelText('What have you been feeling?'), 'private words that must never be stored');
    await user.click(screen.getByRole('button', { name: 'Continue' }));

    await nothingElse(user); // E212: the invitation to add more comes first
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });
    await user.click(screen.getByRole('button', { name: 'That’s right: Sample symptom A' }));
    await screen.findByText('You confirmed this');
    await user.click(screen.getByRole('radio', { name: 'No' }));
    await user.click(screen.getByRole('button', { name: 'Send answer' }));

    await screen.findByRole('heading', { name: /how long have you had sample symptom A/ });
    await user.type(screen.getByRole('textbox', { name: 'How long' }), '3');
    await user.selectOptions(screen.getByLabelText('Unit of time'), 'days');
    await user.click(screen.getByRole('button', { name: 'Send answer' }));

    await screen.findByRole('heading', { name: /how much does sample symptom B affect your day/ });
    await user.click(screen.getByRole('radio', { name: 'A moderate amount' }));
    await user.click(screen.getByRole('button', { name: 'Send answer' }));

    await screen.findByRole('heading', { name: /which of these sample situations apply/ });
    await user.click(screen.getByRole('checkbox', { name: 'Sample situation 1' }));
    await user.click(screen.getByRole('button', { name: 'Send answer' }));

    await user.type(await screen.findByLabelText('Add more details'), 'another private note');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    await screen.findByText('another private note');

    await user.click(await screen.findByRole('button', { name: 'See your next step' }));
    await screen.findByRole('heading', { level: 2, name: 'What to do next' });
    await user.click(screen.getByRole('link', { name: 'Prepare consultation summary' }));
    await screen.findByRole('heading', { name: 'Reported symptoms' });

    // Nothing at all has been stored so far.
    expect(setItem).not.toHaveBeenCalled();
    expect(window.localStorage).toHaveLength(0);
    expect(window.sessionStorage).toHaveLength(0);
    expect(document.cookie).toBe('');

    // The one permitted write: a non-sensitive interface preference.
    await user.click(screen.getByRole('button', { name: 'Collapse navigation' }));
    expect(Object.keys(window.localStorage)).toEqual([NAV_COLLAPSED_KEY]);
    expect(window.localStorage.getItem(NAV_COLLAPSED_KEY)).toBe('true');
    expect(window.sessionStorage).toHaveLength(0);
    for (const [key, value] of setItem.mock.calls) {
      expect(ALLOWED_STORAGE_KEYS).toContain(key);
      expect(value).toMatch(/^(true|false)$/);
    }

    // Private text never reaches the page title or the URL either.
    expect(document.title).toBe('Consultation summary · Feeltriva');
    expect(document.title).not.toMatch(/sample symptom|private/i);
  });

  it('holds session state in memory only: a fresh page load cannot see an earlier session', async () => {
    const { services, sessionId } = await seedScenario('correction');
    expect(services.registry.get(sessionId)).toBeDefined();

    // A reload builds new services. Nothing was persisted, so the session is simply gone.
    renderApp(`/assess/${sessionId}`, createTestServices());

    expect(await screen.findByRole('heading', { name: 'We couldn’t find this assessment' })).toBeInTheDocument();
    expect(screen.queryByText('Sample symptom A')).not.toBeInTheDocument();
  });
});

describe('consultation summary', () => {
  it('requires the review acknowledgement before any export and copies only on an explicit click', async () => {
    const print = vi.spyOn(window, 'print').mockImplementation(() => {});
    const { services, sessionId } = await seedScenario('correction');
    // user-event provides an in-memory clipboard, read back below.
    const { user } = renderApp(`/summary/${sessionId}`, services);

    await screen.findByRole('heading', { name: 'Reported symptoms' });
    expect(await navigator.clipboard.readText()).toBe('');
    expect(print).not.toHaveBeenCalled();

    await user.click(screen.getByRole('button', { name: 'Copy text' }));
    await user.click(screen.getByRole('button', { name: 'Print or save as PDF' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Tick the box to confirm you’ve reviewed the summary first.');
    expect(await navigator.clipboard.readText()).toBe('');
    expect(print).not.toHaveBeenCalled();

    await user.click(screen.getByRole('checkbox', { name: /I’ve reviewed this summary/ }));
    await user.click(screen.getByRole('button', { name: 'Copy text' }));
    expect(await screen.findByText('Summary text copied to your clipboard.')).toBeInTheDocument();
    const copied = await navigator.clipboard.readText();
    expect(copied.startsWith('Design demo · Sample information')).toBe(true);
    expect(copied.trimEnd().endsWith('Design demo · Sample information')).toBe(true);
    // What the person reported is kept apart from the provisional explanations.
    expect(copied.indexOf('== Reported by you ==')).toBeLessThan(
      copied.indexOf('== From the assessment (provisional) =='),
    );
    expect(copied.indexOf('Reported symptoms')).toBeLessThan(
      copied.indexOf('Provisional explanations (not a diagnosis)'),
    );
    expect(copied).toContain('Sample symptom C');

    await user.click(screen.getByRole('button', { name: 'Print or save as PDF' }));
    expect(print).toHaveBeenCalledTimes(1);

    // Unavailable integrations are labelled, not faked.
    await user.click(screen.getByRole('button', { name: 'Share…' }));
    const share = await screen.findByRole('dialog', { name: 'Share this summary' });
    expect(within(share).getAllByText('Unavailable')).toHaveLength(3);
  });
});

describe('history', () => {
  it('goes from empty history to a sample, then deletion with an accurate receipt', async () => {
    const { user, services } = renderApp('/history');

    // The list is the service's, so it is there once the service has answered.
    expect(await screen.findByRole('heading', { name: 'No saved assessments yet' })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Start a sample assessment' }));

    const title = await screen.findByRole('heading', { name: 'Sample assessment 1' });
    const card = title.closest('li')!;
    expect(within(card).getByText('Completed')).toBeInTheDocument();
    expect(within(card).getByText('A consultation summary is available.')).toBeInTheDocument();
    // A past provisional explanation is not presented as medical history.
    expect(card.textContent).not.toMatch(/Illustrative possibility/);

    await user.click(within(card).getByRole('button', { name: 'Delete: Sample assessment 1' }));
    const confirm = await screen.findByRole('alertdialog', { name: 'Delete this assessment?' });
    await user.click(within(confirm).getByRole('button', { name: 'Delete assessment' }));

    expect(await screen.findByRole('heading', { name: 'Deletion scheduled' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Deletion completed' })).not.toBeInTheDocument();
    expect(screen.getByText(/has not confirmed that deletion is finished yet/)).toBeInTheDocument();
    expect(screen.getByText(/^demo-receipt-/)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'No saved assessments yet' })).toBeInTheDocument();
    expect(services.mock.requestLog.filter((entry) => entry.method === 'DELETE')).toHaveLength(1);
  });
});

describe('internal review', () => {
  it('is gated behind the reviewer preview and says the switch is not a real permission', async () => {
    renderApp('/review/data');

    expect(await screen.findByRole('heading', { name: 'Reviewer access is required' })).toBeInTheDocument();
    expect(screen.getByText(/it is not a real permission/)).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('shows the imported dataset audit facts and saves a demo note on a repeated header', async () => {
    const { user } = renderApp('/');
    await user.click(screen.getByRole('button', { name: 'Demo tools' }));
    const tools = await screen.findByRole('dialog', { name: 'Demo tools' });
    await user.click(within(tools).getByRole('button', { name: /Internal reviewer/ }));

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Repeated columns in the data files' }),
    ).toBeInTheDocument();
    expect(screen.getByText('Internal review')).toBeInTheDocument();
    const table = await screen.findByRole('table');
    // All 37 repeated header names from the audit, plus the header row.
    expect(within(table).getAllByRole('row')).toHaveLength(38);

    await user.click(within(table).getByRole('button', { name: 'View details for vomiting' }));
    const drawer = await screen.findByRole('dialog', { name: 'vomiting' });
    expect(within(drawer).getByText(/Column 12:/)).toBeInTheDocument();
    expect(within(drawer).getByText(/Column 601:/)).toBeInTheDocument();
    expect(within(drawer).getByText(/values disagree in 22,272 rows/)).toBeInTheDocument();
    await user.type(within(drawer).getByLabelText('Add a note'), 'Columns disagree; needs reconciliation.');
    await user.click(within(drawer).getByRole('button', { name: 'Save demo note' }));
    expect(
      await within(drawer).findByText('Demo note saved. It is not stored and is gone when you close the page.'),
    ).toBeInTheDocument();
    expect(within(drawer).getByText('Columns disagree; needs reconciliation.')).toBeInTheDocument();
    expect(within(drawer).getByText('Demo change')).toBeInTheDocument();
  });

  it('labels the figures as counted from the data files and keeps the model test results research-only', async () => {
    const { user } = renderApp('/');
    await user.click(screen.getByRole('button', { name: 'Demo tools' }));
    const tools = await screen.findByRole('dialog', { name: 'Demo tools' });
    await user.click(within(tools).getByRole('switch', { name: 'Reviewer preview' }));
    await user.click(within(tools).getByRole('link', { name: /Open internal review/ }));

    expect(await screen.findByRole('heading', { level: 1, name: 'Overview' })).toBeInTheDocument();
    for (const figure of ['6', '960', '37', '27,622']) {
      expect(await screen.findByText(figure)).toBeInTheDocument();
    }
    expect(screen.getAllByText('Imported dataset audit · counted from the data files')).toHaveLength(4);
    expect(screen.getByText(/Not clinically approved conditions/)).toBeInTheDocument();
    expect(screen.getByText(/Not a count of unique patients/)).toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: 'Model test results' }));
    expect(
      await screen.findByText(
        'Baseline rejected for clinical serving. In plain words: the trial model must not be used for patients.',
      ),
    ).toBeInTheDocument();
    expect(screen.getByText('Research only')).toBeInTheDocument();
    for (const value of ['15.71%', '20.56%', '39.67%', '39 / 46']) {
      expect(screen.getByText(value)).toBeInTheDocument();
    }
    expect(screen.getAllByText('Not evaluated')).toHaveLength(3);
    expect(screen.queryByText('0%')).not.toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: 'Published versions' }));
    expect(await screen.findByRole('button', { name: 'Publish this version' })).toBeDisabled();
    expect(screen.getByText(/Publishing is disabled\./)).toBeInTheDocument();
  });
});

describe('condition information', () => {
  it('hides sections that have no reviewed content', async () => {
    renderApp('/conditions/demo.possibility_b');

    expect(await screen.findByRole('heading', { level: 1, name: 'Illustrative possibility B' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Overview' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Sources' })).toBeInTheDocument();
    for (const hidden of [
      'Symptoms',
      'Causes and risk context',
      'Management information',
      'Questions to ask a clinician',
    ]) {
      expect(screen.queryByRole('heading', { name: hidden })).not.toBeInTheDocument();
    }
    expect(screen.getByText('Design demo · Placeholder content')).toBeInTheDocument();
  });

  it('shows nothing rather than a guess for an unknown condition', async () => {
    renderApp('/conditions/not-a-real-id');
    expect(await screen.findByRole('heading', { name: 'No reviewed information is available' })).toBeInTheDocument();
  });
});

describe('agreement to the terms', () => {
  async function agreeAndDescribe(user: ReturnType<typeof renderApp>['user'], { improve }: { improve: boolean }) {
    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    if (improve) {
      await user.click(screen.getByRole('checkbox', { name: /You may also use my conversation/ }));
    }
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await user.click(screen.getByRole('checkbox', { name: 'Prefer not to answer' }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.type(screen.getByLabelText('What have you been feeling?'), 'sample words');
  }

  it('shows the terms word for word and starts with the version that was on screen', async () => {
    const { user, services } = renderApp('/start');
    await screen.findByRole('checkbox', { name: /I understand that this is a demo/ });
    for (const section of DEMO_CONSENT.sections) {
      expect(screen.getByRole('heading', { level: 3, name: section.heading })).toBeInTheDocument();
      for (const paragraph of section.paragraphs) {
        expect(screen.getByText(paragraph)).toBeInTheDocument();
      }
    }
    expect(screen.getByText(DEMO_CONSENT.training.explanation)).toBeInTheDocument();
    expect(
      screen.getByText('These terms are a draft. The final wording has not been reviewed yet.'),
    ).toBeInTheDocument();

    const started = vi.spyOn(services.mock, 'startSession');
    await agreeAndDescribe(user, { improve: false });
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await nothingElse(user); // E212: the invitation to add more comes first
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });
    // Not ticking the second box is sent as "no", never left for the service to guess.
    expect(started).toHaveBeenCalledWith({
      consent_version: DEMO_CONSENT.version,
      training_consent: false,
      saved: true, // the design demo starts with saved history on
    });
    const session = services.registry.getSnapshot()[0]?.controller.getSnapshot().session;
    expect(session).toMatchObject({ consent_version: DEMO_CONSENT.version, training_consent: false });
    expect(session?.consent_accepted_at).toEqual(expect.any(String));
  });

  it('sends the separate choice only when the person ticked it', async () => {
    const { user, services } = renderApp('/start');
    const started = vi.spyOn(services.mock, 'startSession');
    await agreeAndDescribe(user, { improve: true });
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await nothingElse(user); // E212: the invitation to add more comes first
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });
    expect(started).toHaveBeenCalledWith({
      consent_version: DEMO_CONSENT.version,
      training_consent: true,
      saved: true,
    });
  });

  it('shows no separate choice when improving the product is part of the terms (version 2, E156)', async () => {
    const services = createTestServices();
    vi.spyOn(services.mock, 'getConsent').mockResolvedValue({ ...DEMO_CONSENT, training_included: true });
    renderApp('/start', services);
    await screen.findByRole('checkbox', { name: /I understand that this is a demo/ });
    expect(screen.getByText(DEMO_CONSENT.training.label)).toBeInTheDocument();
    expect(screen.getByText(DEMO_CONSENT.training.explanation)).toBeInTheDocument();
    expect(screen.getAllByRole('checkbox')).toHaveLength(1); // only the agreement to the terms
    expect(screen.queryByText('(optional)')).not.toBeInTheDocument();
  });

  it('starts nothing when the terms cannot be read', async () => {
    const services = createTestServices();
    services.mock.setOffline(true);
    const { user } = renderApp('/start', services);

    expect(await screen.findByRole('heading', { name: 'We couldn’t load the terms' })).toBeInTheDocument();
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Continue' })).not.toBeInTheDocument();

    services.mock.setOffline(false);
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ })).not.toBeChecked();
  });

  it('asks again when the terms changed while the form was being filled in, and keeps what was typed', async () => {
    const { user, services } = renderApp('/start');
    const started = vi.spyOn(services.mock, 'startSession').mockRejectedValueOnce(
      new ApiError({
        kind: 'conflict',
        status: 409,
        code: 'consent_version_not_current',
        message: 'The terms shown were not the current ones.',
        retryable: false,
      }),
    );
    await agreeAndDescribe(user, { improve: false });
    await user.click(screen.getByRole('button', { name: 'Continue' }));

    expect(await screen.findByRole('heading', { name: 'The terms have changed' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 1, name: 'About this check' })).toBeInTheDocument();
    // The earlier tick does not carry over to terms the person has not read.
    const acknowledgement = await screen.findByRole('checkbox', { name: /I understand that this is a demo/ });
    expect(acknowledgement).not.toBeChecked();
    expect(services.registry.getSnapshot()).toHaveLength(0);

    await user.click(acknowledgement);
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    expect(screen.getByLabelText('What have you been feeling?')).toHaveValue('sample words');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await nothingElse(user); // E212: the invitation to add more comes first
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });
    expect(started).toHaveBeenCalledTimes(2);
  });
});

describe('saved history from the service', () => {
  /** The app as in live mode (no demo controls), with the in-memory service standing in for the API. */
  function liveServices() {
    const service = new MockAssessmentService({ latencyMs: 0 });
    const services = createAppServices({ ...TEST_CONFIG, serviceMode: 'http' }, { assessment: service, mock: null });
    return { service, services: services as ReturnType<typeof createTestServices> };
  }

  it('gives a check the title the person chose, through the service', async () => {
    const { user, services } = renderApp('/history');
    await user.click(await screen.findByRole('button', { name: 'Start a sample assessment' }));
    await user.click(await screen.findByRole('button', { name: 'Rename: Sample assessment 1' }));
    const dialog = await screen.findByRole('dialog', { name: 'Rename this assessment' });
    const field = within(dialog).getByLabelText('Title');
    await user.clear(field);
    await user.type(field, 'After the weekend');
    await user.click(within(dialog).getByRole('button', { name: 'Save title' }));

    expect(await screen.findByRole('heading', { name: 'After the weekend' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Sample assessment 1' })).not.toBeInTheDocument();
    // The title is the service's: it is what the list returns, not something this page remembers.
    expect((await services.mock.listSessions()).map((item) => item.title)).toEqual(['After the weekend']);
    expect(services.mock.requestLog.filter((entry) => entry.method === 'PATCH')).toHaveLength(1);
  });

  it('shows a check that has ended as one to read or delete, not to continue', async () => {
    const services = createTestServices();
    vi.spyOn(services.mock, 'listSessions').mockResolvedValue([
      {
        session_id: '22222222-2222-4222-8222-222222222222',
        started_at: '2026-01-05T09:30:00Z',
        state: 'result_ready',
        ended: true,
        summary_available: true,
      },
    ]);
    renderApp('/history', services);

    // No title was given: the card is named in general words, never from what was reported.
    const card = (await screen.findByRole('heading', { name: 'Symptom check' })).closest('li')!;
    expect(within(card).getByText('Ended')).toBeInTheDocument();
    expect(within(card).getByText(/This check has ended: you can still read it or delete it/)).toBeInTheDocument();
    expect(within(card).getByRole('link', { name: 'View summary: Symptom check' })).toBeInTheDocument();
    expect(within(card).queryByRole('link', { name: /Open conversation/ })).not.toBeInTheDocument();
    expect(within(card).getByRole('button', { name: 'Delete: Symptom check' })).toBeInTheDocument();
  });

  it('says so when the list cannot be read, and reads it again on request', async () => {
    const services = createTestServices();
    services.mock.setOffline(true);
    const { user } = renderApp('/history', services);

    expect(await screen.findByRole('heading', { name: 'We couldn’t load your saved checks' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'No saved assessments yet' })).not.toBeInTheDocument();
    services.mock.setOffline(false);
    await user.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('heading', { name: 'No saved assessments yet' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'We couldn’t load your saved checks' })).not.toBeInTheDocument();
  });

  it('keeps nothing in live mode unless the person turned saved history on', async () => {
    const { service, services } = liveServices();
    const started = vi.spyOn(service, 'startSession');
    const { user } = renderApp('/start', services);

    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await user.click(screen.getByRole('checkbox', { name: 'Prefer not to answer' }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.type(screen.getByLabelText('What have you been feeling?'), 'sample words');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await nothingElse(user); // E212: the invitation to add more comes first
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });

    expect(started).toHaveBeenCalledWith(expect.objectContaining({ saved: false }));
    expect(await service.listSessions()).toEqual([]);
  });

  it('lists in live mode what the service kept, without the demo’s marks and controls', async () => {
    const { service, services } = liveServices();
    const kept = await service.startSession({ consent_version: DEMO_CONSENT.version, saved: true });
    await service.updateSession(kept.session_id, { title: 'A kept check' });
    await service.startSession({ consent_version: DEMO_CONSENT.version }); // not kept, so not listed
    renderApp('/history', services);

    expect(await screen.findByRole('heading', { name: 'A kept check' })).toBeInTheDocument();
    expect(screen.getAllByRole('listitem').filter((item) => item.querySelector('h2'))).toHaveLength(1);
    expect(screen.getByRole('heading', { name: 'Saved history is off' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Start a symptom check' })).toBeInTheDocument();
    expect(screen.queryByText('Sample sessions')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Reset demo history' })).not.toBeInTheDocument();
  });
});

describe('accessibility findings of the audit, held by tests', () => {
  it('names a button with the words that are shown on it', async () => {
    const { services, route } = await seedScenario('conflict');
    renderApp(route, services);
    const buttons = await screen.findAllByRole('button', { name: /^Remove or correct: / });
    expect(buttons.length).toBeGreaterThan(0);
    for (const button of buttons) {
      // What a person sees on the button is what they say to a voice control, so it has to be in the name.
      expect(button.getAttribute('aria-label')).toContain(button.textContent.trim());
    }
  });

  it('keeps the entries of the conversation as entries of a list inside the live region', async () => {
    const { services, route } = await seedScenario('conflict');
    renderApp(route, services);
    const log = await screen.findByRole('log', { name: 'Conversation' });
    const list = within(log).getByRole('list');
    expect(within(list).getAllByRole('listitem').length).toBeGreaterThan(0);
    expect(log.tagName).not.toBe('OL'); // a list that is itself the log is no longer a list
  });

  it('does not skip a heading level between a section of the result and its groups', async () => {
    const { services, route } = await seedScenario('correction');
    renderApp(route, services);
    expect(await screen.findByRole('heading', { level: 2, name: 'What we understood' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { level: 3, name: 'Reported' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { level: 4, name: 'Reported' })).not.toBeInTheDocument();
  });

  it('keeps room above the composer bar while a conversation is open, and gives it back afterwards', async () => {
    const { services, route } = await seedScenario('conflict');
    const view = renderApp(route, services);
    await screen.findByRole('log', { name: 'Conversation' });
    // The page is told how much of its lower edge the bar takes, so that a focused control is not left under it.
    expect(document.documentElement.style.scrollPaddingBottom).toMatch(/^\d+px$/);
    view.unmount();
    expect(document.documentElement.style.scrollPaddingBottom).toBe('');
  });
});

describe('what the browser is told about a field', () => {
  it('says what the gender fields are for, so that the browser may remember the answer', async () => {
    const { user } = renderApp('/start');
    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    const gender = screen.getByLabelText(/Gender identity/);
    expect(gender).toHaveAttribute('autocomplete', 'sex');
    await user.selectOptions(gender, 'self_describe');
    expect(screen.getByLabelText('How do you describe your gender?')).toHaveAttribute('autocomplete', 'sex');
    // The age is not something the standard lists, and it is not remembered.
    expect(screen.getByLabelText('Age in years')).toHaveAttribute('autocomplete', 'off');
  });
});

describe('what lasts between visits', () => {
  function liveServices(devAuth: boolean) {
    const service = new MockAssessmentService({ latencyMs: 0 });
    const services = createAppServices(
      { ...TEST_CONFIG, serviceMode: 'http', devAuth },
      { assessment: service, mock: null },
    );
    return services as ReturnType<typeof createTestServices>;
  }

  it('remembers whether new checks are to be kept, and nothing about a person', async () => {
    const first = renderApp('/settings/privacy', liveServices(false));
    const keep = await screen.findByRole('switch', { name: /Keep new assessments/ });
    expect(keep).toHaveAttribute('aria-checked', 'false'); // off until the person turns it on
    await first.user.click(keep);
    expect(window.localStorage.getItem(SAVED_HISTORY_KEY)).toBe('true');
    first.unmount();

    // A later visit: the choice is still made.
    renderApp('/settings/privacy', liveServices(false));
    expect(await screen.findByRole('switch', { name: /Keep new assessments/ })).toHaveAttribute('aria-checked', 'true');
    for (const key of Object.keys(window.localStorage)) {
      expect(ALLOWED_STORAGE_KEYS).toContain(key);
    }
  });

  function privacyLive() {
    const service = new MockAssessmentService({ latencyMs: 0 });
    const services = createAppServices(
      { ...TEST_CONFIG, serviceMode: 'http', devAuth: false },
      { assessment: service, mock: null },
    ) as ReturnType<typeof createTestServices>;
    return { service, services };
  }

  it('deletes every conversation of the person, however many, kept or not, from any visit (BUG-080)', async () => {
    const { service, services } = privacyLive();
    for (let index = 0; index < 101; index += 1) {
      await service.startSession({ consent_version: DEMO_CONSENT.version, saved: index === 0 });
    }
    const all = vi.spyOn(service, 'deleteAllSessions');
    const { user } = renderApp('/settings/privacy', services);

    await user.click(await screen.findByRole('button', { name: 'Delete all my conversations' }));
    const confirm = await screen.findByRole('alertdialog', { name: 'Delete all your conversations?' });
    expect(within(confirm).getByText(/including any you didn’t keep in your list/)).toBeInTheDocument();
    await user.click(within(confirm).getByRole('button', { name: 'Delete all' }));

    expect(await screen.findByText('101 conversations were queued for deletion.')).toBeInTheDocument();
    expect(await screen.findByText('There are no conversations to delete.')).toBeInTheDocument();
    expect(all).toHaveBeenCalledTimes(1); // the service deletes them all; no list limits what is deleted
    expect(await service.listSessions({ includeUnsaved: true })).toEqual([]);
  });

  it('never says there is nothing to delete when the conversations could not be checked', async () => {
    const { service, services } = privacyLive();
    await service.startSession({ consent_version: DEMO_CONSENT.version });
    const list = vi.spyOn(service, 'listSessions').mockRejectedValueOnce(new Error('offline'));
    const { user } = renderApp('/settings/privacy', services);

    expect(await screen.findByText('We couldn’t check your conversations just now.')).toBeInTheDocument();
    expect(screen.queryByText('There are no conversations to delete.')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Delete all my conversations' })).toBeEnabled();
    await user.click(screen.getByRole('button', { name: 'Check again' }));
    expect(await screen.findByRole('button', { name: 'Delete all my conversations' })).toBeEnabled();
    expect(screen.queryByText('We couldn’t check your conversations just now.')).not.toBeInTheDocument();
    expect(list).toHaveBeenCalledTimes(2);
  });

  it('says plainly when not every conversation could be deleted, and claims nothing', async () => {
    const { service, services } = privacyLive();
    await service.startSession({ consent_version: DEMO_CONSENT.version });
    vi.spyOn(service, 'deleteAllSessions').mockRejectedValueOnce(
      new ApiError({
        kind: 'unavailable',
        status: 503,
        code: 'deletion_incomplete',
        message: 'Not every conversation could be deleted. Please try again.',
        retryable: true,
      }),
    );
    const { user } = renderApp('/settings/privacy', services);
    await user.click(await screen.findByRole('button', { name: 'Delete all my conversations' }));
    await user.click(within(await screen.findByRole('alertdialog')).getByRole('button', { name: 'Delete all' }));

    expect(await screen.findByText(/Not every conversation could be deleted/)).toBeInTheDocument();
    expect(screen.queryByText(/queued for deletion\./)).not.toBeInTheDocument();
    expect(screen.queryByText('There are no conversations to delete.')).not.toBeInTheDocument();
  });

  it('keeps a warning on the page while the service says a reassessment may be missing details (E199)', async () => {
    const { services, sessionId } = await seedScenario('correction');
    const real = services.mock.getSession.bind(services.mock);
    vi.spyOn(services.mock, 'getSession').mockImplementation(async (id) => ({
      ...(await real(id)),
      reading: 'incomplete',
    }));
    await services.registry.get(sessionId)!.controller.refresh();
    renderApp(`/assess/${sessionId}`, services);
    expect(await screen.findByRole('heading', { name: 'This check may be missing details' })).toBeInTheDocument();
  });

  it('offers to forget the browser only where the browser is what is remembered', async () => {
    renderApp('/settings/privacy', liveServices(false));
    await screen.findByRole('switch', { name: /Keep new assessments/ });
    expect(screen.queryByRole('button', { name: 'Forget this browser' })).not.toBeInTheDocument();
  });

  it('forgets the browser on request and starts over as a new visitor', async () => {
    const { user } = renderApp('/settings/privacy', liveServices(true));
    expect(window.localStorage.getItem(DEV_CALLER_KEY)).not.toBeNull();
    await user.click(await screen.findByRole('button', { name: 'Forget this browser' }));
    const confirm = await screen.findByRole('alertdialog', { name: 'Forget this browser?' });
    expect(within(confirm).getByText(/To remove them now, delete them first/)).toBeInTheDocument();
    await user.click(within(confirm).getByRole('button', { name: 'Forget this browser' }));
    expect(window.localStorage.getItem(DEV_CALLER_KEY)).toBeNull();
    expect(loadPage).toHaveBeenCalledWith('/');
  });
});

describe('the privacy details the owner approved (E2E1d)', () => {
  const DETAILS = {
    version: 'privacy-in-en-1',
    title: 'Privacy details',
    sections: [
      {
        heading: 'Who is responsible',
        blocks: [{ kind: 'paragraph', text: 'An Invented Person is responsible. Write to privacy@example.invalid.' }],
      },
      { heading: 'How long we keep it', blocks: [{ kind: 'list', items: ['A conversation is kept for 30 days.'] }] },
    ],
  };

  function live() {
    const service = new MockAssessmentService({ latencyMs: 0 });
    return createAppServices(
      { ...TEST_CONFIG, serviceMode: 'http' },
      { assessment: service, mock: null },
    ) as ReturnType<typeof createTestServices>;
  }

  it('shows the approved text from the service, not marked as a draft', async () => {
    const fetcher = vi.fn((url: string) =>
      Promise.resolve(
        new Response(JSON.stringify(url.endsWith('/v1/privacy') ? DETAILS : {}), {
          status: url.endsWith('/v1/privacy') ? 200 : 404,
        }),
      ),
    );
    vi.stubGlobal('fetch', fetcher);
    try {
      const { user } = renderApp('/settings/privacy', live());
      expect(await screen.findByRole('heading', { name: 'Privacy' })).toBeInTheDocument();
      expect(screen.queryByText('Draft policy')).not.toBeInTheDocument();
      expect(screen.queryByText(/Final privacy and retention policies have not been supplied/)).not.toBeInTheDocument();
      await user.click(screen.getByRole('button', { name: 'Read the privacy details' }));
      const dialog = await screen.findByRole('dialog', { name: 'Privacy details' });
      expect(await within(dialog).findByRole('heading', { name: 'Who is responsible' })).toBeInTheDocument();
      expect(within(dialog).getByText(/privacy@example\.invalid/)).toBeInTheDocument();
      expect(within(dialog).getByText('A conversation is kept for 30 days.')).toBeInTheDocument();
      expect(within(dialog).queryByText('Draft')).not.toBeInTheDocument();
      expect(fetcher).toHaveBeenCalledWith('http://localhost:8000/v1/privacy');
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it('says that improving Feeltriva is part of the terms instead of offering a switch that does nothing', async () => {
    renderApp('/settings/privacy', live());
    expect(await screen.findByRole('heading', { name: 'Helping improve Feeltriva' })).toBeInTheDocument();
    expect(screen.queryByRole('switch', { name: /Allow my information to be used/ })).not.toBeInTheDocument();
    expect(screen.getByText(/There is nothing to turn on or off/)).toBeInTheDocument();
  });
});

describe('sample labels only on sample content (M5.8d)', () => {
  const SAMPLE_LABEL =
    /Design demo|Sample action text|Sample limitation|Sample · not a real condition|Sample information/;

  /** The demo's content served as if it were a published release: the service says it is not sample content. */
  async function served(sample: boolean) {
    const { services, route } = await seedScenario('correction');
    const backend = new Proxy(services.mock, {
      get(target, key) {
        if (key === 'getRelease') return () => Promise.resolve({ sample });
        const value = Reflect.get(target, key) as unknown;
        return typeof value === 'function' ? (value as (...args: unknown[]) => unknown).bind(target) : value;
      },
    });
    return { services: { ...services, mock: null, assessment: backend }, route };
  }

  it('labels the result as sample when the service serves sample content', async () => {
    const { services, route } = await served(true);
    renderApp(route, services as never);
    await screen.findByRole('heading', { level: 2, name: 'What to do next' });
    expect(screen.getByRole('main').textContent).toMatch(SAMPLE_LABEL);
  });

  it('labels nothing as sample when the service serves a published release', async () => {
    const { services, route } = await served(false);
    renderApp(route, services as never);
    await screen.findByRole('heading', { level: 2, name: 'What to do next' });
    await waitFor(() => expect(screen.getByRole('main').textContent).not.toMatch(SAMPLE_LABEL));
  });
});

describe('no demonstration wording in live mode (BUG-078, milestone 5)', () => {
  const DEMO_WORDING =
    /design demo|Urgent-state preview|still a draft|demo shows a preview|No account is created|This demo|sample scenarios/i;

  function live() {
    const service = new MockAssessmentService({ latencyMs: 0 });
    const services = createAppServices({ ...TEST_CONFIG, serviceMode: 'http' }, { assessment: service, mock: null });
    return { service, services: services as ReturnType<typeof createTestServices> };
  }

  it('says nothing of a demo on the landing page, its footer and its information pages', async () => {
    const { services } = live();
    const { user } = renderApp('/', services);
    await screen.findByRole('heading', { name: 'About your data' });
    expect(document.body.textContent).not.toMatch(DEMO_WORDING);
    await user.click(within(screen.getByRole('navigation', { name: 'Footer' })).getByRole('button', { name: 'About' }));
    expect((await screen.findByRole('dialog')).textContent).not.toMatch(DEMO_WORDING);
  });

  it('says nothing of a demo on the privacy page', async () => {
    renderApp('/settings/privacy', live().services);
    await screen.findByRole('heading', { name: 'Privacy' });
    expect(document.body.textContent).not.toMatch(DEMO_WORDING);
  });

  it('shows an urgent conversation without calling it a preview', async () => {
    const { services, route } = await seedScenario('urgent');
    const backend = new Proxy(services.mock, {
      get(target, key) {
        if (key === 'getRelease') return () => Promise.resolve({ sample: false });
        const value = Reflect.get(target, key) as unknown;
        return typeof value === 'function' ? (value as (...args: unknown[]) => unknown).bind(target) : value;
      },
    });
    renderApp(route, { ...services, mock: null, assessment: backend } as never);
    await screen.findByText(/This needs urgent attention/);
    await waitFor(() => expect(screen.getByRole('main').textContent).not.toMatch(DEMO_WORDING));
  });

  it('gives a deletion receipt in the words of the approved privacy details', async () => {
    const { service, services } = live();
    const kept = await service.startSession({ consent_version: DEMO_CONSENT.version, saved: true });
    await service.updateSession(kept.session_id, { title: 'A kept check' });
    const { user } = renderApp('/history', services);
    await user.click(await screen.findByRole('button', { name: /Delete: A kept check/ }));
    await user.click(within(await screen.findByRole('alertdialog')).getByRole('button', { name: /Delete/ }));
    expect(
      await screen.findByText(/Copies of conversations in our backups are deleted when they are 30 days old/),
    ).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(DEMO_WORDING);
  });

  // The owner's audit of 2026-12-28: the shared dialog still said "Draft" in the live service.
  const DRAFT_WORDING = /\bDraft\b|Final wording has not been supplied/i;

  async function openFromFooter(name: string) {
    const { user } = renderApp('/', live().services);
    await screen.findByRole('heading', { name: 'About your data' });
    await user.click(within(screen.getByRole('navigation', { name: 'Footer' })).getByRole('button', { name }));
    return screen.findByRole('dialog');
  }

  it.each(['About', 'Contact'])('opens %s as a test version, never as a draft', async (name) => {
    const dialog = await openFromFooter(name);
    expect(dialog.textContent).not.toMatch(DRAFT_WORDING);
    expect(dialog.textContent).not.toMatch(DEMO_WORDING);
    expect(within(dialog).getByText('Test version')).toBeInTheDocument();
    expect(dialog.textContent).toMatch(/Clinical validation is pending/);
  });

  // Their words are the service's (its own tests check them); the demo's placeholder and the draft label never appear.
  it.each(['Terms', 'Privacy'])('opens %s from the service, never as a draft', async (name) => {
    const dialog = await openFromFooter(name);
    await waitFor(() => expect(within(dialog).queryByRole('status')).not.toBeInTheDocument());
    expect(dialog.textContent).not.toMatch(DRAFT_WORDING);
    expect(dialog.textContent).not.toMatch(/has not been written yet|is a placeholder/);
  });

  async function liveScenario() {
    const { services, sessionId } = await seedScenario('correction');
    const backend = new Proxy(services.mock, {
      get(target, key) {
        if (key === 'getRelease') return () => Promise.resolve({ sample: false });
        const value = Reflect.get(target, key) as unknown;
        return typeof value === 'function' ? (value as (...args: unknown[]) => unknown).bind(target) : value;
      },
    });
    const config = { ...services.config, serviceMode: 'http' as const };
    return { services: { ...services, config, mock: null, assessment: backend } as never, sessionId };
  }

  it('shows a result and its consultation summary without demo or draft wording', async () => {
    const { services, sessionId } = await liveScenario();
    const view = renderApp(`/results/${sessionId}`, services);
    await screen.findByRole('heading', { level: 1 });
    await waitFor(() => expect(screen.getByRole('main').textContent).not.toMatch(DEMO_WORDING));
    expect(document.body.textContent).not.toMatch(DRAFT_WORDING);
    view.unmount();

    renderApp(`/summary/${sessionId}`, services);
    // The service's own summary text is the test service's sample here; the page's words are checked.
    const summary = await screen.findByRole('article', { name: 'Consultation summary document' });
    await waitFor(() =>
      expect(within(summary).getAllByText('Test version · Clinical validation is pending')).toHaveLength(2),
    );
    expect(document.body.textContent).not.toMatch(/Design demo · Sample information/);
    expect(document.body.textContent).not.toMatch(DRAFT_WORDING);
  });
});

describe('more details before the questions (E212)', () => {
  async function firstMessage() {
    const { user } = renderApp('/start');
    await user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await user.type(screen.getByLabelText('Age in years'), '41');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await user.type(screen.getByLabelText('What have you been feeling?'), 'a sample complaint');
    await user.click(screen.getByRole('button', { name: 'Continue' }));
    await screen.findByRole('heading', { name: 'Is there anything else you’ve noticed?' });
    return user;
  }

  it('asks for anything else before the first follow-up question, and continues on “Nothing else”', async () => {
    const user = await firstMessage();
    expect(screen.queryByRole('button', { name: 'Send answer' })).not.toBeInTheDocument();
    expect(
      screen.getByText(/any other symptoms, when they started, or what makes them better or worse/),
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Nothing else' }));
    expect(await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Is there anything else you’ve noticed?' })).not.toBeInTheDocument();
  });

  it('continues on “I’m not sure” as well', async () => {
    const user = await firstMessage();
    await user.click(screen.getByRole('button', { name: 'I’m not sure' }));
    expect(await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ })).toBeInTheDocument();
  });

  it('puts the cursor in the message box on “Add more details”, and goes on to the questions once more is sent', async () => {
    const user = await firstMessage();
    await user.click(screen.getByRole('button', { name: 'Add more details' }));
    const box = screen.getByLabelText('Add more details');
    expect(box).toHaveFocus();
    await user.type(box, 'it started two days ago');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    await screen.findByText('it started two days ago');
    expect(await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Is there anything else you’ve noticed?' })).not.toBeInTheDocument();
  });

  it('offers starters for when it began, how bad it is, where, what makes it worse or better, and what came with it (E213)', async () => {
    const user = await firstMessage();
    const starters = [
      ['When it started', 'It started '],
      ['How bad it is', 'It feels '],
      ['Where it is', 'It is in my '],
      ['What makes it worse', 'It gets worse when '],
      ['What makes it better', 'It gets better when '],
      ['Anything that came with it', 'I have also noticed '],
    ];
    for (const [name] of starters) expect(screen.getByRole('button', { name })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'When it started' }));
    const box = screen.getByLabelText('Add more details');
    expect(box).toHaveValue('It started ');
    expect(box).toHaveFocus();
    await user.type(box, 'two days ago.');
    await user.click(screen.getByRole('button', { name: 'What makes it worse' }));
    expect(box).toHaveValue('It started two days ago. It gets worse when ');
    await user.type(box, 'I eat.');
    await user.click(screen.getByRole('button', { name: 'Send' }));
    await screen.findByText('It started two days ago. It gets worse when I eat.');
    expect(await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ })).toBeInTheDocument();
  });

  it('is not offered again after a reload, so “Nothing else” holds, and nothing is stored (E213)', async () => {
    const setItem = vi.spyOn(Storage.prototype, 'setItem');
    const services = createTestServices();
    const first = renderApp('/start', services);
    await first.user.click(await screen.findByRole('checkbox', { name: /I understand that this is a demo/ }));
    await first.user.click(screen.getByRole('button', { name: 'Continue' }));
    await first.user.click(screen.getByRole('radio', { name: /Me, and I’m an adult/ }));
    await first.user.type(screen.getByLabelText('Age in years'), '41');
    await first.user.click(screen.getByRole('button', { name: 'Continue' }));
    await first.user.type(screen.getByLabelText('What have you been feeling?'), 'a sample complaint');
    await first.user.click(screen.getByRole('button', { name: 'Continue' }));
    await first.user.click(await screen.findByRole('button', { name: 'Nothing else' }));
    await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ });
    const sessionId = services.registry.latestActiveSessionId()!;
    first.unmount();

    // A reload: a new page over the same service, which keeps the conversation and returns its words (the demo
    // mock keeps none; the service does).
    vi.spyOn(services.mock, 'getTranscript').mockResolvedValue({
      session_id: sessionId,
      entries: [{ kind: 'message', text: 'a sample complaint', created_at: new Date().toISOString() }],
    });
    renderApp(`/assess/${sessionId}`, {
      ...createAppServices(TEST_CONFIG, { mock: services.mock }),
      mock: services.mock,
    });
    expect(await screen.findByRole('heading', { name: /have you also noticed sample symptom C/ })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Is there anything else you’ve noticed?' })).not.toBeInTheDocument();
    expect(setItem.mock.calls.every(([key]) => ALLOWED_STORAGE_KEYS.includes(key))).toBe(true);
    setItem.mockRestore();
  });

  it('is not shown once there is a result: “Answer the next question” goes to the question', async () => {
    const { services, route } = await seedScenario('insufficient');
    const { user } = renderApp(route, services);
    await user.click(await screen.findByRole('link', { name: 'Answer the next question' }));
    expect(await screen.findByRole('heading', { name: /enter the sample measurement/ })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'Is there anything else you’ve noticed?' })).not.toBeInTheDocument();
  });

  it('is not shown in an urgent handoff', async () => {
    const { services, route } = await seedScenario('urgent');
    renderApp(route, services);
    await screen.findAllByText('This needs urgent attention');
    expect(screen.queryByRole('heading', { name: 'Is there anything else you’ve noticed?' })).not.toBeInTheDocument();
  });
});
