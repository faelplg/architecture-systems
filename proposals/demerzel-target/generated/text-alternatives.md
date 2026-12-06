<!-- Generated from LikeC4 JSON. Do not edit. -->

# Demerzel target context (proposal)

Proposed v1.0 context: the Verifier records verdicts. The dashboard is inside Demerzel; see the containers views.

## Elements

- `owner` (person, shape person): Owner. Human who decides scope, acceptance, startup permissions and worktree discard.
- `orchestrator` (person, shape person): Orchestrator. Main agent session with the owner; invokes the CLI and accepts work.
- `verifier` (person, shape person): Verifier. Independent verification session; records its verdict on a collected task.
- `demerzel` (system, shape rectangle): Demerzel. Local dispatch mechanics. Four module boundaries in one Bun CLI process, not independent services. Technology: Bun / TypeScript.
- `herdr` (external-system, shape rectangle): herdr. Local session backend, version 0.9.0 or newer. Existing project workspace; unit tabs, panes and agents. Technology: External / herdr >=0.9.0.
- `radiant` (external-system, shape rectangle): Radiant. Pinned checkout supplies validators, capability catalog and adapters; consumer Git holds contracts. User routing.json is read by its validator. Technology: External / Python >=3.9.
- `git` (external-system, shape rectangle): git. Local Git executable and consumer repository: committed maps, contracts, refs, branches and worktrees. Technology: External / Git.
- `claudeCode` (external-system, shape rectangle): Claude Code. Signed-in local harness launched by herdr. Enters the prepared worktree through a printing hook. Technology: External / CLI harness.
- `codex` (external-system, shape rectangle): Codex. Signed-in local harness launched in the prepared worktree by herdr. Startup update check disabled per launch. Technology: External / CLI harness.

## Relationships

- `owner` → `demerzel` [sync, solid, normal]: invokes commands and explicit human flags
- `orchestrator` → `demerzel` [sync, solid, normal]: dispatches, observes, collects, closes and records verdicts
- `verifier` → `demerzel` [sync, solid, normal]: Proposed: records a verdict on a collected task
- `owner` → `herdr` [sync, solid, normal]: clears startup prompts in the unit tab
- `demerzel` → `herdr` [sync, solid, normal]: probes, snapshots, creates tabs, starts and prompts agents, closes tabs
- `demerzel` → `radiant` [sync, solid, normal]: runs read-only validators and reads adapter catalog
- `demerzel` → `git` [sync, solid, normal]: reads committed inputs and manages worktrees
- `herdr` → `claudeCode` [async, dotted, open]: starts harness and delivers pointer-only request
- `claudeCode` → `demerzel` [data-flow, dashed, crow]: writes return report in task worktree
- `herdr` → `codex` [async, dotted, open]: starts harness and delivers pointer-only request
- `codex` → `demerzel` [data-flow, dashed, crow]: writes return report in task worktree

## Proposed

- Proposed: `verifier` (person) - Verifier. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- Proposed: `verifier` → `demerzel.cli` (sync) - records a verdict on a collected task. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)

## Legend

- Person - human actor (shape person, kind person)
- External system (dashed outline) (shape rectangle, kind external-system)
- System of interest (shape rectangle, kind system)

### Proposal marks

- Unchanged: kind outline only, no badge and no label prefix.
- Proposed: solid inner ring and badge "Proposed"; relation labels start with "Proposed:".

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).

# Demerzel target containers (proposal)

Proposed v1.0 containers: read-only local dashboard (ADR-0002), verdicts and usage in the task record (ADR-0003).

## Elements

