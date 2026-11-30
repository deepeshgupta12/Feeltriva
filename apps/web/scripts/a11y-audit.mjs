// Accessibility measurements of the web app (WCAG 2.2, levels A and AA), taken in a real browser.
//
// What a machine can measure is measured here, on every screen listed in `walk`: the automated rules of
// axe-core, the contrast of every piece of text and of every form field's edge, the keyboard path (every
// control reached, a visible focus mark, nothing covering the focused control), page structure, reflow at
// 320 px, text at 200 % and wider text spacing. What needs a person is not done here: listening with a
// screen reader, and typing on a real phone. docs/ACCESSIBILITY_AUDIT.md says so and lists the steps.
//
// Usage:
//   frontend:  pnpm dev        (apps/web, design demo on port 5173; no backend needed)
//   audit:     pnpm a11y
//
// The review workspace is measured the same way (M3.15a). It needs the service and the workspace:
//   backend:   uv run uvicorn feeltriva_api.main:app_factory --factory --port 8000   (repo root)
//   frontend:  pnpm dev:review
//   audit:     pnpm a11y:review
// It opens pages and one row and reads them. It records nothing, and it fails if the browser sends a request
// that changes data, so it may run against the real data.
//
// Environment:
//   E2E_BASE_URL  default http://localhost:5173
//   E2E_CHANNEL   Chrome channel for playwright-core, default "chrome"
//   A11Y_OUT      optional path of a JSON file with every measurement
//   A11Y_TARGET   "app" (default: the person's screens in the design demo) or "review"
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';

import { chromium } from 'playwright-core';

const BASE = (process.env.E2E_BASE_URL ?? 'http://localhost:5173').replace(/\/+$/, '');
const CHANNEL = process.env.E2E_CHANNEL ?? 'chrome';
const OUT = process.env.A11Y_OUT ?? null;
const TARGET = process.env.A11Y_TARGET ?? 'app';
const AXE = createRequire(import.meta.url).resolve('axe-core/axe.min.js');
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const VIEWPORTS = {
  desktop: { width: 1440, height: 900 },
  phone: { width: 390, height: 844 },
  narrow: { width: 320, height: 640 },
};

/** Everything measured, by kind. `failures` is what the audit document has to answer for. */
const report = {
  rules: 0,
  screens: [],
  axe: [],
  undecided: [],
  contrast: [],
  edges: [],
  keyboard: [],
  structure: [],
  reflow: [],
  failures: [],
  notes: [],
};

function fail(kind, screen, detail) {
  report.failures.push({ kind, screen, detail });
  console.log(`FAIL  ${kind}  [${screen}]  ${detail}`);
}

/** Something measured that the standard does not ask for at level AA. It is reported and does not fail the run. */
function note(kind, screen, detail) {
  report.notes.push({ kind, screen, detail });
  console.log(`NOTE  ${kind}  [${screen}]  ${detail}`);
}

// ---------------------------------------------------------------------------------------------------------
// Measurements that run inside the page
// ---------------------------------------------------------------------------------------------------------

