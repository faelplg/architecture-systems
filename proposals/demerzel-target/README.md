# Demerzel target architecture (proposal)

Status: proposal. Nothing here is implemented in
[faelplg/demerzel](https://github.com/faelplg/demerzel), and nothing here
replaces Demerzel's current-state model, which stays in
`docs/architecture/` of that repository.

The proposal shows the v1.0 items whose shape is settled in Demerzel's issues:

- [ADR-0002](adr/adr-0002-read-only-local-dashboard.md): a read-only local
  dashboard fed by `demerzel status --json` (demerzel#33).
- [ADR-0003](adr/adr-0003-record-verdicts-and-usage.md): verdicts by the
  orchestrator or a Verifier, and harness-reported usage, recorded in the task
  record without judgment (demerzel#36, demerzel#35).

Out of scope: the steering actions of demerzel#34, which have open product
questions, and the issues that change no element of the model.

## Views

| View | Shows |
| --- | --- |
| `target_index` | Proposed context |
| `target_containers` | Proposed containers |
| `diff_index` | Current context with the proposed changes marked |
| `diff_containers` | Current containers with the proposed changes marked |

Only `target_*` and `diff_*` views are published. The vendored current views
(`index`, `containers`, `core_components`, the `uc_dmz_*` use cases) stay in
the project unchanged and unpublished; Demerzel publishes them itself. Read
each PNG with the [shared legend](../../docs/legend.md#proposal-and-diff-marks)
and the [generated text alternatives](generated/text-alternatives.md), whose
`## Proposed` and `## Diff` sections list every marked item and its ADR.

## Baseline

[`baseline.json`](baseline.json) pins Demerzel's `docs/architecture/model.c4`
at merge `dfa6109269b4a4f43fbf49214bc7aeace6814fc9` (demerzel#74).
[`model/current/model.c4`](model/current/model.c4) is a byte-identical copy;
[`model/delta.c4`](model/delta.c4) adds the target with `extend`, status tags,
ADR tags and `was → becomes` metadata. A newer Demerzel model needs an explicit
re-pin.

## Reserved ADR ids

`ADR-0002` and `ADR-0003` continue Demerzel's own sequence
(`adr-0001-theme-consumption.md`), so the files move to
`faelplg/demerzel/docs/architecture/` unchanged when the work is implemented.
Demerzel should not take these numbers for other decisions meanwhile; if it
does, renumber here first.

## Regenerate and check

From the repository root:

```sh
bun run check                    # includes the proposal checks, offline
DEMERZEL_ROOT=/path/to/demerzel python3 tools/vendor-baseline.py --check
bun run generate:text:proposal   # text alternative and classification
bun run export:png:proposal      # dark and light review PNGs in .generated/review/
```

See [the guide](../../docs/guide.md#future-architecture-proposals) for the
mechanism, the checks and the review exports.

Cdo approved the proposal visuals with the recorded
[AC7 arrow-clearance exception](../../docs/guide.md#ac7-arrow-clearance-exception)
for LikeC4 1.61.1: at most 10 diagram units from the node box (20 px in a 2x
PNG), or up to 13 units to the visible fill in dark mode. Revisit it when
[upstream issue #3185](https://github.com/likec4/likec4/issues/3185) closes or
LikeC4 lets custom renderers set the attachment point. Rafael's final visual
approval and merge remain separate gates.
