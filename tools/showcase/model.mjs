/** Pure derivations from a LikeC4 1.61.1 JSON export.
 * Every number and list the showcase prints about a product comes from here,
 * so templates never carry model facts as literals.
 */

const UC_TITLE = /^(UC-[A-Z]+-\d+)\s+-\s+(.+)$/;

export function txt(value) {
  if (value == null) return '';
  if (typeof value === 'object') return value.txt ?? value.md ?? value.text ?? '';
  return String(value);
}

/** Accept the CLI's single-project object or a multi-project array. */
export function selectProject(data, projectId) {
  const models = Array.isArray(data) ? data : [data];
  const model = projectId ? models.find(item => item.projectId === projectId) : models[0];
  if (!model) throw new Error(`LikeC4 export has no project ${projectId}`);
  if (!model.elements || !model.views) throw new Error('LikeC4 export has no elements or views');
  return model;
}

export function elementsOfKind(model, kind) {
  return Object.values(model.elements).filter(element => element.kind === kind);
}

export function parentId(id) {
  const index = id.lastIndexOf('.');
  return index === -1 ? null : id.slice(0, index);
}

/** The steps of a dynamic view in `view.flow` order, each resolved through the
 * view's edges by id. Edges that are not in the flow are not steps. */
export function flowSteps(view) {
  if (!Array.isArray(view.flow) || !view.flow.length) {
    throw new Error(`Dynamic view ${view.id} has no flow`);
  }
  const edges = new Map((view.edges ?? []).map(edge => [edge.id, edge]));
  return view.flow.map((id, index) => {
    if (typeof id !== 'string') {
      throw new Error(`Dynamic view ${view.id}: flow entry ${index + 1} is not a step id (nested flows are not supported)`);
    }
    const edge = edges.get(id);
    if (!edge) throw new Error(`Dynamic view ${view.id}: flow step ${id} has no edge`);
    return edge;
  });
}

/** Dynamic views whose title carries a stable UC id, in UC id order. */
export function useCases(model) {
  const dynamic = Object.values(model.views).filter(view => view._type === 'dynamic');
  const cases = dynamic.map(view => {
    const match = UC_TITLE.exec(view.title ?? '');
    if (!match) throw new Error(`Dynamic view ${view.id} has no "UC-XXX-nn - title" title`);
    const steps = flowSteps(view);
    return {
      ucId: match[1],
      name: match[2],
      title: view.title,
      viewId: view.id,
      description: txt(view.description),
      steps,
      typedSteps: steps.filter(step => step.kind).length,
      untypedSteps: steps.filter(step => !step.kind).length,
      nodes: view.nodes ?? [],
    };
  });
  const ids = new Set();
  for (const item of cases) {
    if (ids.has(item.ucId)) throw new Error(`Duplicate use case id ${item.ucId}`);
    ids.add(item.ucId);
  }
  return cases.sort((a, b) => a.ucId.localeCompare(b.ucId, 'en', { numeric: true }));
}

/** Components grouped by their parent container, in model order. */
export function componentGroups(model) {
  const groups = [];
  for (const container of elementsOfKind(model, 'container')) {
    const components = elementsOfKind(model, 'component').filter(item => parentId(item.id) === container.id);
    if (components.length) groups.push({ container, components });
  }
  return groups;
}

export function deriveFacts(model) {
  const people = elementsOfKind(model, 'person');
  const containers = elementsOfKind(model, 'container');
  const datastores = elementsOfKind(model, 'datastore');
  const externals = elementsOfKind(model, 'external-system');
  const cases = useCases(model);
  const names = items => items.map(item => item.title).join(', ');
  const facts = [
    { key: 'actors', value: people.length, label: `actors: ${names(people)}` },
    { key: 'containers', value: containers.length, label: `containers: ${names(containers)}` },
    { key: 'datastores', value: datastores.length, label: `datastores: ${names(datastores)}` },
    { key: 'externals', value: externals.length, label: `external systems: ${names(externals)}` },
  ];
  for (const { container, components } of componentGroups(model)) {
    facts.push({ key: `components:${container.id}`, value: components.length,
      label: `${container.title} components` });
  }
  if (cases.length) {
    facts.push({ key: 'useCases', value: cases.length,
      label: `use cases, ${cases[0].ucId} to ${cases.at(-1).ucId}` });
    facts.push({ key: 'typedSteps', value: cases.reduce((sum, item) => sum + item.typedSteps, 0),
      label: 'typed dynamic steps in the model' });
  }
  return facts;
}

export function factValue(facts, key) {
  const fact = facts.find(item => item.key === key);
  if (!fact) throw new Error(`No fact ${key}`);
  return fact.value;
}

/** Layers: each container of the system (with its components), then datastores
 * and external systems. `sources` maps element id to {source, responsibility}. */
export function deriveLayers(model, sources = new Map()) {
  const withSource = element => ({
    id: element.id,
    title: element.title,
    technology: txt(element.technology),
    description: txt(element.description),
    source: sources.get(element.id)?.source ?? '',
    responsibility: sources.get(element.id)?.responsibility ?? '',
  });
  const layers = elementsOfKind(model, 'container').map(container => ({
    kind: 'container',
    ...withSource(container),
    parts: elementsOfKind(model, 'component')
      .filter(item => parentId(item.id) === container.id).map(withSource),
  }));
  const datastores = elementsOfKind(model, 'datastore');
  if (datastores.length) {
    layers.push({ kind: 'datastore', id: 'datastores', title: 'Local files', technology: '',
      description: 'Datastores in the model', parts: datastores.map(withSource) });
  }
  const externals = elementsOfKind(model, 'external-system');
  if (externals.length) {
    layers.push({ kind: 'external-system', id: 'externals', title: 'External systems', technology: '',
      description: 'Outside the system boundary, dashed outline in every view', parts: externals.map(withSource) });
  }
  return layers;
}

const STORY_ROWS = [
  { kind: 'person', label: 'Actors' },
  { kind: 'container', label: 'Containers' },
  { kind: 'component', label: 'Components' },
  { kind: 'datastore', label: 'Datastores' },
  { kind: 'external-system', label: 'External systems' },
];

/** D1 derivation: one activity column per UC dynamic view, in UC id order.
 * Rows list the model elements that take part, by kind, then the typed step count.
 * Rows that are empty in every column are dropped. */
export function deriveStoryMap(model) {
  const cases = useCases(model);
  const columns = cases.map(item => ({ ucId: item.ucId, name: item.name, viewId: item.viewId }));
  const rows = [];
  for (const row of STORY_ROWS) {
    const cells = cases.map(item => item.nodes
      .filter(node => (node.kind ?? model.elements[node.modelRef]?.kind) === row.kind)
      .map(node => node.title));
    if (cells.some(cell => cell.length)) rows.push({ label: row.label, kind: row.kind, cells });
  }
  rows.push({ label: 'Typed steps', kind: 'steps', cells: cases.map(item => [String(item.typedSteps)]) });
  return { columns, rows };
}
