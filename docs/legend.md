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

The [generated relationship key](../themes/demerzel/relationship-key.md) lists
line patterns, arrows, and notation names directly from the theme mapping.
The same generated data drives the preview key, exported key strip, and text
alternatives.

A browser-shaped container overrides its local LikeC4 notation with
`Container (web app)`; a rectangle keeps `Container`. Both use the same
container kind and generated token colours. A system shown with visible
children is labelled `System boundary (dashed group)`, with a dashed steel
sample and no kind chip. Its context view still uses `System of interest`.

Samples are text equivalents; renderer arrows use LikeC4's actual arrow shapes.
Every rendered view includes element notation and the relationship key, including
exports. Show at least the kinds present. The example customization shows the
complete relationship key. Each published view also links its generated text
alternative. Use `--dark --notation --notation-text full` for review exports.
