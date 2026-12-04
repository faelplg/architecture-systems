# ADR-0001: Use LikeC4 for diagrams as code

- Status: accepted
- Date: 2026-12-04
- Decision owner: Rafael Goulart
- Tracking: [architecture-systems#1](https://github.com/faelplg/architecture-systems/issues/1)

## Context and problem statement

Product architecture needs a shared, reviewable notation with text equivalents and
measured product colours. Images maintained separately from the model drift.

## Decision drivers

- C4 context, container, component, and dynamic views from one model.
- Stable element IDs, typed relationships, JSON export, and generated alternatives.
- Explicit token-derived text, border, and relationship colours.
- Validation in CI and human review of rendered diagrams.

## Considered options

- LikeC4 with a pinned local dependency.
- General-purpose Mermaid diagrams.
- Manually maintained drawing files.

## Decision outcome

Use LikeC4 **1.61.1**, pinned without a range in `package.json` and `bun.lock`.
Use the shared [guide](../guide.md) and [legend](../legend.md). LikeC4 combines a
semantic model, C4 views, dynamic steps, and JSON export. Mermaid remains useful
for small explanations, but is not the canonical product architecture model.
Drawing files do not provide the required model-derived alternatives and checks.

## Consequences

Model changes and generated alternatives are reviewed together. Theme changes
must pass normal, protanopia, and deuteranopia contrast checks. PNG export needs
Playwright; validation and JSON export do not. Relationship keys require the
customization described in the guide. UI customization is experimental, so a
version upgrade requires checking the export hook and reviewing screenshots.

Automated checks cannot approve routing or visual quality. Cdo reviews context
and container images, including grayscale; Rafael approves screenshots before
merge and performs the merge. This decision does not authorize publishing.

## Links

- [LikeC4 project configuration](https://likec4.dev/config/)
- [LikeC4 CLI](https://likec4.dev/tooling/cli/)
- [MADR](https://adr.github.io/madr/)
- [ADR-0002: Hybrid placement](0002-hybrid-placement.md)
