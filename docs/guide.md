# Shared architecture guide

Use LikeC4 1.61.1 for canonical product diagrams, as decided in
[ADR-0001](adr/0001-use-likec4.md). Keep each product's current-state model,
`UC-*-nn` use cases, prose, and product MADR ADRs under its own
`docs/architecture/`, following [ADR-0002](adr/0002-hybrid-placement.md).
Architecture-systems owns this standard, the shared themes, the
[generated showcase](showcase.md) and future-architecture proposals.

## Model and prose

Use C4 context views for actors, system scope, and external dependencies;
container views for deployable applications and data stores; component views
when internal responsibilities need explanation; and dynamic views for use cases.
Deployment views are deferred and are not included here.

Use the [lean arc42 template](template/README.md) for context, building blocks,
runtime, deployment context in prose, decisions, and risks. Remove empty sections
and template prompts before publishing. Place diagrams, their legends, and links
to generated text alternatives next to the prose they explain.

Use MADR for decisions: status, date, context and problem, decision drivers,
considered options, outcome, consequences, and links. Cite ADR IDs from the model
and prose. Keep accepted history and supersede a decision with a linked new ADR.

Use the same [element and relationship kinds](legend.md) for every product.
Every relationship, including a dynamic return step, has a kind. Shapes,
outlines, labels, line patterns, and arrowheads carry meaning alongside colour.
Use stable IDs, meaningful relationship labels, descriptions, and technologies.
The example is fictional theme test data, not a production Demerzel model.

## Generate and check

Requirements: Node.js 22 or newer, Bun, and Python 3. Install locally:

```sh
bun install --frozen-lockfile
bun run generate
bun run check
```

The checks regenerate the theme, reject a tracked diff, measure contrast, validate
the example, export JSON, and regenerate the committed text alternatives.
Run these individual commands from the repository root:

```sh
node tools/generate-theme.mjs --tokens tokens/demerzel/tokens.css --out themes/demerzel
git diff --exit-code -- themes/demerzel
python3 tools/likec4-theme-contrast.py themes/demerzel/theme-map.json
npx likec4@1.61.1 validate examples/standard-theme
npx likec4@1.61.1 export json examples/standard-theme --pretty --skip-layout -o .generated/likec4.json
python3 tools/text-alternative-from-json.py .generated/likec4.json examples/standard-theme/text-alternatives.md
```

Bare `npx likec4@1.61.1 export json --pretty --skip-layout` from the repo
root discovers `demerzel-theme`, `demerzel-architecture-example` and the
`demerzel-target` proposal once each, with unique names and no
duplicate-project warning. The generated light config
(`themes/demerzel/light/likec4.config.json`, project `demerzel-theme-light`)
has no sources: it is only an `extends` target and never exported. The example config uses
LikeC4's `extends` to inherit the generated theme config and gives the example
its own name. It contains no palette. The specification remains a symlink to
the generated file, so there is no second set of colours to maintain.
The root JSON is an array of projects; the text generator accepts that array or
a single model and omits empty views. Explicit example-path commands still
select only the example. Intermediate JSON stays in ignored `.generated/`.

## Theme source and measurement

`tokens/demerzel/tokens.css` is the supplied snapshot from
`faelplg/design-systems` main, `demerzel-design-system/brand/tokens.css`, fetched
2026-12-04. Its header records the audit's earlier commit reference; it is not a
claim that the snapshot was fetched at that commit. Update the snapshot
explicitly, then regenerate and review the resulting colours.

`theme-map.json` records the actual `--tokens` input in `meta.sourceTokens`: a
repository-relative path for repository inputs and an absolute path for external
inputs. The token snapshot header retains upstream provenance.

The generator resolves colour primitives and `var()` aliases, rejecting missing
references and cycles. Its mapping emits `theme-map.json`, detailed
`likec4.config.json` palettes, `specification.c4`, and a generated
`relationship-key.md` plus `notation.css`. Never edit generated artifacts or the example
specification symlink target by hand. Text, stroke,
relationship line, label, and label background use explicit resolved values;
the DSL base colours only register names. Do not rely on LikeC4's derived palette
for text or borders.
Other products need their own token mapping once their tokens exist in
design-systems; do not apply Demerzel's mapping unchanged to unrelated tokens.

The only hard-coded colour override in generator source is pending
`--dz-crimson` `#F34A5E`, enabled by default until that primitive lands upstream.
`--current-crimson` disables it. The current kind mapping does not use crimson.
Queue descriptions use `--dz-abyss`, since `--dz-deep` on violet fails the
protanopia text threshold. Dark surfaces are not solid element fills.

