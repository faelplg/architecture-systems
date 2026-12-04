# ADR-0002: Keep current architecture with each product

- Status: accepted
- Date: 2026-12-04
- Decision owner: Rafael Goulart
- Tracking: [architecture-systems#1](https://github.com/faelplg/architecture-systems/issues/1)

## Context and problem statement

A central architecture repository makes cross-product browsing convenient, but
separates the description of current behaviour from the changes that affect it.
Rafael chose hybrid placement on 2026-12-04.

## Decision drivers

- Update implementation and current architecture in the same review.
- Reuse one notation, theme pipeline, and documentation standard.
- Distinguish current behaviour from proposed future behaviour.

## Considered options

- Centralize every model in architecture-systems.
- Keep everything independently in each product.
- Keep product truth locally and shared material centrally.

## Decision outcome

Use the hybrid option. Each product owns `docs/architecture/`: its current-state
LikeC4 model, `UC-*-nn` use cases, lean arc42 prose, and product MADR ADRs.
Product ADRs are cited by ID from the model and prose.

Architecture-systems owns the shared standard, template, legend, token snapshots,
and generated themes. Later increments add future-architecture proposals and a
showcase generated from product models. The showcase must identify the source
repository and revision; it must not become a separately edited current model.

## Consequences

Product changes carry their architecture updates. Shared notation changes are
reviewed centrally and adopted explicitly by products. Future proposals remain
labelled as proposals until the product implements and records the decision.
There is no production Demerzel model or showcase in this increment. Deployment
views are deferred.

## Links

- [ADR-0001: Use LikeC4](0001-use-likec4.md)
- [Shared guide](../guide.md)
- [Lean arc42 template](../template/README.md)
