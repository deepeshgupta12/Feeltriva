// The web app in live mode with sign-in on its own page (M6.4a3), on port 5173.
//
// It reads where the identity provider is and the app's client number there from the file the set-up
// command writes (data/derived/identity/identity.json; neither value is a secret) and starts Vite with them.
// The service has to run in token mode with the settings the same command prints:
//
//   (repo root)   uv run python -m feeltriva_api.identity_setup
//   (apps/web)    pnpm dev:signin
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const FILE = process.env.IDENTITY_DIR
  ? join(process.env.IDENTITY_DIR, 'identity.json')
  : join(HERE, '..', '..', '..', 'data', 'derived', 'identity', 'identity.json');

let known;
try {
  known = JSON.parse(readFileSync(FILE, 'utf8'));
} catch {
  console.error(`Sign-in is not set up: ${FILE} is not there.`);
  console.error('From the repository root: docker compose -f infra/docker-compose.yml up -d zitadel');
  console.error('then: uv run python -m feeltriva_api.identity_setup --wait 120');
  process.exit(1);
}
if (!known.issuer || !known.web_client_id) {
  console.error(`${FILE} does not name the provider and the web app's client. Run the set-up command again.`);
  process.exit(1);
}

const vite = spawn('vite', ['--port', '5173', '--strictPort'], {
  stdio: 'inherit',
  env: {
    ...process.env,
    VITE_SERVICE_MODE: 'http',
    VITE_DEV_AUTH: 'false',
    VITE_DEMO_TOOLS: 'false',
    VITE_IDENTITY_URL: known.issuer,
    VITE_IDENTITY_CLIENT_ID: known.web_client_id,
  },
});
vite.on('exit', (code) => process.exit(code ?? 0));
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => vite.kill(signal));
}
