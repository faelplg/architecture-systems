# ADR-0003: Vendor the Demerzel typefaces for the showcase site

- Status: accepted
- Date: 2026-12-05
- Decision owner: Rafael Goulart
- Tracking: [architecture-systems#2](https://github.com/faelplg/architecture-systems/issues/2)

## Context and problem statement

The showcase stylesheet names Instrument Serif, Instrument Sans and JetBrains
Mono first in its font stacks, as the Demerzel tokens do, but nothing loaded
them. Each reader saw whatever their machine had installed: Cdo measured the
map heading at about 587 px with the three families and about 757 px with a
Palatino or Georgia class fallback. The prints Rafael approves would not match
what ships. Rafael chose to include the three OFL families as woff2 in the
repository on 2026-12-05.

## Decision drivers

- Typography must not silently depend on a reviewer's machine.
- No third-party requests at read time; the site stays a static folder.
- Ship only what the stylesheet uses, with recorded provenance.

## Considered options

- Vendor the three OFL families as woff2 with `@font-face`.
- Drop the Demerzel names and declare a deliberate system stack.
- Load the families from a hosted font service.

## Decision outcome

Vendor them. `tools/showcase/assets/fonts/` holds the upstream woff2 files at
pinned commits, only the faces the stylesheet uses (Instrument Serif 400 and
italic 400; Instrument Sans 400, italic 400, 500, 600 and 700; JetBrains Mono
400 and 500), each family's OFL text, and `fonts.json` with every source URL
and sha256. `site.css` declares them with `font-display: swap` before the
existing fallback stacks. The build copies the files to `site/assets/fonts/`,
and `bun run test:a11y` fails if a `@font-face` src is missing or differs from
the manifest, if a face does not load from the site, or if the map and
landscape headings lose Instrument Serif's width.

## Consequences

The site carries about 420 KB of fonts, loaded only for the faces a page uses.
A face change means replacing the file and its manifest entry in one review.
LikeC4 diagram labels and the official PNG exports are unchanged: they keep
the bundled IBM Plex Sans. No size-adjusted fallback is declared yet, so the
first paint before a face arrives can reflow.

## Links

- [Showcase](../showcase.md)
- [Shared guide, Fonts](../guide.md#fonts)
- [ADR-0002: Keep current architecture with each product](0002-hybrid-placement.md)
