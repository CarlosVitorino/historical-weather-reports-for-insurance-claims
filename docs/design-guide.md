# Design guide: page layout and shared styles

Every public page, US and France, follows this guide. How pages behave on a phone (breakpoints, phone
components, page recipes) is in `docs/mobile-guide.md`. The tokens live in `:root` at the top of
`wxreport/site.py` (`CSS`). `tests/test_design.py` checks the rules marked **(tested)**.

## Why these rules

- **Content lines up with the header.** The logo and the content share one left edge, so the eye
  keeps one line as it moves between pages. Design systems such as
  [GOV.UK](https://design-system.service.gov.uk/styles/layout/) and
  [USWDS](https://designsystem.digital.gov/design-tokens/) do the same: one page-width container,
  and nothing wider than it.
- **Text is short enough to read.** A line of body text stays around 45 to 75 characters. Wider
  lines are hard to follow back to the next line. Reading pages use a narrow column, and on wide
  pages every lede or paragraph is capped at `--measure`.
- **A few named values, not many one-offs.** Widths, gutters, page spacing, title sizes and corner
  radii come from tokens. Then a change is made once and every page follows it.

## Widths: three containers

| Token | Value | Use it for |
|---|---|---|
| `--w-page` | 1160px | The header, the footer and every wide page: home, report pages, `/reports`, Storm Reports, Warnings, the free check and its result. |
| `--w-text` | 720px | Reading pages: guides, the guides index, methodology, certified records, legal pages. |
| `--w-form` | 680px | One-task pages: order, confirm, order status. |

The usable width is the token minus the gutter on each side (1112px, 672px and 632px on desktop).
Nothing is wider than `--w-page` **(tested: no page container sets its own max-width)**.

`--measure` (42rem, about 70 characters) caps a lede or paragraph on a wide page.

## The page container **(tested)**

Every page starts its `<main>` with one of these two:

1. **A full-width band** (`<section class="hero">`, `.rx`, `.rs`, `.cta`) whose content sits in a
   `.wrap`. Use it for pages with a dark hero.
2. **A `.page` element**, with one modifier at most:

```html
<div class="page">…</div>                 <!-- wide: Storm Reports, the free check -->
<article class="page page-text">…</article> <!-- guides and other reading pages -->
<div class="page page-form">…</div>       <!-- order, confirm, status -->
<section class="page page-tool">…</section> <!-- full-screen tools (Warnings): less space on top -->
```

Keep a page's own class next to it for scoped styles (`page page-text article`,
`page sr-wrap`), but never give that class a `max-width`, side padding or top and bottom padding:
those come from `.page`.

## Spacing

| Token | Desktop | Phones (≤560px) |
|---|---|---|
| `--gutter` (side padding of `.wrap` and `.page`) | 24px | 16px |
| `--page-top` | 48px | 32px |
| `--page-bottom` | 96px | 64px |

A phone carousel that bleeds to the screen edge uses `calc(-1 * var(--gutter))`, never a fixed
number.

## Titles

- Dark hero pages use the large display `h1` (home, report pages).
- Every other page's `h1` is `--fs-title` (`clamp(1.9rem, 4vw, 2.5rem)`), set by `.page h1`.
  Don't set a `font-size` on a page's `h1` again. Set only its margins.
- `.page-tool` titles shrink to 1.6rem on phones so the tool stays in view.
- Above a title: crumbs (when the page has a parent), then the `.eyebrow`, then the `h1`, then the
  `.lede`.

## Corner radii **(tested)**

| Token | Value | Use it for |
|---|---|---|
| `--r-xs` | 6px | Small chips, tags, tooltips, page thumbnails |
| `--r-sm` | 8px | Buttons, inputs, selects, menu items |
| `--r-md` | 12px | Menus, dropdowns, small boxes |
| `--r-lg` | 16px | Cards, panels, tables, the report card |
| `--r-pill` | 999px | Pills and badges |

Write `border-radius: var(--r-…)`. Only hairline marks (3px or less, such as legend swatches) may
use a raw number.

## Colors, type and shadow

These were already shared and stay as they are: the colour tokens (`--navy-*`, `--ink`, `--body`,
`--muted`, `--faint`, `--rule`, `--paper`, `--amber*`, `--green*`, `--red`, `--sky`), the two fonts
(`--sans` Geist, `--mono` Geist Mono for eyebrows and labels), and `--shadow` for raised cards.
Don't add a new colour for a single element; pick the nearest token.

## Checklist for a new page

1. Start `<main>` with a hero band and `.wrap`, or with `.page` plus one modifier from the list above.
2. No `max-width` or padding on the page's own wrapper class.
3. The `h1` takes its size from `.page h1`.
4. Long text on a wide page: put it in a `.lede` or cap it with `max-width: var(--measure)`.
5. Radii, gutters and spacing come from tokens.
6. Check it at 1440px and 390px: the content's left edge matches the logo, and it follows `docs/mobile-guide.md`.
7. Add the route to `PAGES` in `tests/test_design.py` if it is a new kind of page.

## Shared components

Every country's pages are drawn by the components in `wxreport/components/`; a country only gives data and words
(founder, 2027-01-02: one backbone for all the languages, with the small differences as options of the component, never
a copy in the country's package). Their words are in `wxreport/components/i18n/<lang>.py`; a regional variant such as
`fr_BE.py` holds only what it says differently ("avertissement", not "vigilance"), and a component takes the page's
locale (`fr-BE`). `tests/test_components.py` fails when a country draws a part a component owns.

- `wxreport/components/shell.py`: the header and footer of every page. A country gives a `Menu` (reports, a few bare
  links, resources, order page and price) and a `Foot` (disclaimer, links, legal links, fine print); the region picker,
  the phone menu, the country's other languages and the other countries come with it.
- `wxreport/components/order.py`: the order steps for every country and product (the multi-day report too): `form`
  (a country's own fields go in `extra` or `beside`), `page`, `confirm` (its rows, and the EU waiver in `consent`),
  `status` and `unavailable`.
- `wxreport/components/now.py`: the "right now" block that opens a storm page, with the page's **one offer**
  (`hook_box`). The US, Belgium and France fill in a `Place` (`markets/*/live.py`); France's options: `bulletin`,
  `text_lang`, `text`. "No warning" is said of our reading at its time, with the issuer's live page beside it.
- `wxreport/components/storm.py`: breadcrumb, figures, and a town's storm days (`storm_days`: the day card and the list).
- `wxreport/check.py`: the free check's form (`form`), and `box` for pages without the block.

One offer a page (founder, 2027-01-01): never a second "Damage at your home?" box. The day card has a link that fills
its date into the form above (`data-check-day`). `tests/test_storm_components.py` checks both rules in all three countries.