The contrast command measures element fill/canvas, title/fill,
description/fill, stroke/fill, swatch/legend panel, relationship line/canvas,
label/background, legend text/panel, and group stroke/canvas. Every row must meet
3:1 for graphics or 4.5:1 for text in normal vision, protanopia, and deuteranopia.
The simulations use clamped linear RGB with the documented Vienot matrices.
They measure the palette, not rendered anti-aliasing or line routing.
With a `diff` block it also measures the Removed outline against the canvas,
the badge text against the badge fill, the badge border against the canvas, the
inner ring (kind stroke) against each kind fill, and the badge fill against
each kind fill. Each map has 61 rows, all PASS. In the dark map the tightest
text pair is container description under deuteranopia, 4.59:1. In the light
map the tightest pair is the queue fill (`--dz-violet`) against the parchment
canvas, and so the badge against the queue, 3.03:1. Run both commands for the
complete tables:

```sh
python3 tools/likec4-theme-contrast.py themes/demerzel/theme-map.json
python3 tools/likec4-theme-contrast.py themes/demerzel/theme-map-light.json
```

### Light theme map

`bun run generate` also writes `theme-map-light.json`, `light/likec4.config.json`
and `light/notation.css` from the same token snapshot. The light scheme table in
the generator names tokens only; a literal hex there is an error. The canvas is
`--dz-parchment` and the group boundary stroke `--dz-graphite-2`. The dark kind
fills fail 3:1 on parchment, so each kind maps to a passing token while keeping
the dark map's families: person `--dz-graphite-3`, system `--dz-deep`, external
system `--dz-graphite-2`, container `--dz-dominion-1`, component
`--dz-graphite-1`, datastore `--dz-radiant-1`, queue `--dz-violet`. Kind names,
shapes, outlines, line styles and notation are identical in both schemes. The
queue stays on violet because no other token passes as a queue fill; its pipe
shape and notation separate it from the datastore cylinder, so it carries no
extra word. `specification.c4` stays single: its base colours only register
names.

## Renderer decisions and limits

### Canvas

