// Sign-in by email and password on the web app's own page, in a real browser (M6.4a3, M6.4a4, M6.4a5).
//
// What it proves: a person who opens a page of the app is taken to the app's sign-in page (never to a page of
// the identity provider), is refused in the same words for an unknown address and a wrong password, is signed
// in with the right one, lands on the page they asked for, stays signed in over a reload, can use the service
// with their token, and is signed out by "Sign out". The review workspace is closed to a user and open to a
// reviewer (M6.4a4). An MCP caller on this machine signs in through the same page and uses the MCP server over
// HTTP with its token, where the web app's token is refused (M6.4a5).
//
// It needs the stack as the owner runs it for this sub-step:
//
//   (repo root)   docker compose -f infra/docker-compose.yml up -d zitadel
//   (repo root)   uv run python -m feeltriva_api.identity_setup --wait 120
//   (repo root)   the service in token mode on port 8000, with the six AUTH_ settings that command prints
//   (repo root)   the MCP server over HTTP on port 8100 (python -m feeltriva_mcp.remote), with the AUTH_ and the
//                 three MCP_AUTH_ settings that command prints
//   (apps/web)    pnpm dev:signin          (port 5173)
//   (apps/web)    pnpm e2e:identity
//
// It makes two invented people in the provider (a user, and a reviewer for M6.4a4) and removes them again,
// with the symptom check it started. The review workspace is only read: this stack runs on the development
// database, and nothing is recorded there.
//
// Environment: IDENTITY_DIR (default ../../data/derived/identity: the set-up token and what the set-up found),
// E2E_WEB (default http://localhost:5173), E2E_API (default http://localhost:8000), E2E_MCP (default
// http://127.0.0.1:8100/mcp), E2E_CHANNEL (default "chrome"), E2E_OUT_DIR (screenshots).
import { createHash, randomBytes } from 'node:crypto';
import { mkdirSync, readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { chromium } from 'playwright-core';

const HERE = dirname(fileURLToPath(import.meta.url));
const DIR = process.env.IDENTITY_DIR ?? join(HERE, '..', '..', '..', 'data', 'derived', 'identity');
const OUT = process.env.E2E_OUT_DIR ?? null;
const CHANNEL = process.env.E2E_CHANNEL ?? 'chrome';
const WEB = (process.env.E2E_WEB ?? 'http://localhost:5173').replace(/\/+$/, '');
const API = (process.env.E2E_API ?? 'http://localhost:8000').replace(/\/+$/, '');
const MCP = process.env.E2E_MCP ?? 'http://127.0.0.1:8100/mcp';
if (OUT) mkdirSync(OUT, { recursive: true });

const known = JSON.parse(readFileSync(join(DIR, 'identity.json'), 'utf8'));
const setupToken = readFileSync(join(DIR, 'setup.pat'), 'utf8').trim();
const ISSUER = known.issuer;
const ROLES_CLAIM = `urn:zitadel:iam:org:project:${known.api_project_id}:roles`;
const REFUSAL = 'The email address or the password is not right.';
const SESSION_KEY = 'feeltriva.signin.session';

let passed = 0;
const failures = [];
function check(name, ok, detail = '') {
  if (ok) {
    passed += 1;
    console.log(`PASS  ${name}`);
  } else {
    failures.push(name);
    console.log(`FAIL  ${name}${detail ? `  — ${detail}` : ''}`);
  }
}

async function zitadel(method, path, body) {
  const answer = await fetch(`${ISSUER}${path}`, {
    method,
    headers: { Authorization: `Bearer ${setupToken}`, 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { status: answer.status, body: await answer.json().catch(() => ({})) };
}
const decoded = (part) => JSON.parse(Buffer.from(part, 'base64url').toString());

// ---- the stack this check needs
const ready = await fetch(`${API}/readyz`).catch(() => null);
const development = await fetch(`${API}/v1/sessions`, { headers: { Authorization: 'Bearer dev:local-user' } }).catch(
  () => null,
);
const served = await fetch(`${WEB}/`).catch(() => null);
const mcpServer = await fetch(MCP, { method: 'POST' }).catch(() => null);
if (ready?.status !== 200 || development?.status !== 401 || served?.status !== 200 || mcpServer?.status !== 401) {
  console.log(
    `not run: this check needs the service in token mode on ${API} (readyz ${ready?.status ?? 'no answer'}, a ` +
      `development name answered ${development?.status ?? 'no answer'}, expected 401), the web app from ` +
      `"pnpm dev:signin" on ${WEB} (${served?.status ?? 'no answer'}) and the MCP server over HTTP on ${MCP} ` +
      `(${mcpServer?.status ?? 'no answer'}, expected 401 without a token). See the top of this file.`,
  );
  process.exit(1);
}

const tag = randomBytes(5).toString('hex');
const person = { email: `e2e.person.${tag}@example.test`, password: `Invented-${tag}-Pw1!` };
let personId = null;
const reviewerPerson = { email: `e2e.reviewer.${tag}@example.test`, password: `Invented-${tag}-Rv1!` };
let reviewerId = null;
let startedSession = null;
let token = null;

const browser = await chromium.launch({ channel: CHANNEL, headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
const page = await context.newPage();
// Every page the browser is shown, and everything it sends to the service.
const shown = [];
const sentToService = [];
page.on('framenavigated', (frame) => {
  if (frame === page.mainFrame()) shown.push(frame.url());
});
page.on('request', (request) => {
  if (request.url().startsWith(API)) sentToService.push(request);
});

const session = () => page.evaluate((key) => JSON.parse(globalThis.sessionStorage.getItem(key) ?? 'null'), SESSION_KEY);
const kept = () =>
  page.evaluate(
    () => JSON.stringify({ ...globalThis.sessionStorage }) + JSON.stringify({ ...globalThis.localStorage }),
  );
async function enter(address, word) {
  await page.getByLabel('Email address').fill(address);
  await page.getByLabel('Password').fill(word);
  await page.getByRole('button', { name: 'Sign in' }).click();
}

try {
  const made = await zitadel('POST', '/v2/users/human', {
    username: person.email,
    profile: { givenName: 'Invented', familyName: 'Person' },
    email: { email: person.email, isVerified: true },
    password: { password: person.password, changeRequired: false },
  });
  personId = made.body.userId ?? null;
  check(
    'an invented person was made for this check',
    made.status < 300 && Boolean(personId),
    JSON.stringify(made.body),
  );
  const granted = await zitadel('POST', `/management/v1/users/${personId}/grants`, {
    projectId: known.api_project_id,
    roleKeys: ['user'],
  });
  check('they were given the role of a user of Feeltriva', granted.status === 200, JSON.stringify(granted.body));
  const grantedMcp = await zitadel('POST', `/management/v1/users/${personId}/grants`, {
    projectId: known.mcp_project_id,
    roleKeys: ['user'],
  });
  check('and the role of a user of the MCP server', grantedMcp.status === 200, JSON.stringify(grantedMcp.body));

  // ---- a page for a signed-in person takes somebody who is not signed in to the app's own sign-in page
  await page.goto(`${WEB}/history`);
  await page.getByLabel('Password').waitFor({ timeout: 30000 });
  const at = new URL(page.url());
  check(
    "the app's own sign-in page opens, with the number of the sign-in request",
    at.origin === WEB && at.pathname === '/sign-in/login' && /^V2_\d+$/.test(at.searchParams.get('authRequest') ?? ''),
    page.url(),
  );
  check(
    'no page of the identity provider was shown on the way',
    !shown.some((url) => url.startsWith(ISSUER)) || shown.every((url) => !url.includes('/ui/')),
    shown.join(' -> '),
  );
  const main = page.getByRole('main');
  const words = (await main.innerText()).toLowerCase();
  check(
    'it asks for an email address and a password and offers nothing else',
    (await main.locator('input').count()) === 2 &&
      !/register|sign up|create an account|reset|google|github|passkey|code from/.test(words),
    words.replace(/\s+/g, ' ').slice(0, 200),
  );

  // ---- an address nobody has, and a wrong password: the same words, and nobody is signed in
  await enter(`nobody.${tag}@example.test`, 'Whatever-Pw1!');
  await page.getByRole('alert').waitFor({ timeout: 30000 });
  const unknown = (await page.getByRole('alert').innerText()).trim();
  check('an address without an account is refused', unknown === REFUSAL, unknown);
  await enter(person.email, 'Not-The-Password-1!');
  await page.waitForResponse((response) => response.url().endsWith('/v1/auth/sign-in'), { timeout: 30000 });
  await page.getByRole('alert').waitFor({ timeout: 30000 });
  const wrong = (await page.getByRole('alert').innerText()).trim();
  check('a wrong password is refused in the same words', wrong === unknown, wrong);
  check(
    'nobody is signed in after the two refusals',
    (await session()) === null && new URL(page.url()).pathname === '/sign-in/login',
  );

  // ---- the right password signs the person in and takes them to the page they asked for
  await enter(person.email, person.password);
  await page.getByRole('heading', { level: 1, name: 'Saved summaries' }).waitFor({ timeout: 30000 });
  check(
    'email and password are enough, and the person lands on the page they asked for',
    new URL(page.url()).pathname === '/history',
    page.url(),
  );
  check(
    "the provider's own sign-in page was never shown",
    !shown.some((url) => url.includes('/ui/login')),
    shown.join(' -> '),
  );
  const held = await session();
  token = held?.accessToken ?? null;
  const parts = String(token ?? '').split('.');
  const head = parts.length === 3 ? decoded(parts[0]) : {};
  const claims = parts.length === 3 ? decoded(parts[1]) : {};
  check(
    'the tab holds a signed token (RS256) of this provider, for this person and for the API',
    head.alg === 'RS256' &&
      claims.iss === ISSUER &&
      claims.sub === personId &&
      [].concat(claims.aud ?? []).includes(known.api_project_id) &&
      ![].concat(claims.aud ?? []).includes(known.mcp_project_id),
    JSON.stringify({ alg: head.alg, iss: claims.iss, sub: claims.sub, aud: claims.aud }),
  );
  check(
    'it says the person is a user and not a reviewer, and carries no name and no address',
    JSON.stringify(Object.keys(claims[ROLES_CLAIM] ?? {})) === '["user"]' &&
      !JSON.stringify(claims).includes(person.email) &&
      !JSON.stringify(claims).includes('Invented'),
    JSON.stringify(claims[ROLES_CLAIM]),
  );
  const everything = await kept();
  check(
    'the password is nowhere the browser keeps things, and the address is not either',
    !everything.includes(person.password) && !everything.includes(person.email),
  );
  const signIns = sentToService.filter((request) => request.url().endsWith('/v1/auth/sign-in'));
  check(
    'the password went to the service only in the three sign-in requests, and in no address',
    signIns.length === 3 &&
      sentToService.every((request) => !request.url().includes(person.password)) &&
      shown.every((url) => !url.includes(person.password)),
    String(signIns.length),
  );

  // ---- the service takes the person's token
  const signedIn = { Authorization: `Bearer ${token}` };
  const asked = (path, init = {}) => fetch(`${API}${path}`, { ...init, headers: { ...signedIn, ...init.headers } });
  const consent = await (await asked('/v1/consent')).json();
  const started = await asked('/v1/sessions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': `e2e-${tag}` },
    body: JSON.stringify({ consent_version: consent.version, saved: true }),
  });
  startedSession = (await started.json()).session_id ?? null;
  check("the person's token opens the service for them: a symptom check is started", started.status === 201);
  const review = await asked('/internal/v1/review/overview');
  check(
    'a user is not a reviewer: the review routes stay closed to them',
    review.status === 403,
    String(review.status),
  );

  // ---- a reload keeps the person signed in, and their list is their account's
  const listRequest = page.waitForResponse(
    (response) => response.url() === `${API}/v1/sessions` && response.request().method() === 'GET',
    { timeout: 30000 },
  );
  await page.reload();
  const listed = await (await listRequest).json();
  await page.getByRole('heading', { level: 1, name: 'Saved summaries' }).waitFor({ timeout: 30000 });
  check(
    'after a reload the person is still signed in, without being asked again',
    new URL(page.url()).pathname === '/history' && (await session()) !== null,
    page.url(),
  );
  check(
    'the list the app shows is the list of their account: it holds the check that was just kept',
    JSON.stringify((listed.sessions ?? []).map((entry) => entry.session_id)) === JSON.stringify([startedSession]),
    JSON.stringify(listed).slice(0, 200),
  );

  // ---- a user who is not a reviewer opens the review workspace (M6.4a4)
  await page.goto(`${WEB}/review`);
  await page
    .getByRole('heading', { level: 1, name: 'This account cannot open the review workspace' })
    .waitFor({ timeout: 30000 });
  check(
    'a signed-in user without the reviewer’s role is told so in plain words, and sees nothing of the workspace',
    (await page.getByRole('navigation', { name: 'Internal review sections' }).count()) === 0,
  );
  await page.goto(`${WEB}/history`);
  await page.getByRole('heading', { level: 1, name: 'Saved summaries' }).waitFor({ timeout: 30000 });

  // ---- signing out
  await page.getByRole('button', { name: 'Sign out' }).first().click();
  await page.waitForURL(`${WEB}/`, { timeout: 30000 });
  check('"Sign out" forgets the token and shows the introduction', (await session()) === null, page.url());
  await page.goto(`${WEB}/history`);
  await page.getByLabel('Password').waitFor({ timeout: 30000 });
  check(
    'after signing out, a page for a signed-in person asks for the address and the password again',
    new URL(page.url()).pathname === '/sign-in/login' && (await session()) === null,
    page.url(),
  );

  // ---- a reviewer signs in at the review workspace and lands in it (M6.4a4)
  const madeReviewer = await zitadel('POST', '/v2/users/human', {
    username: reviewerPerson.email,
    profile: { givenName: 'Invented', familyName: 'Reviewer' },
    email: { email: reviewerPerson.email, isVerified: true },
    password: { password: reviewerPerson.password, changeRequired: false },
  });
  reviewerId = madeReviewer.body.userId ?? null;
  const reviewerRole = await zitadel('POST', `/management/v1/users/${reviewerId}/grants`, {
    projectId: known.api_project_id,
    roleKeys: ['user', 'reviewer'],
  });
  check('an invented reviewer was made, with the reviewer’s role', reviewerRole.status === 200);
  await page.goto(`${WEB}/review`);
  await page.getByLabel('Password').waitFor({ timeout: 30000 });
  check(
    'the review workspace takes somebody who is not signed in to the app’s own sign-in page',
    new URL(page.url()).pathname === '/sign-in/login',
    page.url(),
  );
  const reviewRequests = [];
  page.on('request', (request) => {
    if (request.url().startsWith(`${API}/internal/`)) reviewRequests.push(request);
  });
  await enter(reviewerPerson.email, reviewerPerson.password);
  await page.getByText('Your decisions are saved under your account').waitFor({ timeout: 30000 });
  check(
    'the reviewer lands in the workspace and is told decisions are saved under their account',
    new URL(page.url()).pathname === '/review',
    page.url(),
  );
  const reviewerToken = (await session())?.accessToken ?? '';
  check(
    'every request of the workspace carries the reviewer’s own token, none a development name',
    reviewRequests.length > 0 &&
      reviewRequests.every((request) => request.headers().authorization === `Bearer ${reviewerToken}`),
    String(reviewRequests.length),
  );
  check(
    'only requests that read were sent: nothing was recorded on the development database',
    reviewRequests.every((request) => request.method() === 'GET'),
  );
  await page.getByRole('banner').getByRole('button', { name: 'Sign out' }).click();
  await page.waitForURL(`${WEB}/`, { timeout: 30000 });
  check('"Sign out" in the workspace forgets the token', (await session()) === null);

  // ---- an MCP caller on this machine signs in through the app's page (M6.4a5)
  const metadataUrl = `${new URL(MCP).origin}/.well-known/oauth-protected-resource${new URL(MCP).pathname}`;
  const metadata = await (await fetch(metadataUrl)).json();
  check(
    "the MCP server's published metadata names the identity provider",
    JSON.stringify(metadata.authorization_servers) === JSON.stringify([ISSUER]) && metadata.resource === MCP,
    JSON.stringify(metadata).slice(0, 200),
  );
  let returned = null;
  const listener = createServer((request, response) => {
    returned = new URL(request.url ?? '/', 'http://127.0.0.1');
    response.end('Signed in. You can close this window.');
  });
  await new Promise((resolve) => listener.listen(0, '127.0.0.1', resolve));
  const back = `http://127.0.0.1:${listener.address().port}/callback`;
  const verifier = randomBytes(48).toString('base64url');
  const authorize =
    `${ISSUER}/oauth/v2/authorize?` +
    new URLSearchParams({
      client_id: known.mcp_client_id,
      redirect_uri: back,
      response_type: 'code',
      scope: `openid urn:zitadel:iam:org:project:id:${known.mcp_project_id}:aud urn:zitadel:iam:org:projects:roles`,
      code_challenge: createHash('sha256').update(verifier).digest('base64url'),
      code_challenge_method: 'S256',
      state: `mcp-${tag}`,
    });
  await page.goto(authorize);
  await page.getByLabel('Password').waitFor({ timeout: 30000 });
  check(
    "the MCP caller's sign-in opens the app's own sign-in page",
    new URL(page.url()).origin === WEB && new URL(page.url()).pathname === '/sign-in/login',
    page.url(),
  );
  await enter(person.email, person.password);
  for (let waited = 0; waited < 60 && returned === null; waited += 1) await page.waitForTimeout(500);
  listener.close();
  check(
    'after signing in, the browser returns to the MCP caller on this machine with a one-time code',
    returned?.pathname === '/callback' && returned?.searchParams.get('state') === `mcp-${tag}`,
    returned?.toString().slice(0, 80) ?? 'nothing returned',
  );
  const exchanged = await fetch(`${ISSUER}/oauth/v2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      code: returned?.searchParams.get('code') ?? '',
      redirect_uri: back,
      client_id: known.mcp_client_id,
      code_verifier: verifier,
    }),
  });
  const mcpToken = (await exchanged.json()).access_token ?? '';
  const mcpClaims = mcpToken.split('.').length === 3 ? decoded(mcpToken.split('.')[1]) : {};
  check(
    "the MCP caller's token is for the MCP server's project, not the API's",
    [].concat(mcpClaims.aud ?? []).includes(known.mcp_project_id) &&
      ![].concat(mcpClaims.aud ?? []).includes(known.api_project_id),
    JSON.stringify(mcpClaims.aud),
  );
  const askMcp = (bearer) =>
    fetch(MCP, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${bearer}`,
        'Content-Type': 'application/json',
        Accept: 'application/json, text/event-stream',
      },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/list' }),
    });
  const mcpListed = await askMcp(mcpToken);
  const tools = mcpListed.status === 200 ? ((await mcpListed.json()).result?.tools ?? []) : [];
  check(
    'with it, the MCP server lists its tools',
    mcpListed.status === 200 && tools.some((tool) => tool.name === 'start_assessment'),
    String(mcpListed.status),
  );
  check(
    'a token issued for the API is refused by the MCP server, and the MCP token by the API',
    (await askMcp(token ?? '')).status === 401 &&
      (await fetch(`${API}/v1/sessions`, { headers: { Authorization: `Bearer ${mcpToken}` } })).status === 401,
  );
} catch (error) {
  failures.push('the check ran to its end');
  console.log(`FAIL  the check ran to its end  — ${String(error).slice(0, 400)}`);
  if (OUT) await page.screenshot({ path: join(OUT, 'failure-identity.png') });
} finally {
  await browser.close();
  if (startedSession && token) {
    const removed = await fetch(`${API}/v1/sessions/${startedSession}`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}`, 'Idempotency-Key': `e2e-delete-${tag}` },
    });
    check('the symptom check of this run was deleted again', removed.status === 200, String(removed.status));
  }
  if (personId) {
    const removed = await zitadel('DELETE', `/v2/users/${personId}`);
    check('the invented person was removed again', removed.status === 200, JSON.stringify(removed.body));
  }
  if (reviewerId) {
    const removed = await zitadel('DELETE', `/v2/users/${reviewerId}`);
    check('the invented reviewer was removed again', removed.status === 200, JSON.stringify(removed.body));
  }
}

console.log(`\n${passed} passed, ${failures.length} failed`);
process.exit(failures.length === 0 ? 0 : 1);
