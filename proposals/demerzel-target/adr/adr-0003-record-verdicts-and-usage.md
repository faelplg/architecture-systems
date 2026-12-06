# ADR-0003: Record verdicts and usage in the task record, without judgment

- Status: proposed
- Date: 2026-12-05
- Decision owner: Rafael Goulart
- Tracking: [demerzel#36](https://github.com/faelplg/demerzel/issues/36) and
  [demerzel#35](https://github.com/faelplg/demerzel/issues/35) (milestone demerzel v1.0)
- Scope: architecture proposal in faelplg/architecture-systems. Nothing here is
  implemented. When the change is implemented, this file moves unchanged to
  `faelplg/demerzel/docs/architecture/` (architecture-systems ADR-0002, hybrid
  placement), keeping its number.

## Context and problem

`collect` tells the orchestrator that a report exists, not whether the work was
good, and today the verdict lives only in the orchestrator's session.
demerzel#36 proposes `demerzel record <id> --verdict accepted|rejected --by <role>`,
so the orchestrator or the verifier records its verdict against the collected
digest, and `status --json` returns `verdicts`. demerzel#35 proposes recording
the usage each harness reports at `collect` and `close`, exposed as `usage` in
`status --json`, never estimated. Demerzel's FRAME says Demerzel has no
judgment. PLAN.md lists both as items 12 and 13, and the closed GitHub
milestone "M6 - Records" described them together.

## Decision drivers

- Demerzel stores verdicts and usage; it never computes a verdict or an estimate.
- One record per task, so `status --json` stays the single envelope (ADR-0002).
- No new datastore and no new process.
- Settled direction only: the component that reads usage from each harness is
  an open question in #35.

## Considered options

1. Store verdicts and usage in the per-task record and expose them in `status --json`.
2. Add a separate verdict and usage store.
3. Leave verdicts and usage in the orchestrator session.

## Decision outcome

Option 1. A `Verifier` person (an independent verification session, like the
Orchestrator an agent session in a human-actor role) and the Orchestrator call
`demerzel record` through the CLI. Core records verdicts against the collected
digest, and usage at `collect` and `close`, in the existing per-project
registry. Option 2 splits one task's state across two stores; option 3 keeps the
answer to "what passed and what failed" out of reach of the dashboard.

Model marks:
- New element `verifier`; New relation `verifier -> demerzel.cli`.
- Changed relation `orchestrator -> demerzel.cli`: collects and closes →
  collects, closes and records verdicts.
- Changed relation `demerzel.core -> demerzel.registryStore`: records
  transitions → records transitions, verdicts and usage.
- Changed element `demerzel.registryStore` description: task records → task
  records with verdicts and usage.

## Consequences

- Two relation titles and the registry description change; no element is removed.
- Core's component decomposition does not change in this proposal. Which
  component reads usage from each harness stays open until #35 settles where
  Claude Code and Codex expose session usage.
- The verdict format is Radiant's (faelplg/radiant#36); Demerzel stores it as
  defined there.
- Whether a rejected task gets a new unit (#36 open question) is not decided here.

## Links

- [demerzel#36](https://github.com/faelplg/demerzel/issues/36)
- [demerzel#35](https://github.com/faelplg/demerzel/issues/35)
- [Demerzel current model at the pin](https://github.com/faelplg/demerzel/blob/dfa6109269b4a4f43fbf49214bc7aeace6814fc9/docs/architecture/model.c4)
- Proposal views: `target_index`, `target_containers`, `diff_index`, `diff_containers` in [../model/views.c4](../model/views.c4)
