# Grasp design system

This is the approved visual design for `apps/web`, restored in December 2026 from screenshots after an unpushed version was lost. Values marked "measured" were sampled from those screenshots.

Change it only when asked to. If a change is intended, update this file, the tokens and the stored screenshots in the same commit.

## Philosophy

Grasp is a modern, understated academic workspace: calm, precise, accessible, mature.

- The mathematics is the loudest thing on a working page. Everything else is quieter.
- Structure comes from type, space and thin rules, not from boxes, colour or shadow.
- One accent colour, used for actions and selection only.
- Say only what is known. Counts are counts, confidence is a cautious label with its disclosure beside it, and nothing is invented to fill a page.

## Colour

Tokens live in `apps/web/app/globals.css` and are used through Tailwind (`bg-paper`, `text-muted`). Components never contain a raw hex value. The one exception is Clerk's `appearance` in `app/layout.tsx`, which needs literal colours; keep it in step.

| Token | Value | Use |
| --- | --- | --- |
| `paper` | `#f5f7f7` measured | Page background, header and footer |
| `surface` | `#ffffff` measured | Catalogue groups, editable fields, the level filter |
| `surface-locked` | `#fbfcfc` measured | Fields that can no longer be edited |
| `sunk` | `#e9eeef` measured | Neutral badges, loading bars |
| `ink` | `#19252d` measured | Text, headings, the active navigation underline |
| `muted` | `#53626b` measured | Secondary text |
| `rule` | `#e0e6e7` measured | Separators and group outlines |
| `rule-strong` | `#cbd4d6` measured | Outlines of labelled controls, locked fields, table heads |
| `field` | `#819097` | Outline of an editable field (3:1 against the page) |
| `accent` | `#366460` measured | Primary buttons, selection, links, focus ring |
| `accent-strong` | `#294e4b` | Accent when hovered |
| `accent-soft` | `#e1eeec` measured | Hovered rows, the primary skill badge |
| `good` / `good-soft` | `#426941` / `#e6f0e6` measured | Correct work |
| `bad` / `bad-soft` | `#97392f` / `#f8eae7` | Incorrect work, errors, deletion |
| `warn` / `warn-soft` | `#76540f` / `#f6eedb` | Partial marks, pending checks, hints |

Colour never carries meaning alone: outcomes also have an icon and a word.

## Typography

- **Lexend** (`font-heading`): wordmark, headings, topic names, the question, lines of working.
- **Geist** (`font-sans`, the default): everything else.

Both are self-hosted by `next/font`. Do not add a third family.

| Role | Classes |
| --- | --- |
| Page title (`PageTitle`) | Lexend, `text-3xl font-semibold tracking-tight` |
| Section title (`SectionTitle`) | Lexend, `text-xl font-semibold tracking-tight` |
| Subsection or domain heading (`SubsectionTitle`) | Lexend, `text-lg font-semibold` |
| Question (`QuestionText`) | Lexend, `text-xl leading-9`, regular weight |
| Topic name | Lexend: `text-lg` regular in ruled lists, `font-medium` in the catalogue |
| Introductions, worked steps | Geist, `text-base leading-7` |
| Interface text, descriptions, feedback | Geist, `text-sm leading-6` |
| Badges, levels, objective captions | Geist, `text-xs` |

600 is the heaviest weight. Maths is typeset by `components/maths/notation.tsx`: raised powers, true minus signs, upright letters.

## Spacing and shape

- Page padding: `px-5 py-8`, from `sm` `px-8 py-10`.
- Between major sections `space-y-8` to `space-y-12`; between catalogue groups `space-y-10`; ruled rows `py-3` or `py-4`.
- Radius: 6px (`rounded-md`) for buttons, fields and groups; 4px (`rounded`) for badges and filter segments; 8px for the agreement dialog.
- No shadows and no gradients.

## Layout

`PageShell` sets the header, the title and one of three widths (content width in brackets):

