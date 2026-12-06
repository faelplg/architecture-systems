# Showcase

The showcase is a static site generated into ignored `site/` by `bun run build`.
It follows the documentary map pattern of the Radiant and Vault architecture
pages in design-systems, with LikeC4 as the source and the diagram layer. It
keeps no copy of any product model: ADR-0002 places current architecture with
each product.

```sh
bun install --frozen-lockfile
bun run build          # fetch, export, generate site/
bun run test:a11y      # axe, 24x24 targets, 320px reflow, theme contrast
bun run preview:site   # serve site/ on http://127.0.0.1:4173/
```

## Pages

| Page | Path | Theme |
| --- | --- | --- |
| Landscape | `site/index.html` | Neutral shell |
| Demerzel map | `site/demerzel/index.html` | Demerzel tokens (dark) |
| Use cases | `site/demerzel/use-cases/index.html` | Demerzel tokens (dark) |
| Decisions | `site/decisions/index.html` | Neutral shell |
| Guide | `site/guide/index.html` | Neutral shell |

Stable anchors: map sections (`#vision`, `#story-map`, `#s3` to `#s12`), plates
by LikeC4 view id (`#index`, `#containers`, `#core_components`), use cases by UC
id (`use-cases/index.html#UC-DMZ-01`), and ADRs by owner and id
(`decisions/index.html#demerzel-adr-0001`). The Guide legend
(`guide/index.html#legend`) is the glossary until a product publishes enough
terms of its own.

## Products and pins

[`showcase/products.json`](../showcase/products.json) lists every product in the
family. A `current` product names its repository, a full 40-character commit SHA,
its architecture path and LikeC4 project, its token snapshot, and selectors into
its own prose. A `placeholder` has a name only and appears on the landscape as a
dashed, neutral node.

For each current product the build:

1. Creates `.generated/products/<id>/` from scratch and runs a shallow, blob-less
   `git fetch` of exactly the pinned SHA, then checks that `git rev-parse HEAD`
   equals it. There is no cache and no fallback copy.
2. Runs the local LikeC4 1.61.1 `export json` of that project.
3. Runs the official review export (`tools/export-png.mjs` with `--workspace`):
   dark theme, element notation, appended relationship key, opaque canvas,
   using the product's own app config and pinned theme map. Only the views the
   site shows are exported.
4. Reads the product's committed `generated/text-alternatives.md`, matches each
   section to its view by title, and checks every numbered step against the
   JSON flow (source, target, kind, label). A mismatch fails the build.
5. Reads prose through the selectors in the manifest. A quote must occur
   verbatim, a paragraph prefix must match exactly one paragraph, and a
   section must exist. A missing selector fails the build.

Any failure removes `site/`, writes a `site/index.html` that says the build
failed and why, and exits non-zero. The same code path runs locally and in CI.
Every page footer, and the map header, link the source path and the commit.

To move a product to a newer model, change its `ref` in the manifest, run
`bun run build`, and review the result.

## Facts

The fact strip, layer stack, story map and step counts are computed from the
LikeC4 JSON in [`tools/showcase/model.mjs`](../tools/showcase/model.mjs): actors
are `person` elements, then `container`, `datastore` and `external-system`
elements, components grouped by parent container, use cases, and typed steps
(dynamic-view steps that carry a relationship kind). The build re-runs
`tools/showcase/facts.test.mjs`, which checks the derivation on a synthetic
model and the measured Demerzel values on the real export.

## Story map derivation

Demerzel has no committed story-map file, so the story map is derived from its
use cases:

- One activity column per dynamic view whose title is `UC-XXX-nn - name`, in
  UC id order. The column title is the name after the id, and it links to that
  use case.
- Rows list the model elements that take part in each view, by kind: actors,
  containers, components, datastores and external systems. A kind that never
  takes part is dropped.
- The last row is the typed step count of that view.

A dynamic view without a UC id in its title fails the build. If a product later
commits a machine-readable story map, the generator should read that instead.

## Map sections

