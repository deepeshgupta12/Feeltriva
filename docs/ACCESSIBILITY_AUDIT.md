# Accessibility audit of the web app (WCAG 2.2, levels A and AA)

Sub-steps M3.15 and M3.15a. Measured on 2026-11-30 in Chrome 158 on macOS: the person's screens on the
design demo (`pnpm dev`), and the review workspace on the stored data (`pnpm dev:review`).

## What this audit says, and what it does not

- Everything a machine can measure was measured in a real browser: 32 screens of the app and 20 of the
  review workspace, each at three window widths.
- It found **8 failures in the app and 1 in the review workspace. All 9 are fixed**, and the measurements
  were run again: no failure is left.
- It found one thing that is more than the standard asks (very large text on the narrowest window). Three
  cases of it are fixed; 24 screens are listed below as they are.
- One point was a choice for the owner: the field for describing one's gender told the browser not to
  remember it, where the standard asks that it says what it is for. The owner decided on 2026-11-30 that
  the browser may remember it, and the field now says what it is for.
- **Two parts of the plan row were not done, because they need a person:** listening to the app with a
  screen reader, and typing on real iOS and Android keyboards. The steps for both are written below.

So this document does not say "the app meets WCAG 2.2 AA". It says what was measured, what was wrong, what
was fixed, and what is still to be checked by a person.

## How it was measured

```bash
cd apps/web
pnpm dev
pnpm a11y
```

`pnpm a11y` runs `apps/web/scripts/a11y-audit.mjs`. It needs the design demo on port 5173 and no backend.
It ends with "0 failures" and exit code 0, or lists each failure with the screen it is on. Set `A11Y_OUT` to a
file path to keep every single measurement as JSON.

On each screen it does six things:

| What | How |
|---|---|
| Automated rules | axe-core 4.14.0, the 70 rules it has for WCAG 2.0, 2.1 and 2.2 at levels A and AA |
| Text contrast | Every visible piece of text: its colour against what is behind it, as the browser painted it |
| Field edges | Every text field, list box and switch: the edge that shows where it is, against its surroundings |
| Keyboard | The Tab key is pressed through the whole screen: every control must be reached, must show a focus mark, and must not be wholly under something else |
| Structure | Page language, page title, one main heading, no heading level skipped, one main region, a name on every control |
| Fit | No sideways scrolling at 320 px; text at 200 %; wider spacing between letters, words and lines |

The 32 screens: landing; About dialog; demo tools dialog; start (terms, terms with an error message,
context, symptoms); conversation (yes or no question, duration, one of several, several of several, no more
questions); result; supporting information; summary; history (empty, one saved check, rename dialog, delete
dialog, deletion receipt); urgent state; not enough information; out of scope; service unavailable; session
ended; result with a correction; result without evidence; privacy settings; condition information (with
content, without); page not found; review (access needed).

Window widths: 1440 px (desktop), 390 px (phone), 320 px (the narrowest the standard names). Text at 200 %
was also measured on a 1280 px window.

## Failures found, all fixed

| # | What was wrong | Where | WCAG | Measured before | After the fix |
|---|---|---|---|---|---|
| 1 | The edge of a text field or list box was too faint to see where it is | Every field: age, description, duration, rename, and the composer box | 1.4.11 Non-text Contrast (needs 3:1) | 1.3:1 on white, 1.22:1 in the composer bar | 4.98:1 and 4.67:1 |
| 2 | The message box showed that it had the focus only by a thin change of border colour | Conversation, the box "Add more details" | 2.4.7 Focus Visible | No outline | The same 2 px outline as every other control |
| 3 | A control that had the keyboard focus could be wholly hidden under the message bar that stays at the bottom | Conversation at 1440 px: "Send answer", an answer option, "Why this question?" | 2.4.11 Focus Not Obscured (new in 2.2) | 4 controls wholly covered | 0; the page now stops a focused control above the bar |
| 4 | A button showed "Remove/correct" but was named "Remove or correct: …" | 13 screens, 27 buttons | 2.5.3 Label in Name | Words shown were not in the name | The button shows "Remove or correct" |
| 5 | The messages of the conversation were list entries that belonged to no list | 6 conversation screens, 18 entries | 1.3.1 Info and Relationships | The list itself was marked as the live region, which removes "list" | The live region is around the list |
| 6 | A dialog whose text did not fit could not be scrolled with the keyboard | About dialog at 320 px | 2.1.1 Keyboard | Scrolling box could not take the focus | It takes the focus when it scrolls, and only then |
| 7 | A heading level was skipped | 6 result screens: "What we understood" (level 2) was followed by "Reported" (level 4) | 1.3.1 Info and Relationships | 18 skips | 0 |
| 8 | With wider text spacing or larger text on the narrowest window, the "Demo tools" button and the menu button were pushed out of the window | The demo notice and the two page headers | 1.4.12 Text Spacing (and beyond, see below) | Up to 82 px outside | Inside |