The supported experimental [UI customization slot](https://likec4.dev/tooling/customization/)
in `likec4.app.config.mjs` paints the preview on `var(--dz-bg)`. The project
palette alone does not style the canvas. Keep this integration pinned to 1.61.1
and check screenshots when upgrading.

LikeC4 1.61.1's PNG export page is deliberately transparent, and its CLI uses
Playwright's `omitBackground: true`. There is no CLI flag for an opaque PNG.
A solid preview style does not guarantee an opaque export. The official
`bun run export:png` post-step reads `canvas.hex` from the generated theme map
and composites every transparent or partially transparent pixel onto that
colour. Opaque source pixels retain their original RGB values. It writes an
RGBA PNG, reopens it, and fails if any pixel is still non-opaque. The Python
stdlib codec supports the non-interlaced 8-bit RGB/RGBA PNGs produced by
Playwright; other formats fail explicitly. No image package is required.

### Shape-specific container notation

The generated mapping records `container.shapeNotations`: rectangle is
`Container`, browser frame is `Container (web app)`. Both shapes use the same
`container` kind and token colours. Use LikeC4's supported local view style
`notation` override for browser-shaped containers. The example declares this
once in its `views` block for Cockpit, applying it to each view that includes
Cockpit. The native panel and generated text alternatives inherit that label.
A regression check rejects duplicate `Container` titles in every published
example view and checks each container's label against its shape.

### Parent boundaries

Use `styles.defaults.group` with the generated `boundary` palette: steel fill
and stroke, readable light text, dashed border, opacity 15. The container view
explicitly styles `demerzel` as `boundary`, dashed, opacity 15%, and uses local
notation `System boundary (dashed group)`. The context view retains its solid
system box and `System of interest` notation. Solid elements remain opaque.

The native export notation panel is a sibling of `LikeC4Diagram`; its sample
omits the view's border and opacity and normally adds the element's `system`
kind chip. Generated `themes/demerzel/notation.css` supplies a visible dashed
steel outline and a 15% wash, and hides the boundary entry's chip row. The
customization imports this stylesheet globally so it covers
`[data-testid="export-notation"]`, and inline for the preview's shadow root.
It uses palette-specific selectors, leaving the cyan context system and its
chip intact. These selectors depend on LikeC4 1.61.1's DOM and need browser
verification on upgrade. The native renderer is not patched.

The preview key, appended PNG strip, shared legend, and text-alternative legend
use `System boundary (dashed group)` for a parent system and
`Container boundary (dashed group)` (or a local qualified form such as
`Container boundary (Core modules)`) for a parent container, with no kind tag on
either legend entry. See [the shared legend](legend.md) for the qualifier rule
and forbidden wordings. Their sample and label come from the generated group
mapping and the view's own boundary notation. The real boundary stroke stays
opaque through `renderer.css`, which compensates for LikeC4 fading group borders
along with the fill. Regression checks compare the view notation with the group
mapping and reject `System boundary (dashed group)` on a parent container.

### Relationship keys

LikeC4's element notation is enabled with `--notation --notation-text full`.
Relationship notation is not rendered by that built-in key in 1.61.1. The same
customization imports `theme-map.json` and renders its relationship samples,
colours, and notation names. The generator derives samples and notation text
from each relationship's line style and arrow, and writes the same key to
`themes/demerzel/relationship-key.md`; the shared legend links to that file.
The Python text generator reads the same map (its optional third argument can
select another theme map). There are no separately maintained relationship keys.
In the interactive preview, fit-to-view reserves bottom padding for the key.
On the export page, `fitView` is false and padding cannot reserve space. The
customization preserves the export page's padding and hides the in-diagram
key via `.likec4-static-view` / `[data-testid="export-page"]` selectors.

The official export script keeps LikeC4's element notation in its existing
side column and renders the relationship key separately using LikeC4's
already-installed Playwright and bundled IBM Plex Sans font. It reads the
same generated map, includes a dashed boundary sample only when the view
contains that boundary, and appends the resulting strip below the screenshot.
The Python step adds rows without replacing any diagram pixels. PNGs contain
one relationship key, and neither key nor notation covers diagram content.
Raw `likec4 export png` does not append this key or flatten the canvas, so it
is an intermediate artifact rather than a review export.

The generated Markdown text alternatives include a relationship key for every
view. When embedding a PNG or using LikeC4's native Markdown export elsewhere,
attach [the legend](legend.md) and that view's generated alternative beside it.
The native Markdown exporter alone does not satisfy the shared standard.

### Fonts

Keep LikeC4's bundled IBM Plex Sans Variable for diagram labels and official
PNG exports. This is the supported default in 1.61.1; no remote fonts or local
font presence are required, and diagram typography must not depend on a
reviewer's machine. Demerzel's Instrument Sans, Instrument Serif, and JetBrains
Mono tokens remain in the snapshot but are not activated in diagrams.

The showcase site does use those three families. Following
[ADR-0003](adr/0003-vendor-showcase-fonts.md), it loads them from woff2 files
committed in `tools/showcase/assets/fonts/`, with `font-display: swap`, so site
typography no longer silently depends on fonts installed on the reviewer's
machine. See [the showcase guide](showcase.md#fonts).

## Text alternatives

Every published view has a committed generated alternative from LikeC4 JSON,
never a separately maintained description. It includes the view title and
description; stable element IDs, kinds, shapes, titles, descriptions, and
technologies; relationships with endpoints, titles, kinds, line styles, and
arrows; element notation; and the relationship key. Legend entries are
deduplicated by notation label while retaining every shape used for that label.
Dynamic steps follow
`view.flow` order and are numbered. Regenerate after any model change.
See the [example alternatives](../examples/standard-theme/text-alternatives.md).

## Visual review

Use the official review export from the repository root:

```sh
bun run export:png /tmp/as1-review-png
```

With no output directory, it writes to ignored `.generated/png/`. The script
runs `likec4 export png examples/standard-theme --dark --notation
--notation-text full`, generates a separate key strip, flattens onto the mapped
canvas, and verifies every output pixel is opaque. It emits `index.png`,
`containers.png`, and `uc_dmz_01.png`.

Playwright's matching `chromium-headless-shell` may already be in the user
cache. Check the installed Playwright version with
`node -p "require('playwright/package.json').version"`. LikeC4 1.61.1 currently
uses 1.64.1. If its matching browser is missing, run
`npx playwright@1.64.1 install chromium-headless-shell` from this local
checkout, using the version actually installed. This populates the user cache;
it does not install a global npm package. The `check` CI job installs no
browser and exports no PNG. The separate `showcase` job installs Chromium to
build the site, whose plates are official exports, and to run its
accessibility checks (see the [showcase notes](showcase.md)). `bun run check` tests compositing, opacity, and append geometry using tiny
stdlib-generated fixtures and needs no browser.

The Operator description is constrained to the left of LikeC4's bottom-right
person silhouette with a narrow, shape-specific CSS rule. The placeholder
meaning is unchanged. The dynamic specimen also sets explicit rank spacing
so numbered relationship labels fit between elements; a browser-free layout
check guards those label bounds. All three review PNGs were exported and
inspected after these changes. This does not replace Cdo's and Rafael's gates.

Before merge, Cdo reviews at least context and container views in dark theme,
with element notation and relationship key visible, plus grayscale and, when
available, protanopia and deuteranopia variants. Check that no label covers a
line or element and every arrow reaches its target within the
[AC7 exception](#ac7-arrow-clearance-exception). Rafael approves the
screenshots and merges. Automated validation does not close these human gates.

## Future-architecture proposals

A proposal shows a product's target architecture next to its current state
without editing the product repository. `proposals/<product>-target/` holds:

- `baseline.json`: repository, pull request, commit, path and sha256 of the
  product's current `model.c4`.
- `model/current/model.c4`: a byte-identical copy written by
  `python3 tools/vendor-baseline.py --write` (needs `DEMERZEL_ROOT`). Never edit
  it; re-pin by changing `commit` and running `--write` again. `--check` compares
  the sha256 offline and, when `DEMERZEL_ROOT` is set, the bytes at the pin.
- `model/delta.c4`: the target delta. New elements and relations carry
  `#new #adr-nnnn`. Existing items get `extend` blocks with `#changed` or
  `#removed`, one ADR tag, and for Changed items `field`, `was`, `becomes` and
  `change` metadata (`was → becomes` with U+2192). A relation `extend` names its
  kind and current title.
- `model/views.c4`: `target_*` and `diff_*` views. Only these prefixes are
  published; the vendored current views stay in the project unpublished. Labels
  set with `with { title }` and `with { description }` follow the formats of the
  [legend](legend.md#proposal-and-diff-marks).
- `adr/adr-nnnn-*.md`: MADR files numbered in the product's own sequence, so
  they move to the product repository unchanged when implemented.
- `generated/`: the text alternative and `diff-classification.json`.

`tools/target-diff.py` classifies New, Changed and Removed structurally by
comparing the target model with the vendored current model in a temporary
project, so a mark cannot drift from the models. Its check fails on an untagged
structural change, a status tag on an unchanged item, a `was` that differs from
the current value, a Changed item whose `becomes` equals `was` or the current
value, a Changed field other than title, technology, description or shape (a
kind change cannot be shown in a view), a change text without words on both
sides of its single `→`, a target view that does not show a Changed item's
`becomes` value (its shape through a view style), a marked item missing
from the diff views (or, for New and Changed, from the target views), a missing
ADR file, a label or description that differs from the declared mark, a Removed
item in a target view, an ad-hoc colour, or stale generated files. An edge takes the status of its direct relation; a pure
roll-up takes the status its relations share, and a roll-up with mixed statuses
fails, so exclude the lower-level relation from that view.

`bun run check` covers proposals offline: it validates the proposal, validates
the vendored current model in a temporary project (and
`$DEMERZEL_ROOT/docs/architecture` when `DEMERZEL_ROOT` is set), regenerates the
committed text and classification, and runs the consistency check and tests. A
layout test keeps every proposal edge label clear of leaf nodes, group frame
lines and other labels. An attachment test checks every proposal and example
edge: its arrow tip stays outside its target box and within 10 diagram units of
it, on a segment that points into it, and its path starts on its source. The tip is
measured from the path endpoint using the pinned native marker geometry and
resting stroke width, not from the path anchor alone; another test keeps
`renderer.css` from moving or resizing a node box.

### AC7 arrow-clearance exception

Cdo approved the proposal visuals with this recorded exception (option b):

> a ponta pode parar a no máximo 10 unidades de diagrama (20 px no PNG 2x) da caixa do nó; no escuro, até 13 unidades até o preenchimento visível. Continuam falhando: seta que entra no nó, alvo errado, gap acima de 10 e label sobre linha ou elemento.

The arrow tip may stop at most 10 diagram units (20 px in a 2x PNG) from the
node box; in dark mode, the distance to the visible fill may be up to 13 diagram
units. An arrow that enters or crosses a node, points at the wrong target,
leaves a gap above 10 diagram units from the node box, or has a label over a
line or element still fails AC7.

This is an AC7 exception for LikeC4 1.61.1 native arrow clearance only, also
present in demerzel#74 and architecture-systems#6. Revisit this exception when
[upstream issue #3185](https://github.com/likec4/likec4/issues/3185) closes or
LikeC4 lets custom renderers set the attachment point. The proposal renderer
must stay pixel-identical on edges: do not change routing, node boxes or theme
colours to close this native clearance.

`bun run export:png:proposal` writes opaque dark and light review PNGs of the
proposal views to `.generated/review/`, named `<view>-<scheme>.png`. It renders
with `tools/proposal-renderer/` bound to that scheme's theme map, appends the
key strip with the proposal marks, and flattens onto that scheme's canvas. A
light export uses a temporary project that extends the light config and links
the proposal's sources, so no light project joins root discovery. Any project
can be exported the same way:

```sh
node tools/export-png.mjs --source examples/standard-theme --scheme light .generated/review
python3 tools/simulate-png.py .generated/review/diff_containers-dark.png
```

`simulate-png.py` writes grayscale, protanopia and deuteranopia copies with the
contrast script's matrices. They are review aids, not gates. The proposal
renderer depends on LikeC4 1.61.1's `ElementShape` slot and DOM, like
`notation.css`; recheck the PNGs on every upgrade. Rendered PNGs still need
Cdo's review and Rafael's screenshot approval before merge.
