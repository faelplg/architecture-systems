# architecture-systems

Shared architecture standard for lab.fael.tech products: one notation (LikeC4, C4 levels), lean arc42, MADR ADRs, token-generated diagram themes, and a showcase generated from each product's own model.

Each product keeps its current-state model under `docs/architecture/` in its own repository. This repository holds the shared standard, the themes, future-architecture proposals and the generated showcase.

Work is tracked on the [lab.fael.tech](https://github.com/users/faelplg/projects/1) board.

Start with the [guide](docs/guide.md), [legend](docs/legend.md),
[lean arc42 template](docs/template/README.md), and
[architecture decisions](docs/adr/0001-use-likec4.md).
The [example](examples/standard-theme/example.c4) is fictional theme test data.
Its [text alternatives](examples/standard-theme/text-alternatives.md) are generated
from LikeC4 JSON.

```sh
bun install --frozen-lockfile
bun run generate
bun run check
```

LikeC4 is pinned to 1.61.1. Themes under `themes/` are generated from the
committed token snapshot. See the guide for preview, PNG export, and visual
approval requirements. The production model and showcase arrive in later issues.
