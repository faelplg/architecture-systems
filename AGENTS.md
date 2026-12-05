# Architecture systems

Shared architecture standard, lean arc42 template, MADR decisions, and
token-generated LikeC4 themes for lab.fael.tech products.

- `docs/`: guide, legend, ADRs, and template.
- `tokens/`: source snapshots with provenance.
- `tools/`: theme, contrast, and text-alternative generators.
- `themes/`: generated artifacts only. Never edit by hand.
- `examples/standard-theme/`: fictional specimen, not product architecture.
- `showcase/products.json`: product list and pins; `tools/showcase/`: site generator.
- `site/`: generated showcase, ignored. Never edit or commit it.

Use English for repository text. Do not use em dashes or section divider lines.
Run `bun install --frozen-lockfile`, `bun run generate`, and `bun run check`.
Keep LikeC4 pinned at 1.61.1. Use local dependencies; no global installs.
See `docs/guide.md` for image export and the required human visual approval.
Build the showcase with `bun run build`, check it with `bun run test:a11y`, and
preview it with `bun run preview:site`. See `docs/showcase.md`.