Four of these are also held by tests that run with `pnpm test` (the button's name, the list in the live region,
the heading levels, the room kept above the message bar).

## What was measured and passes

| What | Number measured | Result |
|---|---|---|
| Screens | 32 screens at 3 widths: 96 readings | — |
| Automated rules | 70 rules on each of the 96 readings | No violation |
| Text contrast | 2,593 pieces of text, 32 different colour pairs, none unmeasurable | Lowest 4.55:1 where 4.5:1 is needed (the green link colour on the pale amber notice); all pass |
| Field edges | 48 fields and switches | Lowest 4.67:1 where 3:1 is needed; all pass |
| Tick boxes and round option buttons | 57 | Drawn by the browser itself, so their edge is the browser's; not measured |
| Keyboard reach | 442 controls on 32 screens | All 442 reached with Tab |
| Focus mark | 442 | All show the 2 px outline: 437 on the control, 5 on the box around it (the message box) |
| Focused control hidden | 442 | None wholly hidden. 26 are partly under something else for a moment (the "Skip to main content" link is the usual one); the standard allows that at level AA |
| Sideways scrolling at 320 px | 96 readings | None |
| Text at 200 % on a 1280 px window | 32 screens | Nothing too wide, nothing cut off |
| Wider text spacing | 64 readings (320 px and 1280 px) | Nothing too wide, nothing cut off |
| Page language, title, one main heading, no skipped level, one main region, names | 96 readings | All pass |
| Small targets | 442 controls | 14 are under 24 px in one direction: 12 tick boxes and option buttons of 20 px, each inside a label at least 48 px high that is the real target, and 2 links inside a sentence (the standard exempts those) |

## Noted: more than the standard asks

The standard asks for text at 200 % on an ordinary window, and for the narrowest window (320 px) at
ordinary text size. Both pass. Both at once, twice the text size on a 320 px window, is more than it
asks. It was measured all the same.

On 24 of the 32 screens the page then becomes wider than the window, by 6 to 148 px. What no longer fits is a
single long word in a large heading (at that size one word is wider than the window) or a button whose
words stay on one line. Nothing is cut off; it can be reached by scrolling sideways. Three cases were fixed
because they were cheap (finding 8). The rest are left as they are. `pnpm a11y` prints them as "NOTE", with
the screen and what sticks out.

## What the rule engine could not decide

axe-core marks some checks "needs review" instead of pass or fail. There were three kinds:

| Rule | Times | What it is, and how it was settled |
|---|---|---|
| Focusable content inside something hidden from screen readers | 45 | The two invisible markers the dialog library puts around an open dialog to keep the Tab key inside it. They hold no content. By design |
| Text contrast it could not work out | 50 | Settled by this audit's own measurement, which read the painted colours of all 2,593 pieces of text |
| Name does not contain the visible words | 6 | The two switches on the privacy page. Their name is the sentence beside them, which is what a person sees as the label; the "On"/"Off" inside the switch is its state. Read in the code; not a failure |

## Not done: needs a person

**Reported by the owner on 2026-12-09:** "I checked this and it is fine" (decision E147). The owner did these
passes; what was heard and seen was not written down. The steps below stay as the way to repeat them.