- `owner` (person, shape person): Owner. Human who decides scope, acceptance, startup permissions and worktree discard.
- `orchestrator` (person, shape person): Orchestrator. Main agent session with the owner; invokes the CLI and accepts work.
- `verifier` (person, shape person): Verifier. Independent verification session; records its verdict on a collected task.
- `demerzel` (system, shape rectangle): Demerzel. Local dispatch mechanics. Four module boundaries in one Bun CLI process, not independent services. Parent boundary: dashed, fill opacity 15%. Technology: Bun / TypeScript.
- `demerzel.dashboard` (container, shape browser): Local dashboard. Read-only local view of dispatched tasks, drawn as the particle robot from demerzel status --json. Technology: Browser / demerzel-design-system robot.
- `demerzel.cli` (container, shape rectangle): CLI. src/cli.ts; src/cli/: parse arguments, compose adapters, render text or JSON and exit 0, 1 or 2. Technology: Bun / TypeScript.
- `demerzel.radiantIntegration` (container, shape rectangle): Radiant integration. src/radiant/: dispatch preflight and read-only units query. Uses committed contracts, pin gate and user routing. Technology: TypeScript / Python validators.
- `demerzel.core` (container, shape rectangle): Core. src/core/: resolved tasks, registry, locks, worktrees, preparation and supervision. No Radiant imports. Technology: TypeScript / Bun FFI.
- `radiant` (external-system, shape rectangle): Radiant. Pinned checkout supplies validators, capability catalog and adapters; consumer Git holds contracts. User routing.json is read by its validator. Technology: External / Python >=3.9.
- `demerzel.herdrBackend` (container, shape rectangle): herdr backend. src/herdr/: implements Core Backend with validated herdr CLI JSON; never creates a project workspace. Technology: TypeScript / subprocess argv.
- `demerzel.userConfig` (datastore, shape storage): User configuration file. $XDG_CONFIG_HOME/demerzel/config.json or ~/.config/demerzel/config.json. User-owned schema 1, herdr and radiant blocks. Technology: Local JSON.
- `herdr` (external-system, shape rectangle): herdr. Local session backend, version 0.9.0 or newer. Existing project workspace; unit tabs, panes and agents. Technology: External / herdr >=0.9.0.
- `git` (external-system, shape rectangle): git. Local Git executable and consumer repository: committed maps, contracts, refs, branches and worktrees. Technology: External / Git.
- `claudeCode` (external-system, shape rectangle): Claude Code. Signed-in local harness launched by herdr. Enters the prepared worktree through a printing hook. Technology: External / CLI harness.
- `codex` (external-system, shape rectangle): Codex. Signed-in local harness launched in the prepared worktree by herdr. Startup update check disabled per launch. Technology: External / CLI harness.
- `demerzel.registryStore` (datastore, shape storage): Per-project registry. $XDG_STATE_HOME/demerzel/ or ~/.local/state/demerzel/: projects/<repo>-<path-hash>/tasks, locks, logs and worktrees. Return reports live in task worktrees. Task records also hold verdicts against the collected digest and harness-reported usage. Technology: Local JSON and filesystem.

## Relationships

- `owner` → `demerzel.cli` [sync, solid, normal]: invokes commands and explicit human flags
- `orchestrator` → `demerzel.cli` [sync, solid, normal]: dispatches, observes, collects, closes and records verdicts
- `verifier` → `demerzel.cli` [sync, solid, normal]: Proposed: records a verdict on a collected task
- `demerzel.cli` → `demerzel.core` [sync, solid, normal]: invokes task commands
- `demerzel.cli` → `demerzel.herdrBackend` [sync, solid, normal]: composes HerdrBackend from herdr config
- `demerzel.core` → `demerzel.herdrBackend` [sync, solid, normal]: calls Backend interface
- `demerzel.cli` → `demerzel.radiantIntegration` [sync, solid, normal]: prepares dispatch or lists units
- `demerzel.radiantIntegration` → `demerzel.core` [sync, solid, normal]: uses registry observation and Git helpers for units
- `demerzel.core` → `demerzel.registryStore` [data-flow, dashed, crow]: reads records and reports; atomically records transitions, verdicts and usage
- `demerzel.cli` → `demerzel.userConfig` [data-flow, dashed, crow]: loads user configuration
- `demerzel.core` → `demerzel.userConfig` [data-flow, dashed, crow]: loads schema and adapter blocks
- `owner` → `demerzel.dashboard` [sync, solid, normal]: Proposed: watches dispatched tasks
- `demerzel.dashboard` → `demerzel.cli` [sync, solid, normal]: Proposed: reads demerzel status --json on each refresh
- `owner` → `herdr` [sync, solid, normal]: clears startup prompts in the unit tab
- `demerzel.herdrBackend` → `herdr` [sync, solid, normal]: probes, snapshots, creates tabs, starts and prompts agents, closes tabs
- `demerzel.radiantIntegration` → `radiant` [sync, solid, normal]: runs read-only validators and reads adapter catalog
- `demerzel.core` → `git` [sync, solid, normal]: resolves project, validates refs and manages worktrees
- `demerzel.herdrBackend` → `git` [sync, solid, normal]: checks Claude Code launch identity
- `demerzel.radiantIntegration` → `git` [sync, solid, normal]: reads base map, contract and report-ignore rule
- `herdr` → `claudeCode` [async, dotted, open]: starts harness and delivers pointer-only request
- `claudeCode` → `demerzel.registryStore` [data-flow, dashed, crow]: writes return report in task worktree
- `herdr` → `codex` [async, dotted, open]: starts harness and delivers pointer-only request
- `codex` → `demerzel.registryStore` [data-flow, dashed, crow]: writes return report in task worktree

