# Shared diagram legend

Kinds are shared across products; colours come from each product's generated
theme. Read the kind label, shape, outline, line pattern, and arrow together.
System and container both use rectangles, so colour alone never identifies the
level. Titles and notation identify their roles.

| Element kind | Shape and outline | Notation |
| --- | --- | --- |
| `person` | Person, solid | Person - human actor |
| `system` | Rectangle, solid | System of interest |
| `external-system` | Rectangle, dashed | External system (dashed outline) |
| `container` | Rectangle, solid | Container |
| `container` | Browser frame, solid | Container (web app) |
| `component` | Component, solid | Component |
| `datastore` | Storage cylinder, solid | Datastore (cylinder) |
| `queue` | Queue pipe, solid | Queue (pipe) |
| System with visible children | Dashed steel frame, 15% wash | System boundary (dashed group) |
| Container with visible children | Dashed steel frame, 15% wash | Container boundary (dashed group) |

The [generated relationship key](../themes/demerzel/relationship-key.md) lists
line patterns, arrows, and notation names directly from the theme mapping.
The same generated data drives the preview key, exported key strip, and text
alternatives.

A browser-shaped container overrides its local LikeC4 notation with
`Container (web app)`; a rectangle keeps `Container`. Both use the same
container kind and generated token colours. A system shown with visible
children is labelled `System boundary (dashed group)`, with a dashed steel
sample and no kind chip. Its context view still uses `System of interest`.

A container shown with visible children uses the canonical term
`Container boundary` (`Container boundary (dashed group)` in the shared legend),
also with a dashed steel sample and no kind chip. A view may add a short local
qualifier in parentheses, such as `Container boundary (Core modules)`. The
qualifier is local to the product and view; it is not a new kind or colour.
Do not use "module boundary", "package border", "subsystem frame", a combined
"System or container boundary" label, or `System boundary (dashed group)` on a
container.

Samples are text equivalents; renderer arrows use LikeC4's actual arrow shapes.
Every rendered view includes element notation and the relationship key, including
exports. Show at least the kinds present. The example customization shows the
complete relationship key. Each published view also links its generated text
alternative. Use `--dark --notation --notation-text full` for review exports.

## Proposal and diff marks

Future-architecture proposals under `proposals/` publish two kinds of views.
A `target_*` view shows the proposed state; a `diff_*` view shows the current
model with every proposed change marked. Marks add a shape cue and written
words to the kind's own outline and colour, never a colour alone and never a
new palette entry. Words, label formats and colours come from the `diff` block
of the generated theme map, in both schemes.

| Mark | Element | Relation label | Views |
| --- | --- | --- | --- |
| Unchanged | Kind outline only, no badge | Relation title | Both |
| Proposed | Solid 3px inner ring, badge `Proposed` | `Proposed: <title>` | `target_*` |
| New | Solid 3px inner ring, badge `New · ADR-nnnn` | `New · ADR-nnnn: <title>` | `diff_*` |
| Removed | Dashed outline, hatched fill, struck-through title, badge `Removed · ADR-nnnn`; stays in place | `Removed · ADR-nnnn: <title>` | `diff_*` |
| Changed | Kind outline only, badge `Changed · ADR-nnnn`, a `was → becomes` line | `Changed · ADR-nnnn: <was → becomes>` | `diff_*` |

The inner ring sits 3px inside the kind outline in that kind's stroke colour,
so New reads as a double solid outline. A dashed outline always means Removed
(or an external system, by kind), never New or Proposed. In a target view a
Changed item simply shows its target value, and Removed items are absent.
The badge sits inside the element's top-right corner, so arrowheads that end on
the outline never meet it. Each ADR id resolves to a file in the proposal's
`adr/` directory. In the interactive preview each badge is a link to that ADR,
with an accessible name and a target of at least 24x24 CSS px at 100% zoom;
static PNG exports show the same badge text. Proposal views add these rows to the exported key strip and a
"Proposal marks" block to the generated text alternative, whose `## Proposed`
or `## Diff` section lists every marked item with its ADR link.
