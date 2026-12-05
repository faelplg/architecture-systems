<!-- Generated from LikeC4 JSON. Do not edit. -->

# Example context - Demerzel

Placeholder context view for theme preview. Not production architecture.

## Elements

- `operator` (person, shape person): Operator. Example human operator. Placeholder, not a real person.
- `demerzel` (system, shape rectangle): Demerzel. Example system of interest for the architecture-systems pilot.
- `assistant` (external-system, shape rectangle): External assistant. Example external system. Placeholder dependency. Technology: External.

## Relationships

- `operator` → `demerzel` [sync, solid, normal]: opens the cockpit
- `demerzel` → `assistant` [async, dotted, open]: asks for a summary

## Legend

- Person - human actor (shape person, kind person)
- External system (dashed outline) (shape rectangle, kind external-system)
- System of interest (shape rectangle, kind system)

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).

# Example containers - Demerzel

Placeholder container view for theme preview.

## Elements

- `operator` (person, shape person): Operator. Example human operator. Placeholder, not a real person.
- `demerzel` (system, shape rectangle): Demerzel. Example system of interest for the architecture-systems pilot. Parent boundary: dashed, fill opacity 15%.
- `demerzel.cockpit` (container, shape browser): Cockpit. Example monitoring interface container.
- `demerzel.collector` (container, shape rectangle): Collector. Example telemetry collector container.
- `demerzel.taskQueue` (queue, shape queue): Task queue. Example queue of work items.
- `demerzel.eventLog` (datastore, shape storage): Event log. Example datastore of telemetry events.
- `assistant` (external-system, shape rectangle): External assistant. Example external system. Placeholder dependency. Technology: External.

## Relationships

- `operator` → `demerzel.cockpit` [sync, solid, normal]: opens the cockpit
- `demerzel.cockpit` → `demerzel.collector` [sync, solid, normal]: requests status
- `demerzel.collector` → `demerzel.eventLog` [data-flow, dashed, crow]: reads events
- `demerzel.cockpit` → `demerzel.taskQueue` [async, dotted, open]: enqueues a run
- `demerzel.collector` → `assistant` [async, dotted, open]: asks for a summary

## Legend

- Container (web app) (shape browser, kind container)
- Person - human actor (shape person, kind person)
- Queue (pipe) (shape queue, kind queue)
- Container (shape rectangle, kind container)
- External system (dashed outline) (shape rectangle, kind external-system)
- System boundary (dashed group) (shape rectangle, dashed group, fill opacity 15%)
- Datastore (cylinder) (shape storage, kind datastore)

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).

# Example components - Cockpit

Placeholder component view showing a container boundary nested inside a system boundary.

## Elements

- `operator` (person, shape person): Operator. Example human operator. Placeholder, not a real person.
- `demerzel` (system, shape rectangle): Demerzel. Example system of interest for the architecture-systems pilot. Parent boundary: dashed, fill opacity 15%.
- `demerzel.cockpit` (container, shape rectangle): Cockpit. Example monitoring interface container. Parent boundary: dashed, fill opacity 15%.
- `demerzel.cockpit.statusBoard` (component, shape component): Status board. Example component that renders agent state.
- `demerzel.collector` (container, shape rectangle): Collector. Example telemetry collector container.
- `demerzel.taskQueue` (queue, shape queue): Task queue. Example queue of work items.
- `demerzel.cockpit.runControls` (component, shape component): Run controls. Example component that dispatches operator actions.

## Relationships

- `demerzel.cockpit.statusBoard` → `demerzel.cockpit.runControls` [sync, solid, normal]: triggers action
- `operator` → `demerzel.cockpit` [sync, solid, normal]: opens the cockpit
- `demerzel.cockpit` → `demerzel.collector` [sync, solid, normal]: requests status
- `demerzel.cockpit` → `demerzel.taskQueue` [async, dotted, open]: enqueues a run

## Legend

- Component (shape component, kind component)
- Person - human actor (shape person, kind person)
- Queue (pipe) (shape queue, kind queue)
- Container (shape rectangle, kind container)
- Container boundary (Cockpit) (shape rectangle, dashed group, fill opacity 15%)
- System boundary (dashed group) (shape rectangle, dashed group, fill opacity 15%)

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).

# UC-DMZ-01 Example: operator reads status

Placeholder use case. Numbered steps exist only to demonstrate the text alternative.

## Elements

- `operator` (person, shape person): Operator. Example human operator. Placeholder, not a real person.
- `demerzel.cockpit` (container, shape browser): Cockpit. Example monitoring interface container.
- `demerzel.collector` (container, shape rectangle): Collector. Example telemetry collector container.
- `demerzel.eventLog` (datastore, shape storage): Event log. Example datastore of telemetry events.

## Numbered steps

1. `operator` → `demerzel.cockpit` [sync, solid, normal]: opens the cockpit
2. `demerzel.cockpit` → `demerzel.collector` [sync, solid, normal]: requests current status
3. `demerzel.collector` → `demerzel.eventLog` [data-flow, dashed, crow]: reads latest events
4. `demerzel.collector` → `demerzel.cockpit` [sync, solid, normal]: returns status

## Legend

- Container (web app) (shape browser, kind container)
- Person - human actor (shape person, kind person)
- Container (shape rectangle, kind container)
- Datastore (cylinder) (shape storage, kind datastore)

## Relationship key

- `────▶` Synchronous call (solid, filled arrow).
- `····▷` Asynchronous message (dotted, open arrow).
- `----<` Data flow (dashed, crow arrow).