- `catalogue` (960px): Practice. The header and footer always use this width, so they line up with it.
- `workspace` (704px, the default): topic pages, Progress, Settings, legal pages.
- `overview` (640px): the account overview.

Patterns:

- **Overview:** greeting, total, one primary action, then recent topics as ruled rows, then the confidence disclosure.
- **Catalogue:** domain heading on the left, one white group of topic rows on the right. Rows show name, description, levels, status and Start or Continue. Domains come from `lib/curriculum.ts` and everything else from the API, so more topics mean longer groups, not a new layout.
- **Workspace:** a single column: back link, title, level, description, question control, skills, question, answers, then feedback below a rule.
- **Feedback:** heading with the attempt outcome opposite, ruled rows with one icon each, numbered worked solution, then Try this question again and Another question.

## Components

| Need | Use |
| --- | --- |
| Button | `Button`: `default` for the one main action, `outline` for others, `ghost` for hints, `danger` for deletion |
| Text field or select | `fieldClass`, plus `lockedFieldClass` once marked (`ui/field.ts`) |
| Badge | `Badge`: levels, skills and outcomes only |
| Inline link | the `text-link` utility |
| Error | `ErrorNotice` (announced to screen readers) |
| Loading | `Loading`, with words that say what is loading |
| Practised topics | `TopicList` (ruled rows) |
| Every topic | `TopicCatalogue` |
| Graph | `QuestionGraphs` (`components/maths/graph.tsx`): `ink` curve, `muted` axes, `rule-strong` grid, numbers outside the grid so they never cover the curve, always with its table |
| Question, hint | `QuestionText`, `HintNote` |

- One primary button per decision. "Next question" is outlined until the current question has been marked, so it does not compete with "Check my answer".
- Show skill descriptions to students, not internal ids such as `CAL-01`.
- Keep the sentence saying that only structured answers are marked, not free-form working.

## Responsive behaviour

Check 360, 768, 1024 and 1440px. Nothing may scroll sideways.

- Below `sm` the navigation moves to its own row under the wordmark, and row status moves under the description.
- Below `md` domain headings stack above their topics. From `lg` topic status has its own column.
- `pointer-coarse:` handles touch, whatever the width, because an iPad is as wide as a laptop. Controls become at least 44px tall, fields use 16px text (Safari zooms the page on anything smaller), and the maths symbol keys appear.

## Accessibility

- WCAG 2.2 AA: 4.5:1 for text, 3:1 for the outline of an editable field and for focus rings.
- Every action works from the keyboard, with a visible 2px accent focus ring. Rows show the hover colour on focus too.
- Hover does not exist on touch screens, so rows and buttons show the same colour while pressed (`active:`). Everything clickable has a pointer cursor, set once in `globals.css`.
- Real labels on every field. Help and errors are tied to it with `aria-describedby`; placeholders never carry instructions.
- Focus moves to the first invalid field, and to Feedback or Result after marking.
- One `h1` per page, headings in order, a skip link, and `prefers-reduced-motion` respected.
- Use `readOnly`, not `disabled`, on a field that must keep focus while it is being checked.

## Do not

- Use bright or corporate blue, or any second accent colour.
- Use gradients, shadows, glows, or squared or textured paper.
- Turn topics into a grid of cards, or put cards inside cards.
- Put decorative illustrations beside topics. A diagram belongs only where it helps answer the question.
- Add serif, monospaced or novelty fonts, or weights above 600.
- Add badges for anything except levels, skills and outcomes.
- Show percentages, scores, streaks or mastery the API does not provide.
- Hard-code topics in a component.
- Add a dependency only for styling.

## Visual regression tests

`apps/web/e2e/visual.spec.ts` compares Overview, Practice, Question, Feedback and Progress at all four widths with stored screenshots, using fixed API answers. It needs the Clerk test user described in `README.md`. Screenshots are stored per operating system, and the committed set is from Linux. To create a Windows or macOS set, or after an intended change, run this from `apps/web/` and look at every image before committing:

```
npm run test:e2e -- visual --update-snapshots
```
