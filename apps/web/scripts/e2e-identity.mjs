// Sign-in by email and password through the identity provider's own page, in a real browser (M6.4a1).
//
// What it proves: the Zitadel of this stack, as `python -m feeltriva_api.identity_setup` set it up, takes a
// person from the web app's sign-in request to a signed token with nothing but an email address and a
// password, and offers nothing else on the way. The web app itself has no sign-in yet (M6.4a3): this check
// plays its part, makes the request the app will make and catches the return, so it needs no web server.
//
//   (repo root)   docker compose -f infra/docker-compose.yml up -d zitadel
//   (repo root)   uv run python -m feeltriva_api.identity_setup --wait 120
//   (apps/web)    pnpm e2e:identity
//
// It makes one invented person in Zitadel and removes them again. Nothing else is changed.
//
// With E2E_JWT_API set to the address of a service that runs in token mode with the settings the set-up
// command prints (M6.4a2), the person's token is also used there: it opens the API for them and the review
// routes stay closed. For example, from the repo root, with the values of data/derived/identity/identity.json:
//
//   AUTH_MODE=jwt AUTH_ISSUER=... AUTH_JWKS_URL=... AUTH_AUDIENCE=... AUTH_ROLES_CLAIM=... \
//     AUTH_SCOPE_ROLES=user,reviewer uv run uvicorn feeltriva_api.main:app_factory --factory --port 8001
//   E2E_JWT_API=http://localhost:8001 pnpm e2e:identity
//
// Environment: IDENTITY_DIR (default ../../data/derived/identity: the set-up token and what the set-up found),
// E2E_CHANNEL (default "chrome"), E2E_OUT_DIR (screenshots).
import { createHash, randomBytes } from 'node:crypto';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { chromium } from 'playwright-core';

const HERE = dirname(fileURLToPath(import.meta.url));
const DIR = process.env.IDENTITY_DIR ?? join(HERE, '..', '..', '..', 'data', 'derived', 'identity');
const OUT = process.env.E2E_OUT_DIR ?? null;
const CHANNEL = process.env.E2E_CHANNEL ?? 'chrome';
const API = process.env.E2E_JWT_API ? process.env.E2E_JWT_API.replace(/\/+$/, '') : null;
if (OUT) mkdirSync(OUT, { recursive: true });

const known = JSON.parse(readFileSync(join(DIR, 'identity.json'), 'utf8'));
const setupToken = readFileSync(join(DIR, 'setup.pat'), 'utf8').trim();
const ISSUER = known.issuer;
const REDIRECT = 'http://localhost:5173/auth/callback';
const ROLES_CLAIM = `urn:zitadel:iam:org:project:${known.api_project_id}:roles`;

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

const b64url = (bytes) => bytes.toString('base64url');
const decoded = (part) => JSON.parse(Buffer.from(part, 'base64url').toString());

// The request the web app will make: a one-time code, with a proof key and no client secret.
function signInRequest(state) {
  const verifier = b64url(randomBytes(48));
  const challenge = b64url(createHash('sha256').update(verifier).digest());
  const scope = `openid profile email offline_access urn:zitadel:iam:org:project:id:${known.api_project_id}:aud`;
  const url =
    `${ISSUER}/oauth/v2/authorize?` +
    new URLSearchParams({
      client_id: known.web_client_id,
      redirect_uri: REDIRECT,
      response_type: 'code',
      scope,
      code_challenge: challenge,
      code_challenge_method: 'S256',
      state,
    });
  return { url, verifier };
}

const tag = randomBytes(5).toString('hex');
const person = { email: `e2e.person.${tag}@example.test`, password: `Invented-${tag}-Pw1!` };
let personId = null;

