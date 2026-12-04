# Shared architecture guide

Use LikeC4 1.61.1 for canonical product diagrams, as decided in
[ADR-0001](adr/0001-use-likec4.md). Keep each product's current-state model,
`UC-*-nn` use cases, prose, and product MADR ADRs under its own
`docs/architecture/`, following [ADR-0002](adr/0002-hybrid-placement.md).
Architecture-systems owns this standard and the shared themes. A later increment
adds the generated showcase and future-architecture proposals.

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
root discovers `demerzel-theme` and `demerzel-architecture-example` once each,
with unique names and no duplicate-project warning. The example config uses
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
`relationship-key.md`. Never edit generated artifacts or the example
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
The initial result is 44 PASS, 0 FAIL. The tightest text pair is container
description under deuteranopia, 4.59:1. Run the command for the complete table.

## Renderer decisions and limits

### Canvas

Use the supported experimental [UI customization slot](https://likec4.dev/tooling/customization/)
via `likec4.app.config.mjs`. The `LikeC4Diagram` wrapper imports the token CSS,
sets a solid background, and sets the diagram background CSS variable to
`var(--dz-bg)`. It also sets the outer diagram background, so transparent areas
keep the same ground. Preview and CLI PNG export both load this customization.
The project palette alone does not style the canvas. This integration is pinned
to 1.61.1 and needs a screenshot check when upgrading. Raw exports made with
`--no-app-config` or another customization do not carry this treatment.

### Parent boundaries

Use `styles.defaults.group` with the generated `boundary` palette: steel fill
and stroke, readable light text, dashed border, opacity 15. The container view
also explicitly styles `demerzel` as `boundary`, dashed, opacity 15%, overriding
the system kind's opaque style when children appear. Its local `notation`
override replaces the system's global label with the boundary label in the
native legend. The customization draws a dashed, low-opacity boundary sample
for that palette in element notation and in the overlay when a parent has
visible children. A regression check compares the local notation with the
generated group mapping. The native notation sample needs a version-specific
CSS rule because LikeC4 omits border and opacity from notation data. That rule
uses the generated group colour, border, and opacity. A component view must
apply the same treatment to its parent container. Solid elements retain
opacity 100.
The computed JSON verifies the explicit parent style; only the renderer can
confirm the final stroke and wash. The boundary palette keeps steel stroke
separate from the dark stroke used on solid elements. LikeC4 1.61.1 internally
fades a transparent group's border as well as its fill. `renderer.css`, loaded
through the customization, forces that boundary's stroke to opaque steel while
leaving the 15% wash in place. Its version-specific selector needs checking on
an upgrade.

### Relationship keys

LikeC4's element notation is enabled with `--notation --notation-text full`.
Relationship notation is not rendered by that built-in key in 1.61.1. The same
customization imports `theme-map.json` and renders its relationship samples,
colours, and notation names. The generator derives samples and notation text
from each relationship's line style and arrow, and writes the same key to
`themes/demerzel/relationship-key.md`; the shared legend links to that file.
The Python text generator reads the same map (its optional third argument can
select another theme map). There are no separately maintained relationship keys.
The overlay reserves bottom padding for the key. It is included in preview and
CLI PNG export; do not use `--server-url` with an uncustomized server. The
generated Markdown text alternatives include a relationship key for every view. When
embedding a PNG or using LikeC4's native Markdown export elsewhere, attach
[the legend](legend.md) and that view's generated alternative beside it. The
native Markdown exporter alone does not satisfy the shared standard.

### Fonts

Keep LikeC4's bundled IBM Plex Sans Variable for diagram labels and exports.
This is the supported default in 1.61.1; no remote fonts or local font presence
are required. Demerzel's Instrument Sans, Instrument Serif, and JetBrains Mono
tokens remain in the snapshot, but are not activated for this specimen.
Custom fonts would require locally supplied font files, CSS, and checking both
layout measurement and rendering. A font substitution is not a prerequisite
for this increment and must not silently depend on a reviewer's machine.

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

```sh
npx likec4@1.61.1 export png examples/standard-theme --dark --notation --notation-text full -o /tmp/as1-png
```

This command needs Playwright's matching browser. Do not install browsers
globally to complete this task. In the implementation environment it stops
because `chromium_headless_shell-1248` is absent; no PNG evidence is claimed.
The customization is compile-checked with LikeC4 build, but its pixels still
need review in a browser with the matching Playwright executable.

Before merge, Cdo reviews at least context and container views in dark theme,
with element notation and relationship key visible, plus grayscale and, when
available, protanopia and deuteranopia variants. Check that no label covers a
line or element and every arrow touches its target. Rafael approves the
screenshots and merges. Automated validation does not close these human gates.