/** Contrast of every visible piece of text against what is behind it, and of every form field's edge. */
function measureColours() {
  // A colour in any notation the browser gives back (rgb, oklab, color-mix): painted on a canvas and read.
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const pen = canvas.getContext('2d', { willReadFrequently: true });
  const known = new Map();
  const parse = (value) => {
    if (!value) return null;
    if (!known.has(value)) {
      pen.clearRect(0, 0, 1, 1);
      // A value the browser does not take as a colour leaves the marker in place: nothing is measured then.
      pen.fillStyle = '#010203';
      pen.fillStyle = value;
      if (pen.fillStyle === '#010203' && !/^(#010203|rgb\(1, 2, 3\))$/.test(value)) {
        known.set(value, null);
      } else {
        pen.fillRect(0, 0, 1, 1);
        const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data;
        known.set(value, { r, g, b, a: a / 255 });
      }
    }
    return known.get(value);
  };
  const over = (top, bottom) => ({
    r: top.r * top.a + bottom.r * (1 - top.a),
    g: top.g * top.a + bottom.g * (1 - top.a),
    b: top.b * top.a + bottom.b * (1 - top.a),
    a: 1,
  });
  const channel = (value) => {
    const s = value / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  const luminance = (c) => 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
  const ratio = (a, b) => {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
  };
  const hex = (c) => '#' + [c.r, c.g, c.b].map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
  /** The colour behind an element: its own and its ancestors' backgrounds laid over white. */
  const behind = (element) => {
    const layers = [];
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.backgroundImage !== 'none') return null; // a picture or gradient: not measured here
      const colour = parse(style.backgroundColor);
      if (colour && colour.a > 0) {
        layers.push(colour);
        if (colour.a === 1) break;
      }
    }
    return layers.reverse().reduce((under, layer) => over(layer, under), { r: 255, g: 255, b: 255, a: 1 });
  };
  const shown = (element) => {
    if (!element.getClientRects().length) return false;
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.visibility === 'hidden' || style.display === 'none' || Number(style.opacity) === 0) return false;
      if (node.getAttribute('aria-hidden') === 'true') return false;
    }
    const rect = element.getBoundingClientRect();
    // Text that is there for a screen reader only is clipped to one pixel; it has no colour to see.
    return rect.width > 1 && rect.height > 1;
  };
  const describe = (element) => {
    const name = element.tagName.toLowerCase();
    const classes = (element.getAttribute('class') ?? '').split(/\s+/).filter(Boolean).slice(0, 3).join('.');
    return classes ? `${name}.${classes}` : name;
  };

  const text = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const words = node.textContent.trim();
    const parent = node.parentElement;
    if (!words || !parent || !shown(parent)) continue;
    if (parent.closest('[disabled], [aria-disabled="true"]')) continue; // a control that is off is exempt
    const style = getComputedStyle(parent);
    const background = behind(parent);
    const colour = parse(style.color);
    if (!background || !colour) {
      text.push({ unmeasured: true, where: describe(parent), sample: words.slice(0, 40) });
      continue;
    }
    let foreground = over(colour, background);
    for (let node2 = parent; node2; node2 = node2.parentElement) {
      const opacity = Number(getComputedStyle(node2).opacity);
      if (opacity < 1) foreground = over({ ...foreground, a: opacity }, background);
    }
    const size = parseFloat(style.fontSize);
    const bold = Number(style.fontWeight) >= 700;
    const large = size >= 24 || (size >= 18.66 && bold);
    text.push({
      foreground: hex(foreground),
      background: hex(background),
      ratio: Math.round(ratio(foreground, background) * 100) / 100,
      needed: large ? 3 : 4.5,
      size: Math.round(size * 10) / 10,
      bold,
      where: describe(parent),
      sample: words.slice(0, 40),
    });
  }

  // The edge of a field is what shows where to type or tick: it needs 3:1 against what is around it.
  const edges = [];
  for (const field of document.querySelectorAll('input:not([type=hidden]), select, textarea, [role=switch]')) {
    if (!shown(field) || field.disabled) continue;
    const style = getComputedStyle(field);
    if ((field.type === 'checkbox' || field.type === 'radio') && style.appearance !== 'none') {
      edges.push({ where: describe(field), native: true, type: field.type });
      continue;
    }
    // The box that shows where to type may be the field's own, or one drawn around it (a field without a
    // border of its own inside a bordered box).
    let box = field;
    let border = null;
    for (let node = field, steps = 0; node && steps < 3; node = node.parentElement, steps += 1) {
      const nodeStyle = getComputedStyle(node);
      const colour = parse(nodeStyle.borderTopColor);
      if (parseFloat(nodeStyle.borderTopWidth) > 0 && nodeStyle.borderTopStyle !== 'none' && colour && colour.a > 0) {
        box = node;
        border = colour;
        break;
      }
    }
    const outside = behind(box.parentElement ?? box);
    const inside = behind(box);
    if (!outside || !inside) continue;
    const edge = border ? over(border, outside) : inside;
    edges.push({
      where: describe(field) + (box === field ? '' : ` in ${describe(box)}`),
      type: field.getAttribute('role') ?? field.type ?? field.tagName.toLowerCase(),
      edge: hex(edge),
      around: hex(outside),
      ratio: Math.round(ratio(edge, outside) * 100) / 100,
      needed: 3,
    });
  }
  return { text, edges };
}