const browser = await chromium.launch({ channel: CHANNEL, headless: true });
const context = await browser.newContext();
const page = await context.newPage();
// The return to the web app is caught here, as the request the browser makes for it: the app's own part is
// M6.4a3. Whether a web server answers that request does not matter to this check.
let returned = null;
page.on('request', (request) => {
  if (request.url().startsWith(REDIRECT)) returned = new URL(request.url());
});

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

  // ---- the page asks for an address and offers nothing else
  const request = signInRequest(`state-${tag}`);
  await page.goto(request.url);
  await page.locator('input[name=loginName]').waitFor({ timeout: 30000 });
  check("the provider's own sign-in page opens", new URL(page.url()).pathname.startsWith('/ui/login/'), page.url());
  const firstPage = (await page.locator('body').innerText()).toLowerCase();
  check(
    'it offers no registration, no other provider and no sign-in without a password',
    (await page.locator('button[name=register], a[href*="register"]').count()) === 0 &&
      !/register|sign up|google|github|passkey|passwordless/.test(firstPage),
    firstPage.replace(/\s+/g, ' ').slice(0, 200),
  );

  // ---- an address nobody has is asked for a password like any other: the page does not say who has an account
  await page.fill('input[name=loginName]', `nobody.${tag}@example.test`);
  await page.click('#submit-button');
  await page.locator('input[name=password]').waitFor({ timeout: 30000 });
  await page.fill('input[name=password]', 'Whatever-Pw1!');
  await page.click('#submit-button');
  await page.waitForLoadState('domcontentloaded');
  const SAID = 'Username or Password is invalid';
  const unknown = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  check(
    'an address without an account is refused, without a word about whether it has one',
    returned === null && unknown.includes(SAID) && !/not found|exist|unknown user|no account/i.test(unknown),
    unknown.slice(0, 200),
  );

  // ---- a wrong password is refused
  const second = signInRequest(`state-${tag}`);
  await page.goto(second.url);
  await page.locator('input[name=loginName]').waitFor({ timeout: 30000 });
  await page.fill('input[name=loginName]', person.email);
  await page.click('#submit-button');
  await page.locator('input[name=password]').waitFor({ timeout: 30000 });
  const passwordPage = (await page.locator('body').innerText()).toLowerCase();
  check(
    'the password page offers no reset by mail (no mail can be sent yet)',
    !/reset password|forgot/.test(passwordPage),
    passwordPage.replace(/\s+/g, ' ').slice(0, 200),
  );
  await page.fill('input[name=password]', 'Not-The-Password-1!');
  await page.click('#submit-button');
  await page.waitForLoadState('domcontentloaded');
  const refused = (await page.locator('body').innerText()).replace(/\s+/g, ' ');
  check(
    'a wrong password is refused in the same words, and signs nobody in',
    returned === null && refused.includes(SAID),
    `${page.url()} | ${refused.slice(0, 200)}`,
  );

  // ---- the right password signs the person in, with nothing asked in between
  await page.fill('input[name=loginName]', person.email);
  await page.click('#submit-button');
  await page.locator('input[name=password]').waitFor({ timeout: 30000 });
  await page.fill('input[name=password]', person.password);
  await page.click('#submit-button');
  for (let waited = 0; waited < 60 && returned === null; waited += 1) await page.waitForTimeout(500);
  const where = returned ? 'returned to the app' : new URL(page.url()).pathname;
  check('email and password are enough: no second factor is asked for or offered', returned !== null, where);
  check(
    'the app gets a one-time code and its own state back',
    returned?.searchParams.get('state') === `state-${tag}` && Boolean(returned?.searchParams.get('code')),
    returned?.search.slice(0, 80) ?? '',
  );

  // ---- the code is changed for tokens, with the proof key and no secret
  const exchanged = await fetch(`${ISSUER}/oauth/v2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      code: returned?.searchParams.get('code') ?? '',
      redirect_uri: REDIRECT,
      client_id: known.web_client_id,
      code_verifier: second.verifier,
    }),
  });
  const tokens = await exchanged.json();
  check(
    'the code gives an access token, an identity token and a token to stay signed in',
    exchanged.status === 200 && Boolean(tokens.access_token && tokens.id_token && tokens.refresh_token),
    JSON.stringify(Object.keys(tokens)),
  );
  const parts = String(tokens.access_token ?? '').split('.');
  check('the access token is a signed token (JWT)', parts.length === 3);
  const head = parts.length === 3 ? decoded(parts[0]) : {};
  const claims = parts.length === 3 ? decoded(parts[1]) : {};
  check(
    'it is signed with RS256, as the service checks',
    head.alg === 'RS256' && Boolean(head.kid),
    JSON.stringify(head),
  );
  check(
    'it names this provider, this person and the API as whom it is for',
    claims.iss === ISSUER &&
      claims.sub === personId &&
      [].concat(claims.aud ?? []).includes(known.api_project_id) &&
      ![].concat(claims.aud ?? []).includes(known.mcp_project_id),
    JSON.stringify({ iss: claims.iss, sub: claims.sub, aud: claims.aud }),
  );
  check(
    'it says the person is a user and not a reviewer',
    JSON.stringify(Object.keys(claims[ROLES_CLAIM] ?? {})) === '["user"]',
    JSON.stringify(claims[ROLES_CLAIM]),
  );
  check(
    'it carries nothing about the person but their number: no name and no address',
    !JSON.stringify(claims).includes(person.email) && !JSON.stringify(claims).includes('Invented'),
    Object.keys(claims).join(', '),
  );
  // The same code a second time, or the code without the proof key, gives nothing.
  const again = await fetch(`${ISSUER}/oauth/v2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      code: returned?.searchParams.get('code') ?? '',
      redirect_uri: REDIRECT,
      client_id: known.web_client_id,
      code_verifier: second.verifier,
    }),
  });
  check('the one-time code works once', again.status >= 400, String(again.status));

  // ---- the service takes the person's token (M6.4a2)
  if (API) {
    const signedIn = { Authorization: `Bearer ${tokens.access_token}` };
    const asked = async (path, init = {}) =>
      fetch(`${API}${path}`, { ...init, headers: { ...signedIn, ...init.headers } });
    const none = await fetch(`${API}/v1/sessions`);
    const development = await fetch(`${API}/v1/sessions`, { headers: { Authorization: 'Bearer dev:local-user' } });
    check(
      'the service in token mode refuses a request without a token, and a development name',
      none.status === 401 && development.status === 401,
      `${none.status} ${development.status}`,
    );
    const consent = await (await asked('/v1/consent')).json();
    const started = await asked('/v1/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Idempotency-Key': `e2e-${tag}` },
      body: JSON.stringify({ consent_version: consent.version, saved: true }),
    });
    const session = await started.json();
    check(
      "the person's token opens the API for them: a symptom check is started",
      started.status === 201,
      JSON.stringify(session).slice(0, 200),
    );
    const listed = await (await asked('/v1/sessions')).json();
    check(
      'it is kept under their account: their list holds it',
      JSON.stringify((listed.sessions ?? []).map((entry) => entry.session_id)) === JSON.stringify([session.session_id]),
      JSON.stringify(listed).slice(0, 200),
    );
    const review = await asked('/internal/v1/review/overview');
    check(
      'a user is not a reviewer: the review routes stay closed to them',
      review.status === 403,
      String(review.status),
    );
    const removed = await asked(`/v1/sessions/${session.session_id}`, {
      method: 'DELETE',
      headers: { 'Idempotency-Key': `e2e-delete-${tag}` },
    });
    check(
      'the symptom check of this run was deleted again',
      removed.status === 200,
      `${removed.status} ${(await removed.text()).slice(0, 200)}`,
    );
  }
} catch (error) {
  failures.push('the check ran to its end');
  console.log(`FAIL  the check ran to its end  — ${String(error).slice(0, 400)}`);
  if (OUT) await page.screenshot({ path: join(OUT, 'failure-identity.png') });
} finally {
  await browser.close();
  if (personId) {
    const removed = await zitadel('DELETE', `/v2/users/${personId}`);
    check('the invented person was removed again', removed.status === 200, JSON.stringify(removed.body));
  }
}

console.log(`\n${passed} passed, ${failures.length} failed`);
process.exit(failures.length === 0 ? 0 : 1);