## Proposed

- Proposed: `demerzel.dashboard` (container) - Local dashboard. [ADR-0002](../adr/adr-0002-read-only-local-dashboard.md)
- Proposed: `demerzel.dashboard` → `demerzel.cli` (sync) - reads demerzel status --json on each refresh. [ADR-0002](../adr/adr-0002-read-only-local-dashboard.md)
- Proposed: `owner` → `demerzel.dashboard` (sync) - watches dispatched tasks. [ADR-0002](../adr/adr-0002-read-only-local-dashboard.md)
- Proposed: `verifier` (person) - Verifier. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- Proposed: `verifier` → `demerzel.cli` (sync) - records a verdict on a collected task. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)

## Legend

- Container (web app) (shape browser, kind container)
- Person - human actor (shape person, kind person)
- Container (shape rectangle, kind container)
- External system (dashed outline) (shape rectangle, kind external-system)
- System boundary (dashed group) (shape rectangle, dashed group, fill opacity 15%)
- Datastore (cylinder) (shape storage, kind datastore)

### Proposal marks

- Unchanged: kind outline only, no badge and no label prefix.
- Proposed: solid inner ring and badge "Proposed"; relation labels start with "Proposed:".

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).

# Demerzel context - current vs target diff

Current model plus proposed changes, each marked New, Removed or Changed with its ADR.

## Elements

- `owner` (person, shape person): Owner. Human who decides scope, acceptance, startup permissions and worktree discard.
- `orchestrator` (person, shape person): Orchestrator. Main agent session with the owner; invokes the CLI and accepts work.
- `verifier` (person, shape person): Verifier. Independent verification session; records its verdict on a collected task.
- `demerzel` (system, shape rectangle): Demerzel. Local dispatch mechanics. Four module boundaries in one Bun CLI process, not independent services. Technology: Bun / TypeScript.
- `herdr` (external-system, shape rectangle): herdr. Local session backend, version 0.9.0 or newer. Existing project workspace; unit tabs, panes and agents. Technology: External / herdr >=0.9.0.
- `radiant` (external-system, shape rectangle): Radiant. Pinned checkout supplies validators, capability catalog and adapters; consumer Git holds contracts. User routing.json is read by its validator. Technology: External / Python >=3.9.
- `git` (external-system, shape rectangle): git. Local Git executable and consumer repository: committed maps, contracts, refs, branches and worktrees. Technology: External / Git.
- `claudeCode` (external-system, shape rectangle): Claude Code. Signed-in local harness launched by herdr. Enters the prepared worktree through a printing hook. Technology: External / CLI harness.
- `codex` (external-system, shape rectangle): Codex. Signed-in local harness launched in the prepared worktree by herdr. Startup update check disabled per launch. Technology: External / CLI harness.

## Relationships

- `owner` → `demerzel` [sync, solid, normal]: invokes commands and explicit human flags
- `orchestrator` → `demerzel` [sync, solid, normal]: Changed · ADR-0003: collects and closes → collects, closes and records verdicts
- `verifier` → `demerzel` [sync, solid, normal]: New · ADR-0003: records a verdict on a collected task
- `owner` → `herdr` [sync, solid, normal]: clears startup prompts in the unit tab
- `demerzel` → `herdr` [sync, solid, normal]: probes, snapshots, creates tabs, starts and prompts agents, closes tabs
- `demerzel` → `radiant` [sync, solid, normal]: runs read-only validators and reads adapter catalog
- `demerzel` → `git` [sync, solid, normal]: reads committed inputs and manages worktrees
- `herdr` → `claudeCode` [async, dotted, open]: starts harness and delivers pointer-only request
- `claudeCode` → `demerzel` [data-flow, dashed, crow]: writes return report in task worktree
- `herdr` → `codex` [async, dotted, open]: starts harness and delivers pointer-only request
- `codex` → `demerzel` [data-flow, dashed, crow]: writes return report in task worktree