/** What a page must have whatever is on it: a language, a title, one main heading, headings in order, regions. */
function measureStructure() {
  const headings = [...document.querySelectorAll('h1, h2, h3, h4, h5, h6')]
    .filter((h) => h.getClientRects().length && !h.closest('[aria-hidden="true"]'))
    .map((h) => Number(h.tagName[1]));
  const skipped = [];
  for (let i = 1; i < headings.length; i += 1) {
    if (headings[i] > headings[i - 1] + 1) skipped.push(`h${headings[i - 1]} → h${headings[i]}`);
  }
  const unnamed = [...document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea')]
    .filter((el) => el.getClientRects().length)
    .filter((el) => {
      const labelled =
        el.getAttribute('aria-label') ||
        el.getAttribute('aria-labelledby') ||
        el.getAttribute('title') ||
        (el.labels && el.labels.length > 0) ||
        el.textContent.trim() ||
        el.querySelector('img[alt]:not([alt=""])');
      return !labelled;
    })
    .map((el) => el.outerHTML.slice(0, 80));
  const dialog = document.querySelector('[role=dialog], [role=alertdialog]');
  const dialogName = dialog
    ? dialog.getAttribute('aria-label') ||
      document.getElementById(dialog.getAttribute('aria-labelledby') ?? '')?.textContent.trim()
    : null;
  return {
    dialog: dialog ? { named: !!dialogName } : null,
    lang: document.documentElement.getAttribute('lang'),
    title: document.title,
    h1: headings.filter((level) => level === 1).length,
    skipped,
    main: document.querySelectorAll('main').length,
    nav: document.querySelectorAll('nav').length,
    banner: document.querySelectorAll('header, [role=banner]').length,
    unnamed,
    imagesWithoutAlt: [...document.querySelectorAll('img:not([alt])')].length,
  };
}

/** Width that does not fit, and text that is cut off, in the page as it is laid out now. */
function measureFit() {
  const overflow = document.documentElement.scrollWidth - window.innerWidth;
  const clipped = [];
  for (const element of document.querySelectorAll('body *')) {
    if (!element.getClientRects().length || !element.textContent.trim()) continue;
    if (element.closest('.sr-only, [aria-hidden="true"]')) continue;
    const style = getComputedStyle(element);
    const cutsWidth = ['hidden', 'clip'].includes(style.overflowX) && element.scrollWidth > element.clientWidth + 1;
    const cutsHeight = ['hidden', 'clip'].includes(style.overflowY) && element.scrollHeight > element.clientHeight + 1;
    if ((cutsWidth || cutsHeight) && element.clientWidth > 1 && element.clientHeight > 1) {
      clipped.push(`${element.tagName.toLowerCase()}: ${element.textContent.trim().slice(0, 40)}`);
    }
  }
  // When the page is wider than the window, what sticks out is named, so that the finding can be acted on.
  const wide = [];
  if (overflow > 1) {
    for (const element of document.querySelectorAll('body *')) {
      const rect = element.getBoundingClientRect();
      if (rect.width > 0 && rect.right > window.innerWidth + 1) {
        const classes = (element.getAttribute('class') ?? '').split(/\s+/).slice(0, 3).join('.');
        wide.push(`${element.tagName.toLowerCase()}.${classes} (to ${Math.round(rect.right)}px)`);
      }
    }
  }
  return { overflow, clipped: clipped.slice(0, 5), wide: wide.slice(0, 4) };
}

/** The control that has the keyboard focus now: what it is, whether its focus mark shows, whether it is covered. */
function measureFocused() {
  const element = document.activeElement;
  if (!element || element === document.body) return null;
  // The mark may be on the control or on a box around it. It is whatever looks different with the focus than
  // without it: outline, shadow or border.
  const chain = [];
  for (let node = element, steps = 0; node && steps < 4; node = node.parentElement, steps += 1) chain.push(node);
  const look = () =>
    chain.map((node) => {
      const style = getComputedStyle(node);
      const outline = style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0;
      return `${outline ? `${style.outlineWidth} ${style.outlineColor}` : 'none'}|${style.boxShadow}|${style.borderTopColor}`;
    });
  const focusedLook = look();
  element.blur();
  const restingLook = look();
  element.focus({ preventScroll: true });
  const changed = focusedLook.findIndex((value, index) => value !== restingLook[index]);
  const outlined = focusedLook.some((value, index) => value !== restingLook[index] && !value.startsWith('none|'));
  const rect = element.getBoundingClientRect();
  // Covered means wholly covered (WCAG 2.4.11). What counts is the part of the control that is inside the
  // window (a tall table is never all in view): its middle and four points near its corners. If every one of
  // them is under something that is neither the control nor around it, the control cannot be seen. Partly
  // covered is noted, not failed.
  const inset = 3;
  const left = Math.max(rect.left, 0);
  const right = Math.min(rect.right, window.innerWidth);
  const top = Math.max(rect.top, 0);
  const bottom = Math.min(rect.bottom, window.innerHeight);
  const inView = right - left > 2 * inset && bottom - top > 2 * inset;
  const points = inView
    ? [
        [(left + right) / 2, (top + bottom) / 2],
        [left + inset, top + inset],
        [right - inset, top + inset],
        [left + inset, bottom - inset],
        [right - inset, bottom - inset],
      ]
    : [];
  const hidden = points
    .map(([x, y]) => {
      const above = document.elementFromPoint(x, y);
      return above && above !== element && !element.contains(above) && !above.contains(element) ? above : null;
    })
    .filter(Boolean);
  const name =
    element.getAttribute('aria-label') ||
    (element.labels && element.labels[0] && element.labels[0].textContent.trim()) ||
    element.textContent.trim() ||
    element.getAttribute('name') ||
    '';
  const blocker = hidden[0];
  // A control is one control wherever the page has scrolled to: it is told apart by itself, not by its place.
  window.__a11ySeen ??= new WeakMap();
  if (!window.__a11ySeen.has(element)) {
    window.__a11yCount = (window.__a11yCount ?? 0) + 1;
    window.__a11ySeen.set(element, window.__a11yCount);
  }
  return {
    key: String(window.__a11ySeen.get(element)),
    what: `${element.tagName.toLowerCase()} "${name.slice(0, 40)}"`,
    mark: changed !== -1,
    markKind: changed === -1 ? 'none' : outlined ? 'outline' : 'border or shadow only',
    markOn: changed <= 0 ? 'the control' : 'a box around it',
    covered: points.length === 0 || hidden.length === points.length,
    partlyCovered: hidden.length > 0 && hidden.length < points.length,
    coveredBy: blocker
      ? blocker.tagName.toLowerCase() + '.' + (blocker.getAttribute('class') ?? '').split(' ')[0]
      : null,
    width: Math.round(rect.width),
    height: Math.round(rect.height),
  };
}

/** Every control a keyboard user must be able to reach on the page as it is now. */
function listTabbable() {
  const selector =
    'a[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), select:not([disabled]), ' +
    'textarea:not([disabled]), [tabindex]:not([tabindex="-1"]), summary';
  const scope = document.querySelector('[role=dialog][aria-modal=true], [role=alertdialog]') ?? document;
  const seenRadio = new Set();
  return [...scope.querySelectorAll(selector)]
    .filter((el) => {
      if (!el.getClientRects().length) return false;
      if (getComputedStyle(el).visibility === 'hidden') return false;
      if (el.closest('[inert], [aria-hidden="true"]')) return false;
      // What is inside a closed "details" cannot be reached until it is opened; its summary can.
      if (el.closest('details:not([open])') && !el.closest('summary')) return false;
      // The radios of one group are one stop: the arrow keys move within it.
      if (el.type === 'radio') {
        const group = el.name || el.closest('[role=radiogroup]');
        if (seenRadio.has(group)) return false;
        seenRadio.add(group);
      }
      return true;
    })
    .map((el) => {
      const name =
        el.getAttribute('aria-label') ||
        (el.labels && el.labels[0] && el.labels[0].textContent.trim()) ||
        el.textContent.trim() ||
        el.getAttribute('name') ||
        '';
      return `${el.tagName.toLowerCase()} "${name.slice(0, 40)}"`;
    });
}

// ---------------------------------------------------------------------------------------------------------
// One screen
// ---------------------------------------------------------------------------------------------------------

async function audit(page, screen, { keyboard = false } = {}) {
  const viewport = page.viewportSize();
  const label = `${screen} @${viewport.width}`;
  report.screens.push(label);

  // 1. The automated rules.
  await page.addScriptTag({ path: AXE });
  report.rules = await page.evaluate((tags) => window.axe.getRules(tags).length, AXE_TAGS);
  const axe = await page.evaluate(
    (tags) =>
      window.axe.run(document, { runOnly: { type: 'tag', values: tags }, resultTypes: ['violations', 'incomplete'] }),
    AXE_TAGS,
  );
  for (const violation of axe.violations) {
    const nodes = violation.nodes.map((node) => node.target.join(' ')).slice(0, 4);
    report.axe.push({
      screen: label,
      rule: violation.id,
      impact: violation.impact,
      count: violation.nodes.length,
      nodes,
    });
    fail('rule', label, `${violation.id} (${violation.impact}) × ${violation.nodes.length}: ${nodes.join(' | ')}`);
  }
  for (const open of axe.incomplete) {
    report.undecided.push({
      screen: label,
      rule: open.id,
      count: open.nodes.length,
      nodes: open.nodes.map((node) => node.target.join(' ')).slice(0, 3),
    });
  }

  // 2. Colours.
  const colours = await page.evaluate(measureColours);
  for (const item of colours.text) {
    report.contrast.push({ screen: label, ...item });
    if (!item.unmeasured && item.ratio < item.needed) {
      fail(
        'text contrast',
        label,
        `${item.ratio}:1 (needs ${item.needed}) ${item.foreground} on ${item.background}: “${item.sample}” in ${item.where}`,
      );
    }
  }
  for (const item of colours.edges) {
    report.edges.push({ screen: label, ...item });
    if (!item.native && item.ratio < item.needed) {
      fail(
        'field edge',
        label,
        `${item.ratio}:1 (needs 3) ${item.edge} against ${item.around}: ${item.type} ${item.where}`,
      );
    }
  }

  // 3. Structure.
  const structure = await page.evaluate(measureStructure);
  report.structure.push({ screen: label, ...structure });
  if (structure.lang !== 'en') fail('structure', label, `lang is ${structure.lang}`);
  if (!structure.title) fail('structure', label, 'the page has no title');
  // With a dialog open, the page beneath is hidden from a screen reader and the dialog's name stands for it.
  if (structure.dialog) {
    if (!structure.dialog.named) fail('structure', label, 'the dialog has no name');
  } else if (structure.h1 !== 1) {
    fail('structure', label, `${structure.h1} main headings (h1)`);
  }
  if (structure.skipped.length) fail('structure', label, `heading levels skipped: ${structure.skipped.join(', ')}`);
  if (!structure.dialog && structure.main !== 1) fail('structure', label, `${structure.main} main regions`);
  if (structure.unnamed.length) fail('structure', label, `controls without a name: ${structure.unnamed.join(' | ')}`);
  if (structure.imagesWithoutAlt) fail('structure', label, `${structure.imagesWithoutAlt} images without alt`);

  // 4. Fit at this width.
  const fit = await page.evaluate(measureFit);
  report.reflow.push({ screen: label, mode: 'as laid out', ...fit });
  if (fit.overflow > 1)
    fail('reflow', label, `the page is ${fit.overflow}px wider than the window: ${fit.wide.join(' | ')}`);

  // 5. The keyboard path (where asked: it moves the focus, so it is done last).
  if (keyboard) {
    // A mark that fades in would be read half way through; the fading is switched off for the reading.
    await page.addStyleTag({ content: '* { transition: none !important; animation: none !important; }' });
    const expected = await page.evaluate(listTabbable);
    const reached = new Map();
    await page.evaluate(() => {
      document.activeElement?.blur?.();
      window.scrollTo(0, 0);
    });
    for (let presses = 0; presses < expected.length + 12; presses += 1) {
      await page.keyboard.press('Tab');
      const focused = await page.evaluate(measureFocused);
      if (!focused) continue; // the focus left the page (the browser's own bars): the path is complete
      if (reached.has(focused.key)) break;
      reached.set(focused.key, focused);
    }
    const stops = [...reached.values()];
    report.keyboard.push({ screen: label, expected: expected.length, reached: stops.length, stops });
    const got = new Set(stops.map((stop) => stop.what));
    const missed = expected.filter((what) => !got.has(what));
    if (missed.length) fail('keyboard', label, `not reached with Tab: ${missed.slice(0, 6).join(' | ')}`);
    for (const stop of stops) {
      if (!stop.mark) fail('focus mark', label, `no visible focus mark on ${stop.what}`);
      if (stop.mark && stop.markKind !== 'outline') {
        fail(
          'focus mark',
          label,
          `the focus mark on ${stop.what} is a change of ${stop.markKind}, not the outline used everywhere else`,
        );
      }
      if (stop.covered) fail('focus covered', label, `${stop.what} is wholly under ${stop.coveredBy} when focused`);
    }
  }
}

/**
 * Lets a change of style land before the page is read. With "reduce motion" on, the app gives every change a
 * transition of a hundredth of a millisecond, which is nothing to see but does mean that a change is laid out on
 * the next frame, not at once. Read at once, the page still has its old layout (measured: a page that is 51 px
 * too wide at twice the text size read as fitting in 3 of 6 tries).
 */
const settle = (page) =>
  page.evaluate(
    () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done, 60)))),
  );

