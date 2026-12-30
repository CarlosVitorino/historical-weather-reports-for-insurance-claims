# Mobile guide: the phone base

Phones are the main channel, so every page is designed for a 390px screen as carefully as for desktop. This guide
adds to `docs/design-guide.md` (widths, gutters, radii); it says how a page behaves on a phone. The CSS lives in
one block at the end of `CSS` in `wxreport/site.py` ("Phone base"), the behaviour in `wxreport/static/phone.js`,
which every page loads. `tests/test_design.py` checks the rules marked **(tested)**.

## Five rules

1. **The hero fits one screen.** Eyebrow, title, the lede's first sentence, the form, one trust line. The rest of
   the lede, the bullet list (`.assure`), the source strip and the "order directly" link are hidden on phones.
   The layout does the lede split itself (`site._phone_lede`): write the first sentence so it stands alone.
2. **Scroll down, not sideways.** Lists, tabs and small tables instead of swipe rows. The picture strip is the only
   sideways scroller, and it always shows "2 / 5" and arrows. **(tested)**
3. **Show the gist, tap for more.** A FAQ shows four questions and "Show all". Detail sits in tabs or a fold.
4. **The action is under the thumb.** The action bar slides up once the hero form leaves the screen; the closing
   band shows one button back to that form instead of a second form. Tap targets are at least 44px.
5. **Only shared pieces.** A page is built from the components below. A page never writes its own phone CSS: if a
   component is missing, add it to the phone base and to this guide.

## Breakpoints **(tested)**

Two only: `@media (max-width:640px)` for phones and `@media (max-width:960px)` for tablets and narrow windows
(`min-width:641px` / `961px` for the opposite). No other widths.

## Sizes on phones

| What | Phone |
|---|---|
| Space between sections, `--section` | 40px |
| Section title to content, `--section-head` | 16px |
| Hero title | 2.05rem, at most 3 lines |
| Section title `h2` | 1.45rem |
| Body | 16px; nothing under 12px except mono eyebrows |
| Tap target | 44px |
| Gutter | 16px (`--gutter`) |

## Components

| Component | Markup | On a phone | Use for | Not for |
|---|---|---|---|---|
| Phone hero | `section.hero` with `.lede`, the check form (`check.form(variant="hero")`) | one screen, as rule 1 | every page with a dark hero | extra links or bullets inside it |
| Proof card | `.rp` (map or chart, `.facts`, `.rp-foot`) | map 200px, the first two facts | the sample, right under the hero form | more than one per page |
| Tabs | a container with `data-tabs`; each panel's `data-tab` is its short label (else its `h3`) | a segmented control, one panel shown | 2 to 4 parallel panels: "What you get" | content everyone must read; more than 4 |
| Row list | `.rt-grid` of `.rt-card`, `.rs-who`, `.glist` | one bordered list: thumbnail or title, one line, arrow | report types, who uses it, related guides | long text in a row |
| Tick list | `.rc-list`, `.md-inside` | compact ticked lines | what a report contains | more than 6 lines |
| Compare table | `table.compare` with our column `th.us` / `td.us` | first column, ours, and one other picked with a switch | us against the alternatives | sentences in cells |
| Steps | `ol.steps` | numbered, one column | how it works | more than 4 steps |
| Show all | `.faq`, or any list with `data-more="n"` | first 4 (or n) items, then "Show all" | FAQ, long lists | the price, the form, legal text |
| Day list | `.md-tbl` in `.md-tbl-wrap` | one row per day, four values, marks under it | the multi-day table | more than 4 values a row |
| Picture strip | `.gallery`, `.md-pages` | swipe, with "2 / 5" and arrows | sample pages, photos | cards with text |
| Action bar | built by phone.js from the hero form | bottom bar with the form's button | pages with a hero check form | pages that already have `.qc-sticky` or `.vr-sticky` |
| Step form | a `.form-card` with `data-step-form`, a `.step-next` button after the first field and the rest in `.step-rest` | the first field and Continue; Continue opens the rest | long order forms (multi-day) | a form sent back with an error (show every field) |
| Bottom sheet | the Warnings filters | slides up | filters, pickers | a few choices that fit inline |

The elements phone.js adds (`.m-seg`, `.m-count`, `.m-showall`, `.m-bar`, `.m-jump`) are hidden above 640px, so
desktop is unchanged. Without JavaScript every block still shows, stacked.

## Page recipes

- **Home** (US, France, Belgium): hero with form · proof card · what you get (tabs) · report types (row list) ·
  compare (table) · sample pages (picture strip) · how it works (steps) · FAQ (show all) · closing line and button.
- **Report page, relevé**: hero with form · proof card · what it shows (ticks) · who orders it (row list) ·
  limits · how it works · FAQ · other reports and guides (row lists) · closing line and button.
- **Multi-day**: hero with one button · proof card · order form · who it is for · every day of the sample (day
  list, picture strip) · other ways · FAQ.
- **Tools** (free check, result, order, warnings): title, the tool at once; filters in a bottom sheet.
- **Reading pages** (guides, method, legal): `.page-text`; related pages as a row list.

## Checklist for a new page

1. Pick its recipe above and build it from the components.
2. No new `@media` width; phone rules go in the phone base, not the page.
3. Check it at 390px: the hero form is in the first screen, nothing scrolls sideways except a picture strip.