## Diff

- New: `verifier` (person) - Verifier. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- New: `verifier` → `demerzel.cli` (sync) - records a verdict on a collected task. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- Changed: `orchestrator` → `demerzel.cli` (sync) - collects and closes → collects, closes and records verdicts. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)

## Legend

- Person - human actor (shape person, kind person)
- External system (dashed outline) (shape rectangle, kind external-system)
- System of interest (shape rectangle, kind system)

### Proposal marks

- Unchanged: kind outline only, no badge and no label prefix.
- New: solid inner ring and badge "New · ADR-nnnn"; relation labels start with "New · ADR-nnnn:".
- Removed: dashed outline, hatched fill, struck-through title and badge "Removed · ADR-nnnn"; relation labels start with "Removed · ADR-nnnn:".
- Changed: kind outline only, badge "Changed · ADR-nnnn" and a was → becomes line; relation labels start with "Changed · ADR-nnnn:".

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).

# Demerzel containers - current vs target diff

Current containers plus proposed changes, each marked New, Removed or Changed with its ADR.

## Elements

- `owner` (person, shape person): Owner. Human who decides scope, acceptance, startup permissions and worktree discard.
- `orchestrator` (person, shape person): Orchestrator. Main agent session with the owner; invokes the CLI and accepts work.
- `verifier` (person, shape person): Verifier. Independent verification session; records its verdict on a collected task.
- `demerzel` (system, shape rectangle): Demerzel. Local dispatch mechanics. Four module boundaries in one Bun CLI process, not independent services. Parent boundary: dashed, fill opacity 15%. Technology: Bun / TypeScript.
- `demerzel.dashboard` (container, shape browser): Local dashboard. Read-only local view of dispatched tasks, drawn as the particle robot from demerzel status --json. Technology: Browser / demerzel-design-system robot.
- `demerzel.cli` (container, shape rectangle): CLI. src/cli.ts; src/cli/: parse arguments, compose adapters, render text or JSON and exit 0, 1 or 2. Technology: Bun / TypeScript.
- `demerzel.radiantIntegration` (container, shape rectangle): Radiant integration. src/radiant/: dispatch preflight and read-only units query. Uses committed contracts, pin gate and user routing. Technology: TypeScript / Python validators.
- `demerzel.core` (container, shape rectangle): Core. src/core/: resolved tasks, registry, locks, worktrees, preparation and supervision. No Radiant imports. Technology: TypeScript / Bun FFI.
- `radiant` (external-system, shape rectangle): Radiant. Pinned checkout supplies validators, capability catalog and adapters; consumer Git holds contracts. User routing.json is read by its validator. Technology: External / Python >=3.9.
- `demerzel.herdrBackend` (container, shape rectangle): herdr backend. src/herdr/: implements Core Backend with validated herdr CLI JSON; never creates a project workspace. Technology: TypeScript / subprocess argv.
- `demerzel.userConfig` (datastore, shape storage): User configuration file. $XDG_CONFIG_HOME/demerzel/config.json or ~/.config/demerzel/config.json. User-owned schema 1, herdr and radiant blocks. Technology: Local JSON.
- `herdr` (external-system, shape rectangle): herdr. Local session backend, version 0.9.0 or newer. Existing project workspace; unit tabs, panes and agents. Technology: External / herdr >=0.9.0.
- `git` (external-system, shape rectangle): git. Local Git executable and consumer repository: committed maps, contracts, refs, branches and worktrees. Technology: External / Git.
- `claudeCode` (external-system, shape rectangle): Claude Code. Signed-in local harness launched by herdr. Enters the prepared worktree through a printing hook. Technology: External / CLI harness.
- `codex` (external-system, shape rectangle): Codex. Signed-in local harness launched in the prepared worktree by herdr. Startup update check disabled per launch. Technology: External / CLI harness.
- `demerzel.registryStore` (datastore, shape storage): Per-project registry. description: task records → task records with verdicts and usage Technology: Local JSON and filesystem.

## Relationships

