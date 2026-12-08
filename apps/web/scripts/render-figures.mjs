// Draws a PNG of every SVG and HTML figure in a folder, at twice the size, with the Chrome of the browser tests.
// For articles and READMEs that need PNG (Medium does not take SVG). Nothing is sent anywhere: the files are opened
// from the disk.
//
//   (apps/web)   pnpm figures:png ../../docs/images/m4
import { readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

import { chromium } from 'playwright-core';

const folder = resolve(process.argv[2] ?? '');
const files = readdirSync(folder).filter((name) => name.endsWith('.svg') || name.endsWith('.html'));
if (files.length === 0) {
  console.error(`no .svg or .html figure in ${folder}`);
  process.exit(1);
}
const browser = await chromium.launch({ channel: process.env.E2E_CHANNEL ?? 'chrome', headless: true });
const page = await (
  await browser.newContext({ deviceScaleFactor: 2, viewport: { width: 1000, height: 800 } })
).newPage();
for (const name of files) {
  await page.goto(pathToFileURL(join(folder, name)).href);
  const target = name.endsWith('.svg') ? page.locator('svg').first() : page.locator('body');
  const png = join(folder, name.replace(/\.(svg|html)$/, '.png'));
  await target.screenshot({ path: png });
  console.log(`written: ${png}`);
}
await browser.close();