These are the two parts of the plan row that a program cannot do. Until they are done, the audit is not
complete.

**1. Screen reader pass.** With VoiceOver (macOS and iOS), NVDA (Windows) and TalkBack (Android), go through
one whole check: start, agree to the terms, describe a symptom, answer each kind of question, read the
result, open the supporting information, prepare the summary, rename and delete in the history. Listen for:

- every control is announced with a name that says what it does;
- a new question, an error message and a result are announced when they appear, without moving the focus;
- a dialog is announced with its title, and after it closes the focus is back where it was;
- headings and the list of the conversation can be used to move around;
- nothing is announced twice, and nothing visible is skipped.

**2. Real phone keyboards.** On an iPhone and an Android phone, in the conversation and on the start page:

- the on-screen keyboard does not cover the field being typed in, or the "Send" button;
- the number keyboard comes up for the age and for a duration;
- the page does not jump or zoom when a field is tapped;
- the message bar stays reachable when the keyboard is open.

Also not measured here:

| What | Why |
|---|---|
| The browser's own zoom | The audit changed the text size and the window width instead, which is what zoom does to a page. A person should confirm at 200 % and 400 % zoom |
| Windows high-contrast (forced colours) mode | Needs Windows |
| Live mode | The same screens and components as the demo. Only the wording of the terms differs. The live browser test passes after the fixes (62 of 62), which shows the fixes broke nothing; it is not an accessibility measurement |
| Whether words are clear | Error messages, link texts and instructions were not judged for clarity. That is for a person |

## The review workspace

Measured the same way in M3.15a, with `pnpm a11y:review` (it needs the service on port 8000 and
`pnpm dev:review`). The audit opens the nineteen pages of the workspace and one row, on the stored data. It
only reads: it fails if the browser sends a request that would change anything, and none was sent.

| What | Number measured | Result |
|---|---|---|
| Screens | 20 screens at 3 widths: 60 readings | — |
| Automated rules | 70 rules on each reading | 1 violation, fixed (below) |
| Text contrast | 8,190 pieces of text, 12 colour pairs | Lowest 4.57:1 where 4.5:1 is needed; all pass |
| Field edges | 201 | Lowest 4.66:1 where 3:1 is needed; all pass (they share the fix of finding 1) |
| Keyboard reach and focus mark | 775 controls on 20 screens | All reached with Tab; all show the outline; none wholly hidden |
| Sideways scrolling at 320, 390 and 1440 px | 60 readings | None. Wide tables scroll inside their own box, which takes the focus |
| Text at 200 % on a 1280 px window; wider text spacing | 20 and 40 readings | Nothing too wide, nothing cut off |
| Requests that change data | every request of the run | None |

One failure, fixed: on the overview page the table of lists scrolls sideways on a narrow window, and its box
could not take the keyboard focus (WCAG 2.1.1; found at 390 px). It is a named, focusable box now, like the
other tables.

Three things were made better although the rules passed them: a tick box of 13 px is 20 px like the others;
the name in the first column of a list, which is the button that opens the row, is at least 44 px wide (a
three-letter name had been 21 px); and a control that is scrolled into view now stops below the notice at
the top of the page, not under it (this holds for the whole app).

Noted, beyond the standard: at twice the text size on a 320 px window, 14 of the 20 screens become wider
than the window, by 64 to 160 px.

Not done here either: the screen reader pass and real phone keyboards. The workspace is a desk tool, but a
reviewer who uses a screen reader is to be able to use it.

## The criteria of level A and AA, one by one

"Measured" means measured by `pnpm a11y` on all 32 screens. "Person" means it waits for the passes above.

