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
| `container` | Rectangle or browser, solid | Container |
| `component` | Component, solid | Component |
| `datastore` | Storage cylinder, solid | Datastore (cylinder) |
| `queue` | Queue pipe, solid | Queue (pipe) |
| Parent with visible children | Dashed steel frame, 15% wash | System or container boundary (dashed group) |

| Relationship kind | Line sample | Arrow | Notation |
| --- | --- | --- | --- |
| `sync` | `────▶` solid | `normal`, filled | Synchronous call (solid, filled arrow) |
| `async` | `····▷` dotted | `open` | Asynchronous message (dotted, open arrow) |
| `data-flow` | `----<` dashed | `crow` | Data flow (dashed, crow arrow) |

Samples are text equivalents; renderer arrows use LikeC4's actual arrow shapes.
Every rendered view includes element notation and the relationship key, including
exports. Show at least the kinds present. The example customization shows the
complete relationship key. Each published view also links its generated text
alternative. Use `--dark --notation --notation-text full` for review exports.