- `owner` → `demerzel.cli` [sync, solid, normal]: invokes commands and explicit human flags
- `orchestrator` → `demerzel.cli` [sync, solid, normal]: Changed · ADR-0003: collects and closes → collects, closes and records verdicts
- `verifier` → `demerzel.cli` [sync, solid, normal]: New · ADR-0003: records a verdict on a collected task
- `demerzel.cli` → `demerzel.core` [sync, solid, normal]: invokes task commands
- `demerzel.cli` → `demerzel.herdrBackend` [sync, solid, normal]: composes HerdrBackend from herdr config
- `demerzel.core` → `demerzel.herdrBackend` [sync, solid, normal]: calls Backend interface
- `demerzel.cli` → `demerzel.radiantIntegration` [sync, solid, normal]: prepares dispatch or lists units
- `demerzel.radiantIntegration` → `demerzel.core` [sync, solid, normal]: uses registry observation and Git helpers for units
- `demerzel.core` → `demerzel.registryStore` [data-flow, dashed, crow]: Changed · ADR-0003: records transitions → records transitions, verdicts and usage
- `demerzel.cli` → `demerzel.userConfig` [data-flow, dashed, crow]: loads user configuration
- `demerzel.core` → `demerzel.userConfig` [data-flow, dashed, crow]: loads schema and adapter blocks
- `owner` → `demerzel.dashboard` [sync, solid, normal]: New · ADR-0002: watches dispatched tasks
- `demerzel.dashboard` → `demerzel.cli` [sync, solid, normal]: New · ADR-0002: reads demerzel status --json on each refresh
- `owner` → `herdr` [sync, solid, normal]: clears startup prompts in the unit tab
- `demerzel.herdrBackend` → `herdr` [sync, solid, normal]: probes, snapshots, creates tabs, starts and prompts agents, closes tabs
- `demerzel.radiantIntegration` → `radiant` [sync, solid, normal]: runs read-only validators and reads adapter catalog
- `demerzel.core` → `git` [sync, solid, normal]: resolves project, validates refs and manages worktrees
- `demerzel.herdrBackend` → `git` [sync, solid, normal]: checks Claude Code launch identity
- `demerzel.radiantIntegration` → `git` [sync, solid, normal]: reads base map, contract and report-ignore rule
- `herdr` → `claudeCode` [async, dotted, open]: starts harness and delivers pointer-only request
- `claudeCode` → `demerzel.registryStore` [data-flow, dashed, crow]: writes return report in task worktree
- `herdr` → `codex` [async, dotted, open]: starts harness and delivers pointer-only request
- `codex` → `demerzel.registryStore` [data-flow, dashed, crow]: writes return report in task worktree

## Diff

- New: `demerzel.dashboard` (container) - Local dashboard. [ADR-0002](../adr/adr-0002-read-only-local-dashboard.md)
- New: `demerzel.dashboard` → `demerzel.cli` (sync) - reads demerzel status --json on each refresh. [ADR-0002](../adr/adr-0002-read-only-local-dashboard.md)
- New: `owner` → `demerzel.dashboard` (sync) - watches dispatched tasks. [ADR-0002](../adr/adr-0002-read-only-local-dashboard.md)
- New: `verifier` (person) - Verifier. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- New: `verifier` → `demerzel.cli` (sync) - records a verdict on a collected task. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- Changed: `demerzel.core` → `demerzel.registryStore` (data-flow) - records transitions → records transitions, verdicts and usage. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- Changed: `demerzel.registryStore` (datastore) - description: task records → task records with verdicts and usage. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)
- Changed: `orchestrator` → `demerzel.cli` (sync) - collects and closes → collects, closes and records verdicts. [ADR-0003](../adr/adr-0003-record-verdicts-and-usage.md)

## Legend

- Container (web app) (shape browser, kind container)
- Person - human actor (shape person, kind person)
- Container (shape rectangle, kind container)
- External system (dashed outline) (shape rectangle, kind external-system)
- System boundary (dashed group) (shape rectangle, dashed group, fill opacity 15%)
- Datastore (cylinder) (shape storage, kind datastore)

### Proposal marks

- Unchanged: kind outline only, no badge and no label prefix.
- New: solid inner ring and badge "New · ADR-nnnn"; relation labels start with "New · ADR-nnnn:".
- Removed: dashed outline, hatched fill, struck-through title and badge "Removed · ADR-nnnn"; relation labels start with "Removed · ADR-nnnn:".
- Changed: kind outline only, badge "Changed · ADR-nnnn" and a was → becomes line; relation labels start with "Changed · ADR-nnnn:".

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).