/**
 * The same screen with text at twice its size, and with wider spacing between letters, words and lines.
 * The standard asks for text at 200 % on an ordinary window (1.4.4) and for the narrow window at ordinary text
 * size (1.4.10). Twice the text size on the narrowest window is more than it asks; it is measured all the same
 * and kept apart by its name.
 */
async function auditResized(page, screen) {
  const width = page.viewportSize().width;
  const label = `${screen} @${width}`;
  // Twice the text size on the narrowest window is more than the standard asks: what does not fit there is
  // noted. On an ordinary window it is a failure.
  const beyond = width < 640;
  const report200 = beyond ? note : fail;
  const doubledKind = beyond ? 'text at 200 % on a 320 px window' : 'text at 200 %';
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '200%';
  });
  await settle(page);
  const doubled = await page.evaluate(measureFit);
  report.reflow.push({ screen: label, mode: 'text at 200 %', ...doubled });
  if (doubled.overflow > 1) {
    report200(
      doubledKind,
      label,
      `the page is ${doubled.overflow}px wider than the window: ${doubled.wide.join(' | ')}`,
    );
  }
  if (doubled.clipped.length) report200(doubledKind, label, `text is cut off: ${doubled.clipped.join(' | ')}`);
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '';
  });
  await settle(page);
  await page.evaluate(() => {
    const style = document.createElement('style');
    style.id = 'a11y-text-spacing';
    style.textContent =
      '* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; } ' +
      'p { margin-bottom: 2em !important; }';
    document.head.append(style);
  });
  await settle(page);
  const spaced = await page.evaluate(measureFit);
  report.reflow.push({ screen: label, mode: 'wider text spacing', ...spaced });
  if (spaced.overflow > 1) {
    fail('text spacing', label, `the page is ${spaced.overflow}px wider than the window: ${spaced.wide.join(' | ')}`);
  }
  if (spaced.clipped.length) fail('text spacing', label, `text is cut off: ${spaced.clipped.join(' | ')}`);
  await page.evaluate(() => document.getElementById('a11y-text-spacing')?.remove());
  await settle(page);
}

