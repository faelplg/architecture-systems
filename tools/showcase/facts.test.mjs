/** Facts on the map are derived from the LikeC4 JSON, never typed into templates. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { deriveFacts, deriveLayers, deriveStoryMap, factValue, flowSteps, selectProject, useCases } from './model.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const exportPath = join(root, '.generated/showcase/demerzel.json');

function element(id, kind, title = id) {
  return { id, kind, title };
}

function step(index, source, target, kind) {
  return { id: `step-${index}`, source, target, label: `step ${index}`, ...(kind ? { kind } : {}) };
}

// A synthetic model with counts that differ from Demerzel's on every axis.
const fixture = {
  projectId: 'fixture',
  elements: Object.fromEntries([
    element('a1', 'person'), element('a2', 'person'), element('a3', 'person'),
    element('sys', 'system'),
    element('sys.api', 'container', 'API'), element('sys.web', 'container', 'Web'),
    element('sys.api.c1', 'component'), element('sys.api.c2', 'component'),
    element('sys.db', 'datastore'),
    element('ext', 'external-system'),
  ].map(item => [item.id, item])),
  views: {
    uc_x_02: { id: 'uc_x_02', _type: 'dynamic', title: 'UC-X-02 - second', nodes: [{ id: 'a1', kind: 'person', title: 'a1' }],
      flow: ['step-1', 'step-2'], edges: [step(1, 'a1', 'sys.api', 'sync'), step(2, 'sys.api', 'a1')] },
    uc_x_01: { id: 'uc_x_01', _type: 'dynamic', title: 'UC-X-01 - first', nodes: [{ id: 'sys.api', kind: 'container', title: 'API' }],
      flow: ['step-1', 'step-2', 'step-3'],
      edges: [step(1, 'a1', 'sys.api', 'sync'), step(2, 'sys.api', 'sys.db', 'data-flow'), step(3, 'sys.api', 'a1', 'sync')] },
    index: { id: 'index', _type: 'element', title: 'Context', nodes: [], edges: [] },
  },
};

test('facts are counted from the model, not fixed', () => {
  const facts = deriveFacts(selectProject(fixture, 'fixture'));
  assert.equal(factValue(facts, 'actors'), 3);
  assert.equal(factValue(facts, 'containers'), 2);
  assert.equal(factValue(facts, 'datastores'), 1);
  assert.equal(factValue(facts, 'externals'), 1);
  assert.equal(factValue(facts, 'components:sys.api'), 2);
  assert.equal(factValue(facts, 'useCases'), 2);
  assert.equal(factValue(facts, 'typedSteps'), 4, 'untyped steps are not counted as typed');
});

test('use cases and story-map columns follow UC id order, not view order', () => {
  const model = selectProject(fixture, 'fixture');
  assert.deepEqual(useCases(model).map(item => item.ucId), ['UC-X-01', 'UC-X-02']);
  const story = deriveStoryMap(model);
  assert.deepEqual(story.columns.map(column => column.name), ['first', 'second']);
  assert.deepEqual(story.rows.at(-1), { label: 'Typed steps', kind: 'steps', cells: [['3'], ['1']] });
  assert.deepEqual(story.rows.map(row => row.label), ['Actors', 'Containers', 'Typed steps']);
});

test('steps follow view.flow, not edge order, and non-flow edges are not steps', () => {
  const view = {
    id: 'uc_y_01', _type: 'dynamic', title: 'UC-Y-01 - flow order', nodes: [],
    flow: ['step-2', 'step-1', 'step-3'],
    // Edges listed out of flow order, plus an edge that is not in the flow.
    edges: [step(3, 'b', 'a', 'data-flow'), step(1, 'a', 'b', 'sync'), step(9, 'a', 'c', 'async'), step(2, 'a', 'b', 'sync')],
  };
  assert.deepEqual(flowSteps(view).map(item => item.id), ['step-2', 'step-1', 'step-3']);
  const [uc] = useCases({ elements: {}, views: { [view.id]: view } });
  assert.equal(uc.typedSteps, 3, 'the non-flow edge is not counted');
  assert.deepEqual(uc.steps.map(item => item.label), ['step 2', 'step 1', 'step 3']);
});

test('a flow id without an edge, or a view without a flow, fails', () => {
  const view = { id: 'v', flow: ['step-1', 'step-7'], edges: [step(1, 'a', 'b', 'sync')] };
  assert.throws(() => flowSteps(view), /flow step step-7 has no edge/);
  assert.throws(() => flowSteps({ id: 'v', edges: [] }), /has no flow/);
});

test('a dynamic view without a UC id fails instead of being skipped', () => {
  const broken = structuredClone(fixture);
  broken.views.uc_x_01.title = 'first';
  assert.throws(() => useCases(selectProject(broken, 'fixture')), /UC-XXX-nn/);
});

test('layers list containers with their components, then datastores and externals', () => {
  const layers = deriveLayers(selectProject(fixture, 'fixture'));
  assert.deepEqual(layers.map(layer => layer.title), ['API', 'Web', 'Local files', 'External systems']);
  assert.equal(layers[0].parts.length, 2);
});

test('templates carry no Demerzel fact literals', () => {
  const source = readFileSync(join(root, 'tools/showcase/build.mjs'), 'utf8');
  for (const literal of ['74', 'typedSteps: 74', '>74<', '>9<']) {
    assert.ok(!source.includes(literal), `build.mjs contains the literal ${literal}`);
  }
});

test('the pinned Demerzel export yields the measured facts', { skip: !existsSync(exportPath) && 'run bun run build first' }, () => {
  const model = selectProject(JSON.parse(readFileSync(exportPath, 'utf8')), 'demerzel-current');
  const facts = deriveFacts(model);
  assert.deepEqual(
    ['actors', 'containers', 'datastores', 'externals', 'components:demerzel.core', 'useCases', 'typedSteps']
      .map(key => factValue(facts, key)),
    [2, 4, 2, 5, 9, 6, 74],
  );
  // The page prints exactly these derived values.
  const page = readFileSync(join(root, 'site/demerzel/index.html'), 'utf8');
  for (const fact of facts) assert.ok(page.includes(`<dd>${fact.value}</dd>`), `map page shows ${fact.key}`);
});