Lean arc42 sections appear only when the product has source for them. For
Demerzel: context and scope (3), building blocks with the containers plate,
the Core components plate and layers (5), runtime as a pointer to the use cases
(6), deployment context in prose (7), decisions (9), risks (11) and links to go
deeper (12). Vision quotes the English product README and the Frame's English
result; Demerzel's Frame and Spec are otherwise in Portuguese until
demerzel#40.

The current-vs-target diff plate is a follow-up. It will be added once
architecture-systems#5 publishes a diff view under `proposals/<id>-target/`,
rendered as an official LikeC4 plate with its generated Diff text alternative
and Part 5 marks. Until then, if that folder exists, the build omits the
section and logs a notice; it does not fail, so #5 never waits on this site.
ADRs under `proposals/<id>-target/adr/` already join the Decisions page.

## Plates and the side index

Each plate shows the official export at Fit (the frame width), captioned
"Overview. Zoom in to read labels". A Zoom group offers Fit, 50% and 100% of
the export's natural width as `aria-pressed` buttons whose label also says
"(current)". At build time
[`tools/showcase/png-bbox.mjs`](../tools/showcase/png-bbox.mjs) finds the box of
pixels that differ from the canvas colour (above the appended key strip) and
stores it on the image as `data-content-x/y/width/height`; on 50% or 100% the
frame scrolls to that box (its left-middle when wider than the frame, its
centre otherwise) and recentres on resize. The geometry lives in
`tools/showcase/assets/zoom.js` and is unit tested. Below 768 CSS px the text
alternative moves above the zoom row and the plate, in DOM order, because it
is the primary reading path on a phone; the default stays Fit.

The side index is a `details.side-nav` disclosure, open in the HTML so it is a
plain list without the script. The script closes it at 900 CSS px and below,
where it sits above the page heading behind a 44 px "On this page" summary, and
keeps it open from 901 CSS px, where the summary is hidden and the list is
sticky.

## Fonts

The site uses Demerzel's Instrument Serif, Instrument Sans and JetBrains Mono,
vendored as woff2 in [`tools/showcase/assets/fonts/`](../tools/showcase/assets/fonts/)
under the OFL ([ADR-0003](adr/0003-vendor-showcase-fonts.md)). Only the faces
the stylesheet uses are included. `fonts.json` records each file's upstream URL
at a pinned commit and its sha256, and each family's `OFL.txt` sits beside it.
`site.css` declares them with `font-display: swap` before the fallback stacks;
the build copies the fonts and licences to `site/assets/fonts/`. To change a
face, replace the file and its manifest entry together.

## Accessibility

`bun run test:a11y` serves `site/` on a loopback port and, in one Chromium run,
scans the landscape and the Demerzel map at 375 and 1280 CSS px with axe-core
(`wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`), checks every link and
button for a 24 by 24 CSS px target or the inline or spacing exception, and
checks 320 CSS px reflow. It also asserts the behaviour above: the side index
is closed at 375 and 768 with the map heading above 350 px at 375, and open,
sticky and summary-less at 901 and 1280; on the containers plate and on
UC-DMZ-03, Fit is current by default, 50% and 100% move `aria-pressed` and the
"(current)" label, and each zoom leaves the frame on the stored content box;
at 375 the text alternative comes before the plate. For fonts, every
`@font-face` src must exist in the site and match the `fonts.json` sha256,
every vendored face must load from `/assets/fonts/`, and at 1280 the map and
landscape headings must have Instrument Serif's width. It then runs the theme contrast command. Pass `--all`
(`node tools/showcase/a11y.mjs --all`) to scan the sibling pages too.

Documented two-dimensional scroll regions: the story map, diagram plates and
data tables. Each is keyboard focusable and labelled. Use-case stepping never
plays by itself, uses Left and Right arrow keys only while focus is in that
flow, and is instant with `prefers-reduced-motion: reduce`. The numbered list is
complete without the script.

Automated checks do not replace the human gates: Cdo reviews the site prints
and the plate routing, and Rafael approves them before merge.