// ---------------------------------------------------------------------------------------------------------
// The screens
// ---------------------------------------------------------------------------------------------------------

async function loadScenario(page, title) {
  await page.getByRole('button', { name: 'Demo tools' }).click();
  await page
    .getByRole('dialog', { name: 'Demo tools' })
    .getByRole('button', { name: new RegExp(title) })
    .click();
  await page.getByRole('dialog', { name: 'Demo tools' }).waitFor({ state: 'hidden' });
}

const heading = (page, name, level) => page.getByRole('heading', level ? { name, level } : { name }).first();

/** Visits every screen once, calling `look(page, name)` on each. */
async function walk(page, look) {
  await page.goto(`${BASE}/`);
  await heading(page, /./, 1).waitFor();
  await look(page, 'landing');

  await page.getByRole('button', { name: 'About', exact: true }).click();
  await page.getByRole('dialog', { name: 'About Feeltriva' }).waitFor();
  await look(page, 'about dialog');
  await page.keyboard.press('Escape');
  await page.getByRole('dialog', { name: 'About Feeltriva' }).waitFor({ state: 'hidden' });

  await page.getByRole('button', { name: 'Demo tools' }).click();
  await page.getByRole('dialog', { name: 'Demo tools' }).waitFor();
  await look(page, 'demo tools dialog');
  await page.keyboard.press('Escape');
  await page.getByRole('dialog', { name: 'Demo tools' }).waitFor({ state: 'hidden' });

  // The start: the terms, the context, the description.
  await page.goto(`${BASE}/start`);
  await page.getByRole('checkbox', { name: /I understand/ }).waitFor();
  await look(page, 'start: terms');
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.getByText('Tick the box to confirm').waitFor();
  await look(page, 'start: terms with an error message');
  await page.getByRole('checkbox', { name: /I understand/ }).check();
  await page.getByRole('button', { name: 'Continue' }).click();
  await heading(page, 'A little context', 1).waitFor();
  await page.getByRole('radio', { name: /I’m an adult/ }).check();
  await look(page, 'start: context');
  await page.getByLabel('Age in years').fill('34');
  await page.getByRole('button', { name: 'Continue' }).click();
  await heading(page, 'Your symptoms', 1).waitFor();
  await page.getByRole('button', { name: 'Try an example conversation' }).click();
  await look(page, 'start: symptoms');
  await page.getByRole('button', { name: 'Continue' }).click();

  // The conversation, with each kind of question.
  await page.waitForURL('**/assess/**');
  await heading(page, /have you also noticed sample symptom C/).waitFor();
  await look(page, 'conversation: yes or no question');
  const confirm = page.getByRole('button', { name: /^That’s right: / });
  for (let left = await confirm.count(); left > 0; left -= 1) {
    await confirm.first().click();
    await page.waitForTimeout(250);
  }
  await page.getByRole('radio', { name: 'No', exact: true }).check();
  await page.getByRole('button', { name: 'Send answer' }).click();
  await heading(page, /how long have you had sample symptom A/).waitFor();
  await look(page, 'conversation: duration question');
  await page.getByRole('textbox', { name: 'How long' }).fill('3');
  await page.getByLabel('Unit of time').selectOption('days');
  await page.getByRole('button', { name: 'Send answer' }).click();
  await heading(page, /how much does sample symptom B affect your day/).waitFor();
  await look(page, 'conversation: one of several');
  await page.getByRole('radio', { name: 'A moderate amount' }).check();
  await page.getByRole('button', { name: 'Send answer' }).click();
  await heading(page, /which of these sample situations apply/).waitFor();
  await look(page, 'conversation: several of several');
  await page.getByRole('checkbox', { name: 'Sample situation 1' }).check();
  await page.getByRole('button', { name: 'Send answer' }).click();

  // The result, what supports it, the summary.
  await heading(page, 'That’s all the questions for now').waitFor();
  await look(page, 'conversation: no more questions');
  await page.getByRole('button', { name: 'See your next step' }).click();
  await page.waitForURL('**/results/**');
  await heading(page, 'What to do next', 2).waitFor();
  await heading(page, 'Illustrative possibility A').waitFor();
  await look(page, 'result');
  await page.getByRole('button', { name: 'View supporting information for Illustrative possibility A' }).click();
  await page.getByRole('dialog', { name: 'Supporting information' }).waitFor();
  await look(page, 'result: supporting information');
  await page.keyboard.press('Escape');
  await page.getByRole('dialog', { name: 'Supporting information' }).waitFor({ state: 'hidden' });
  await page.getByRole('link', { name: 'Prepare consultation summary' }).click();
  await page.waitForURL('**/summary/**');
  await page.getByRole('checkbox', { name: /I’ve reviewed this summary/ }).waitFor();
  await look(page, 'summary');

  // History, with a rename and a deletion in progress.
  await page.goto(`${BASE}/`);
  await loadScenario(page, 'Empty history');
  await page.waitForURL('**/history');
  await heading(page, 'No saved assessments yet').waitFor();
  await look(page, 'history: empty');
  await page.getByRole('button', { name: 'Start a sample assessment' }).click();
  await heading(page, 'Sample assessment 1').waitFor();
  await look(page, 'history: one saved check');
  await page.getByRole('button', { name: 'Rename: Sample assessment 1' }).click();
  await page.getByRole('dialog', { name: 'Rename this assessment' }).waitFor();
  await look(page, 'history: rename dialog');
  await page.keyboard.press('Escape');
  await page.getByRole('dialog', { name: 'Rename this assessment' }).waitFor({ state: 'hidden' });
  await page.getByRole('button', { name: 'Delete: Sample assessment 1' }).click();
  await page.getByRole('alertdialog', { name: 'Delete this assessment?' }).waitFor();
  await look(page, 'history: delete dialog');
  await page.getByRole('alertdialog').getByRole('button', { name: 'Delete assessment' }).click();
  await heading(page, 'Deletion scheduled').waitFor();
  await look(page, 'history: deletion receipt');

  // The states that are not a normal result.
  for (const [scenario, name] of [
    ['Urgent-state preview', 'urgent state'],
    ['Insufficient information', 'not enough information'],
    ['Unsupported scope', 'out of scope'],
    ['Backend unavailable and offline', 'service unavailable'],
    ['Session expired', 'session ended'],
    ['Correct an earlier answer', 'result with a correction'],
    ['Evidence missing', 'result without evidence'],
  ]) {
    await page.goto(`${BASE}/`);
    await loadScenario(page, scenario);
    await page.waitForURL(/\/(assess|results)\//);
    await heading(page, /./, 1).waitFor();
    await page.waitForTimeout(600);
    await look(page, name);
  }

  // The remaining pages.
  for (const [path, name] of [
    ['/settings/privacy', 'privacy settings'],
    ['/conditions/demo.possibility_a', 'condition information'],
    ['/conditions/unknown', 'condition information: none'],
    ['/nope', 'page not found'],
    ['/review', 'review: access needed'],
  ]) {
    await page.goto(`${BASE}${path}`);
    await heading(page, /./, 1).waitFor();
    await page.waitForTimeout(300);
    await look(page, name);
  }
}

// ---------------------------------------------------------------------------------------------------------

const browser = await chromium.launch({ channel: CHANNEL, headless: true });

/** The review workspace: its nineteen pages, and one row opened. Nothing is written or decided. */
const REVIEW_PAGES = [
  ['', 'review: overview'],
  ['diseases', 'review: condition names'],
  ['features', 'review: item names'],
  ['data', 'review: repeated headings'],
  ['links', 'review: links to outside lists'],
  ['suggestions', 'review: suggested matches'],
  ['evidence', 'review: statements'],
  ['rules', 'review: urgency rules'],
  ['releases', 'review: published versions'],
  ['more', 'review: more lists'],
  ['conditions', 'review: conditions'],
  ['items', 'review: items'],
  ['pairs', 'review: names that may mean the same'],
  ['facts', 'review: facts'],
  ['text-parts', 'review: parts of the text files'],
  ['sources', 'review: data sources'],
  ['questions', 'review: follow-up questions'],
  ['replies', 'review: standard replies'],
  ['rule-sets', 'review: sets of urgency rules'],
];

async function walkReview(page, look) {
  for (const [path, name] of REVIEW_PAGES) {
    await page.goto(`${BASE}/review/${path}`);
    await heading(page, /./, 1).waitFor({ timeout: 60_000 });
    // A list is read once its rows are there: the page asks the service for them after it is shown.
    await page.waitForLoadState('networkidle', { timeout: 90_000 });
    await page.waitForTimeout(400);
    await look(page, name);
  }
  // One row opened: the panel in which a note is written or a decision made. It is only looked at.
  await page.goto(`${BASE}/review/conditions`);
  await page.locator('tbody tr').first().waitFor({ timeout: 90_000 });
  await page.locator('tbody tr').first().getByRole('button').first().click();
  await page.getByRole('dialog').first().waitFor();
  await page.waitForLoadState('networkidle', { timeout: 90_000 });
  await look(page, 'review: one row opened');
  await page.keyboard.press('Escape');
}

async function pass(viewport, look) {
  const context = await browser.newContext({ viewport, reducedMotion: 'reduce' });
  const page = await context.newPage();
  page.setDefaultTimeout(10_000);
  if (TARGET === 'review') {
    // Reading only: a request that would change the stored data is a failure of the audit itself.
    page.on('request', (request) => {
      if (request.method() !== 'GET' && request.method() !== 'OPTIONS') {
        fail('wrote data', `@${viewport.width}`, `${request.method()} ${new URL(request.url()).pathname}`);
      }
    });
  }
  try {
    await (TARGET === 'review' ? walkReview : walk)(page, look);
  } catch (error) {
    fail('walk', `@${viewport.width}`, String(error).split('\n').slice(0, 3).join(' | '));
  }
  await context.close();
}

// Desktop: rules, colours, structure and the keyboard path. Phone: rules, colours and structure again, since
// the layout differs. Narrow: reflow, text at 200 % and wider spacing.
await pass(VIEWPORTS.desktop, (page, name) => audit(page, name, { keyboard: true }));
await pass(VIEWPORTS.phone, (page, name) => audit(page, name));
await pass(VIEWPORTS.narrow, async (page, name) => {
  await audit(page, name);
  await auditResized(page, name);
});
// Text at 200 % on a desktop window as well: the commonest way a page is enlarged.
await pass({ width: 1280, height: 800 }, (page, name) => auditResized(page, name));

await browser.close();

// ---------------------------------------------------------------------------------------------------------
// Summary
// ---------------------------------------------------------------------------------------------------------

const measured = report.contrast.filter((item) => !item.unmeasured);
const pairs = new Map();
for (const item of measured) {
  const key = `${item.foreground} on ${item.background} ${item.needed === 3 ? '(large)' : ''}`.trim();
  const known = pairs.get(key);
  if (!known) pairs.set(key, { ...item, uses: 1 });
  else known.uses += 1;
}
const lowest = [...pairs.entries()].sort((a, b) => a[1].ratio - b[1].ratio).slice(0, 12);
const edgePairs = new Map();
for (const item of report.edges.filter((edge) => !edge.native)) {
  edgePairs.set(`${item.type}: ${item.edge} against ${item.around}`, item.ratio);
}
const stops = report.keyboard.reduce((sum, item) => sum + item.reached, 0);
const smallest = report.keyboard
  .flatMap((item) => item.stops.map((stop) => ({ ...stop, screen: item.screen })))
  .sort((a, b) => Math.min(a.width, a.height) - Math.min(b.width, b.height))
  .slice(0, 8);

console.log('\n— What was measured —');
console.log(
  `screens looked at: ${report.screens.length} (${new Set(report.screens.map((s) => s.replace(/ @\d+$/, ''))).size} screens, at ${Object.values(
    VIEWPORTS,
  )
    .map((v) => v.width)
    .join(', ')} px)`,
);
console.log(
  `pieces of text measured for contrast: ${measured.length}; not measurable (picture behind): ${report.contrast.length - measured.length}`,
);
console.log(`distinct colour pairs: ${pairs.size}; the lowest:`);
for (const [key, item] of lowest)
  console.log(
    `  ${String(item.ratio).padEnd(6)} needs ${item.needed}  ${key}  (${item.uses} uses, e.g. “${item.sample}”)`,
  );
console.log(
  `field edges measured: ${report.edges.filter((e) => !e.native).length}; drawn by the browser (native tick boxes and radios): ${report.edges.filter((e) => e.native).length}`,
);
for (const [key, ratio] of edgePairs) console.log(`  ${String(ratio).padEnd(6)} needs 3    ${key}`);
console.log(`keyboard stops reached: ${stops} on ${report.keyboard.length} screens; the smallest:`);
for (const stop of smallest) console.log(`  ${stop.width}×${stop.height}  ${stop.what}  [${stop.screen}]`);
const partly = report.keyboard.flatMap((item) =>
  item.stops.filter((stop) => stop.partlyCovered).map((stop) => `${stop.what} by ${stop.coveredBy} [${item.screen}]`),
);
console.log(`focused controls partly under something else (allowed at level AA, noted): ${partly.length}`);
for (const line of partly.slice(0, 6)) console.log(`  ${line}`);
const marks = {};
for (const item of report.keyboard) {
  for (const stop of item.stops)
    marks[`${stop.markKind} on ${stop.markOn}`] = (marks[`${stop.markKind} on ${stop.markOn}`] ?? 0) + 1;
}
console.log(
  `focus marks: ${Object.entries(marks)
    .map(([kind, count]) => `${count} ${kind}`)
    .join(', ')}`,
);
console.log(`reflow and resize measurements: ${report.reflow.length}`);
const undecided = {};
for (const item of report.undecided) undecided[item.rule] = (undecided[item.rule] ?? 0) + item.count;
console.log(
  `automated rules run on each screen: ${report.rules}; left undecided by the rule engine (for a person or for the measurements above): ${
    Object.entries(undecided)
      .map(([rule, count]) => `${rule} × ${count}`)
      .join(', ') || 'none'
  }`,
);

const noteKinds = {};
for (const item of report.notes) noteKinds[item.kind] = (noteKinds[item.kind] ?? 0) + 1;
console.log(
  `noted, beyond what level AA asks: ${
    Object.entries(noteKinds)
      .map(([kind, count]) => `${kind} × ${count}`)
      .join(', ') || 'nothing'
  }`,
);
const byKind = {};
for (const failure of report.failures) byKind[failure.kind] = (byKind[failure.kind] ?? 0) + 1;
console.log(
  `\n${report.failures.length} failures${
    report.failures.length
      ? ': ' +
        Object.entries(byKind)
          .map(([k, n]) => `${k} ${n}`)
          .join(', ')
      : ''
  }`,
);
if (OUT) writeFileSync(OUT, JSON.stringify(report, null, 2));
process.exit(report.failures.length ? 1 : 0);