| Criterion | State |
|---|---|
| 1.1.1 Non-text Content | Measured: no image without a text alternative, no control without a name. Whether an alternative says the right thing: person |
| 1.2.x Audio and video | Does not apply: there is none |
| 1.3.1 Info and Relationships | Measured; findings 5 and 7 fixed. Screen reader: person |
| 1.3.2 Meaningful Sequence | Keyboard order measured (442 controls, in page order). Reading order: person |
| 1.3.4 Orientation | Not locked to one orientation (nothing in the code does); not measured on a device |
| 1.3.5 Identify Input Purpose | **Fixed on 2026-11-30** (the owner's decision E115). The two gender fields collect something the standard lists and now tell the browser so (`autocomplete="sex"`); before, the free-text one said `autocomplete="off"`. No other field asks for data the standard lists (age is not on its list). Held by a test |
| 1.4.1 Use of Color | By design: the badge and panel components always carry an icon and words beside the colour. Not measured by this audit |
| 1.4.3 Contrast (Minimum) | Measured: 2,593 pieces of text, all pass |
| 1.4.4 Resize Text | Measured at 200 % on a 1280 px window: passes. Browser zoom: person |
| 1.4.5 Images of Text | Does not apply: none |
| 1.4.10 Reflow | Measured at 320 px: passes on all 96 readings |
| 1.4.11 Non-text Contrast | Measured; finding 1 fixed. Tick boxes and option buttons are the browser's own |
| 1.4.12 Text Spacing | Measured; finding 8 fixed; passes |
| 1.4.13 Content on Hover or Focus | The app shows nothing of its own on hover. The "Send" button has the browser's own tooltip, which the standard leaves to the browser |
| 2.1.1 Keyboard, 2.1.2 No Keyboard Trap | Measured; finding 6 fixed. Dialogs keep the focus inside and give it back (demo walk-through) |
| 2.1.4 Character Key Shortcuts | Does not apply: none |
| 2.2.1 Timing Adjustable | A check ends after 24 hours; the standard exempts limits over 20 hours |
| 2.3.1 Three Flashes | Does not apply: nothing flashes |
| 2.4.1 Bypass Blocks | "Skip to main content" is the first Tab stop (demo walk-through) |
| 2.4.2 Page Titled | Measured: every screen has a title |
| 2.4.3 Focus Order | Measured: Tab reaches every control once, in page order |
| 2.4.4 Link Purpose | Names are present (measured). Whether they are clear: person |
| 2.4.6 Headings and Labels | Present and in order (measured). Whether they describe: person |
| 2.4.7 Focus Visible | Measured: 442 of 442; finding 2 fixed |
| 2.4.11 Focus Not Obscured | Measured; finding 3 fixed |
| 2.5.1 to 2.5.4 Pointer and motion | No gesture, drag or motion control is used |
| 2.5.3 Label in Name | Measured; finding 4 fixed |
| 2.5.7 Dragging Movements | Does not apply: nothing is dragged |
| 2.5.8 Target Size | Measured: passes (see "Small targets") |
| 3.1.1 Language of Page | Measured: English |
| 3.2.x Predictable | Nothing changes on focus or on typing alone (by design); not measured |
| 3.2.6 Consistent Help | Not measured. The footer with its Contact entry is one component, so it is in the same place wherever it is shown; its contact text is still a draft |
| 3.3.1 Error Identification, 3.3.2 Labels | Fields have labels (measured); an error is shown in words beside its field with the alert role (tests of the pages). Screen reader: person |
| 3.3.3 Error Suggestion | Wording: person |
| 3.3.7 Redundant Entry | Nothing has to be entered twice; what was typed is kept when going back or after a failed request (tests) |
| 3.3.8 Accessible Authentication | Does not apply: there is no sign-in screen yet |
| 4.1.2 Name, Role, Value | Measured by the rules. Screen reader: person |
| 4.1.3 Status Messages | Status and alert regions are in the code, and the tests of the pages find error messages by their alert role. Whether they are announced: person |

## One thing learned about the measuring itself

The app tells the browser to make every change of style take a hundredth of a millisecond when a person has
asked for less motion. Nobody can see that, but it means a change is laid out one frame later. The first
version of this audit read the page straight after changing the text size and so read the old layout: a page
that was 51 px too wide was reported as fitting in 3 of 6 tries. The audit now waits for the change to land.
The earlier readings were thrown away and everything above is from runs made after that correction.
