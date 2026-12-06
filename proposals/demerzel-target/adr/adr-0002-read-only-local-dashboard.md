# ADR-0002: Add a read-only local dashboard fed by demerzel status --json

- Status: proposed
- Date: 2026-12-05
- Decision owner: Rafael Goulart
- Tracking: [demerzel#33](https://github.com/faelplg/demerzel/issues/33) (milestone demerzel v1.0)
- Scope: architecture proposal in faelplg/architecture-systems. Nothing here is
  implemented. When the change is implemented, this file moves unchanged to
  `faelplg/demerzel/docs/architecture/` (architecture-systems ADR-0002, hybrid
  placement), keeping its number.

## Context and problem

The Demerzel design system draws each task as a mote around a particle robot,
but only from simulated data. demerzel#33 asks for a local dashboard that runs
`demerzel status --json`, maps each task to the robot's fields and passes the
list to `setTasks` on every refresh. The current model (demerzel#74, pinned at
`dfa6109`) has no dashboard, and its `docs/architecture/README.md` states that the dashboard in
issue #33 is future work. Its "Dashboard state provenance" section names the
`status --json` envelope as the source of every state the dashboard shows.

## Decision drivers

- One interface for task state: the CLI envelope, not the registry files.
- No new write path and no new datastore.
- Keep the judgment outside Demerzel (FRAME): the dashboard only shows state.
- Settled direction only: issue #34's dashboard actions are open questions.

## Considered options

1. A browser dashboard that reads `demerzel status --json` on each refresh.
2. A dashboard that reads the per-project registry files directly.
3. No dashboard; the orchestrator session stays the only view of a run.

## Decision outcome

Option 1. A read-only `Container (web app)` named Local dashboard inside the
Demerzel system boundary, with two relations: the Owner watches dispatched
tasks, and the dashboard reads `demerzel status --json` from the CLI on each
refresh. Option 2 would couple the page to the registry layout that Core owns.
Option 3 leaves the design-system robot on simulated data.

Model marks: New element `demerzel.dashboard`; New relations
`owner -> demerzel.dashboard` and `demerzel.dashboard -> demerzel.cli`.

## Consequences

- The dashboard depends only on the documented envelope fields `id`,
  `harness`, `lifecycle`, `agent`, `report` and `since`, and later on the
  `verdicts` and `usage` fields of ADR-0003.
- No component inside Core changes, and the registry gains no reader.
- How the page invokes the CLI (local server, file refresh or other) is left to
  #33's own Spec change; the model states only the dependency.
- The steering actions of demerzel#34 (pause, continue, follow-up) are out of
  this decision; they would add a write path that needs its own ADR.

## Links

- [demerzel#33](https://github.com/faelplg/demerzel/issues/33)
- [Demerzel current model at the pin](https://github.com/faelplg/demerzel/blob/dfa6109269b4a4f43fbf49214bc7aeace6814fc9/docs/architecture/model.c4)
- [Demerzel design-system README](https://github.com/faelplg/design-systems/blob/main/demerzel-design-system/README.md)
- Proposal views: `target_containers`, `diff_containers` in [../model/views.c4](../model/views.c4)
