"""Fixture tests for tools/target-diff.py: classification, edge status and view checks."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('target_diff', ROOT / 'tools/target-diff.py')
TD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TD)
WORDS = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())['diff']


def el(eid, kind='container', title=None, tags=None, metadata=None, description=None):
    item = {'id': eid, 'kind': kind, 'title': title or eid, 'style': {'shape': 'rectangle'}}
    if description is not None:
        item['description'] = {'txt': description}
    if tags:
        item['tags'] = tags
    if metadata:
        item['metadata'] = metadata
    return item


def rel(rid, source, target, title, kind='sync', tags=None, metadata=None):
    item = {'id': rid, 'source': {'model': source}, 'target': {'model': target}, 'kind': kind, 'title': title}
    if tags:
        item['tags'] = tags
    if metadata:
        item['metadata'] = metadata
    return item


def model(elements, relations, views=()):
    return {'elements': {e['id']: e for e in elements}, 'relations': {r['id']: r for r in relations},
            'views': {v['id']: v for v in views}}


def node(eid, title=None, description=None):
    item = {'id': eid, 'modelRef': eid, 'title': title or eid}
    if description is not None:
        item['description'] = {'txt': description}
    return item


def edge(source, target, label, relations):
    return {'id': f'{source}-{target}', 'source': source, 'target': target, 'label': label, 'relations': relations}


def view(vid, nodes, edges=()):
    return {'id': vid, 'nodes': list(nodes), 'edges': list(edges)}


CHANGED = {'field': 'description', 'was': 'old text', 'becomes': 'new text', 'change': 'old → new'}
REL_CHANGED = {'field': 'title', 'was': 'reads', 'becomes': 'reads and writes', 'change': 'reads → reads and writes'}


def base():
    """Current model: system s with containers a and b, person p."""
    elements = [el('p', 'person'), el('s', 'system'), el('s.a'), el('s.b', 'datastore', description='old text')]
    relations = [rel('r1', 'p', 's.a', 'uses'), rel('r2', 's.a', 's.b', 'reads', kind='data-flow')]
    return elements, relations


def pair(mutate=None):
    elements, relations = base()
    current = model(copy.deepcopy(elements), copy.deepcopy(relations))
    target = model(elements, relations)
    if mutate:
        mutate(target)
    return current, target


def problems_of(current, target):
    return TD.classify(current, target)[1]


class ClassificationTests(unittest.TestCase):
    def test_new_changed_and_removed_items_are_classified_with_shared_identifiers(self):
        def mutate(target):
            target['elements']['s.c'] = el('s.c', tags=['new', 'adr-0002'])
            target['relations']['r3'] = rel('r3', 's.c', 's.a', 'calls', tags=['new', 'adr-0002'])
            target['elements']['s.b'].update(tags=['changed', 'adr-0003'], metadata=dict(CHANGED))
            target['relations']['r2'].update(tags=['changed', 'adr-0003'], metadata=dict(REL_CHANGED))
            target['relations']['r1']['tags'] = ['removed', 'adr-0004']
        items, problems = TD.classify(*pair(mutate))
        self.assertEqual(problems, [])
        found = {(i['id'], i['status'], i['adr'], i['change']) for i in items}
        self.assertEqual(found, {
            ('s.c', 'new', 'ADR-0002', 'absent → present'),
            ('`s.c` → `s.a` (sync)', 'new', 'ADR-0002', 'absent → present'),
            ('s.b', 'changed', 'ADR-0003', 'old → new'),
            ('`s.a` → `s.b` (data-flow)', 'changed', 'ADR-0003', 'reads → reads and writes'),
            ('`p` → `s.a` (sync)', 'removed', 'ADR-0004', 'present → absent'),
        })

    def test_untagged_new_items_fail(self):
        def mutate(target):
            target['elements']['s.c'] = el('s.c')
            target['relations']['r3'] = rel('r3', 'p', 's.b', 'reads')
        problems = problems_of(*pair(mutate))
        self.assertTrue(any('element s.c is not in current' in p for p in problems), problems)
        self.assertTrue(any('`p` → `s.b` (sync)' in p and 'tag it new' in p for p in problems), problems)

    def test_status_tag_on_an_identical_item_fails(self):
        def mutate(target):
            target['elements']['s.a']['tags'] = ['new', 'adr-0002']
            target['relations']['r1']['tags'] = ['new', 'adr-0002']
            target['elements']['p'].update(tags=['changed', 'adr-0002'],
                                           metadata={'field': 'title', 'was': 'p', 'becomes': 'p', 'change': 'p → p'})
        problems = problems_of(*pair(mutate))
        self.assertTrue(any('s.a is tagged new but exists' in p for p in problems), problems)
        self.assertTrue(any('(sync) is tagged new but exists' in p for p in problems), problems)
        self.assertTrue(any('becomes does not differ from was' in p for p in problems), problems)

    def test_changed_metadata_must_match_the_current_value(self):
        def mutate(target):
            target['elements']['s.b'].update(tags=['changed', 'adr-0003'],
                                             metadata=dict(CHANGED, was='something else'))
            target['relations']['r2'].update(tags=['changed', 'adr-0003'],
                                             metadata=dict(REL_CHANGED, change='reads -> reads and writes'))
            target['relations']['r1'].update(tags=['changed', 'adr-0003'], metadata={'field': 'title'})
        problems = problems_of(*pair(mutate))
        self.assertTrue(any("differs from the current description 'old text'" in p for p in problems), problems)
        self.assertTrue(any('U+2192' in p for p in problems), problems)
        self.assertTrue(any('lacks metadata was, becomes, change' in p for p in problems), problems)

    def test_change_text_needs_words_on_both_sides_of_the_arrow(self):
        for change, reason in (('→', 'non-empty was part'), (' → new', 'non-empty was part'),
                               ('old →  ', 'non-empty was part'), ('- → .', 'non-empty was part'),
                               ('old → new → newer', 'exactly one'), ('same → same', 'same text'),
                               ('old -> new', 'exactly one')):
            with self.subTest(change=change):
                def mutate(target):
                    target['elements']['s.b'].update(tags=['changed', 'adr-0003'],
                                                     metadata=dict(CHANGED, change=change))
                problems = problems_of(*pair(mutate))
                self.assertTrue(any('change text' in p and reason in p for p in problems), problems)

    def test_changed_needs_a_real_difference_from_the_current_value(self):
        def mutate(target):
            target['elements']['s.b'].update(
                tags=['changed', 'adr-0003'],
                metadata={'field': 'description', 'was': 'old text', 'becomes': ' old   text ', 'change': 'a → b'})
        problems = problems_of(*pair(mutate))
        self.assertTrue(any('becomes does not differ from was' in p for p in problems), problems)
        self.assertTrue(any('becomes equals the current description' in p for p in problems), problems)

    def test_model_level_difference_without_a_mark_fails(self):
        def mutate(target):
            target['elements']['s.a']['title'] = 'Renamed'
            del target['elements']['p']
            target['relations']['r1']['title'] = 'uses a lot'
        problems = problems_of(*pair(mutate))
        self.assertTrue(any('s.a title differs from current' in p for p in problems), problems)
        self.assertTrue(any('element p exists in current but not in target' in p for p in problems), problems)
        self.assertTrue(any("'uses' exists in current but not in target" in p for p in problems), problems)

    def test_each_mark_needs_exactly_one_status_and_one_adr(self):
        def mutate(target):
            target['elements']['s.c'] = el('s.c', tags=['new', 'adr-0002', 'adr-0003'])
            target['elements']['s.d'] = el('s.d', tags=['new'])
            target['elements']['s.a']['tags'] = ['adr-0002']
            target['elements']['s.e'] = el('s.e', tags=['new', 'changed', 'adr-0002'])
        problems = problems_of(*pair(mutate))
        self.assertTrue(any('s.c is new but has 2 ADR tags' in p for p in problems), problems)
        self.assertTrue(any('s.d is new but has 0 ADR tags' in p for p in problems), problems)
        self.assertTrue(any('s.a has ADR tag' in p and 'no status tag' in p for p in problems), problems)
        self.assertTrue(any('s.e has more than one status tag' in p for p in problems), problems)

    def test_adr_ids_resolve_by_filename_only(self):
        items = [{'id': 's.c', 'adr': 'ADR-0002'}, {'id': 's.d', 'adr': 'ADR-0009'}]
        with tempfile.TemporaryDirectory() as tmp:
            adr = Path(tmp)
            (adr / 'adr-0002-dashboard.md').write_text('# ADR-0002\n')
            (adr / 'adr-0003-records.md').write_text('Mentions ADR-0009 in text only.\n')
            problems = TD.check_adr_files(items, adr)
        self.assertEqual(items[0]['adrFile'], 'adr/adr-0002-dashboard.md')
        self.assertEqual(len(problems), 1)
        self.assertIn('ADR-0009 needs exactly one file adr/adr-0009-*.md', problems[0])


class EdgeStatusTests(unittest.TestCase):
    def setUp(self):
        self.model = TD.Model(model(
            [el('p', 'person'), el('s', 'system'), el('s.a'), el('s.a.x', 'component'), el('s.b')],
            [rel('direct', 's.a', 's.b', 'reads', tags=['changed', 'adr-0003'], metadata=dict(REL_CHANGED)),
             rel('child', 's.a.x', 's.b', 'reads rows'),
             rel('n1', 'p', 's.a', 'records', tags=['new', 'adr-0003']),
             rel('n2', 'p', 's.b', 'watches', tags=['new', 'adr-0002']),
             rel('u1', 'p', 's.a.x', 'invokes')]))

    def test_direct_relation_decides_over_rolled_up_children(self):
        status, shown, problem = TD.edge_status(edge('s.a', 's.b', '', ['direct', 'child']), self.model)
        self.assertEqual((status, shown, problem), ('changed', ['direct'], None))

    def test_uniform_pure_roll_up_takes_the_shared_status(self):
        status, shown, problem = TD.edge_status(edge('p', 's', '', ['n1', 'n2']), self.model)
        self.assertEqual((status, sorted(shown), problem), ('new', ['n1', 'n2'], None))

    def test_mixed_pure_roll_up_fails_with_a_hint(self):
        status, _, problem = TD.edge_status(edge('p', 's', '[...]', ['n1', 'u1']), self.model)
        self.assertIsNone(status)
        self.assertIn('mixes statuses', problem)
        self.assertIn('exclude the lower-level relation', problem)


class ViewCheckTests(unittest.TestCase):
    def models(self, views, current_views=()):
        elements, relations = base()
        current = model(copy.deepcopy(elements), copy.deepcopy(relations), current_views)
        elements.append(el('s.c', tags=['new', 'adr-0002']))
        relations.append(rel('r3', 's.c', 's.a', 'calls', tags=['new', 'adr-0002']))
        for e in elements:
            if e['id'] == 's.b':
                e.update(tags=['changed', 'adr-0003'], metadata=dict(CHANGED))
        for r in relations:
            if r['id'] == 'r2':
                r.update(tags=['changed', 'adr-0003'], metadata=dict(REL_CHANGED))
            if r['id'] == 'r1':
                r['tags'] = ['removed', 'adr-0004']
        return current, model(elements, relations, views)

    def good_views(self):
        return [
            view('target_x', [node('s.a'), node('s.b', description='new text'), node('s.c')],
                 [edge('s.c', 's.a', 'Proposed: calls', ['r3']),
                  edge('s.a', 's.b', 'reads and writes', ['r2'])]),
            view('diff_x', [node('p'), node('s.a'), node('s.b', description='old → new'), node('s.c')],
                 [edge('s.c', 's.a', 'New · ADR-0002: calls', ['r3']),
                  edge('s.a', 's.b', 'Changed · ADR-0003: reads → reads and writes', ['r2']),
                  edge('p', 's.a', 'Removed · ADR-0004: uses', ['r1'])]),
        ]

    def test_consistent_views_pass(self):
        self.assertEqual(TD.check_views(*self.models(self.good_views()), WORDS), [])

    def test_changed_items_must_project_becomes_in_target_views(self):
        views = self.good_views()
        views[0]['nodes'][1]['description'] = {'txt': 'old text'}
        views[0]['edges'][1]['label'] = 'reads'
        problems = TD.check_views(*self.models(views), WORDS)
        self.assertTrue(any("changed element s.b shows description 'old text'" in p
                            and "becomes value 'new text'" in p for p in problems), problems)
        self.assertTrue(any("target_x: edge s.a -> s.b label 'reads', expected 'reads and writes'" in p
                            for p in problems), problems)
        views[0]['nodes'][1].pop('description')
        problems = TD.check_views(*self.models(views), WORDS)
        self.assertTrue(any('changed element s.b shows description None' in p for p in problems), problems)

    def test_marked_items_need_both_a_target_and_a_diff_view(self):
        current, target = self.models(self.good_views())
        target['views']['target_x']['nodes'] = [n for n in target['views']['target_x']['nodes'] if n['id'] != 's.b']
        target['views']['target_x']['edges'] = []
        items, _ = TD.classify(current, target)
        problems = TD.attach_views(items, target)
        self.assertTrue(any(p.startswith('s.b ') and 'no target_* view' in p for p in problems), problems)
        self.assertTrue(any('`s.c` → `s.a` (sync)' in p and 'no target_* view' in p for p in problems), problems)
        self.assertFalse(any('`p` → `s.a` (sync)' in p for p in problems), problems)

    def shape_or_kind_models(self, metadata, target_shape):
        """s.b marked Changed on a non-text field; the target view shows target_shape."""
        current, target = self.models(self.good_views())
        target['elements']['s.b']['metadata'] = metadata
        views = self.good_views()
        views[0]['nodes'][1].update(shape=target_shape, description={'txt': 'old text'})
        views[1]['nodes'][2]['description'] = {'txt': metadata['change']}
        target['views'] = {v['id']: v for v in views}
        return current, target

    def test_changed_kind_is_rejected_because_no_view_can_show_it(self):
        # Critic round 2 counterexample: datastore -> queue with an unchanged target.
        meta = {'field': 'kind', 'was': 'datastore', 'becomes': 'queue', 'change': 'datastore → queue'}
        current, target = self.shape_or_kind_models(meta, 'rectangle')
        problems = TD.classify(current, target)[1]
        self.assertTrue(any("element s.b changed field 'kind' is not one of" in p
                            and 'a target view cannot show any other field' in p for p in problems), problems)

    def test_changed_shape_must_be_projected_in_target_views(self):
        # Critic round 2 counterexample: rectangle -> cylinder with an unchanged target view.
        meta = {'field': 'shape', 'was': 'rectangle', 'becomes': 'cylinder', 'change': 'rectangle → cylinder'}
        current, target = self.shape_or_kind_models(meta, 'rectangle')
        self.assertEqual(TD.classify(current, target)[1], [])
        problems = TD.check_views(current, target, WORDS)
        self.assertTrue(any("target_x: changed element s.b shows shape 'rectangle'" in p
                            and "becomes value 'cylinder'" in p for p in problems), problems)
        # Projected through a view style, the same declaration passes.
        current, target = self.shape_or_kind_models(meta, 'cylinder')
        self.assertEqual([p for p in TD.check_views(current, target, WORDS) if 's.b' in p], [])

    def test_wrong_or_missing_prefixes_fail(self):
        views = self.good_views()
        views[0]['edges'][0]['label'] = 'calls'
        views[1]['edges'][1]['label'] = 'Changed · ADR-0003: reads and writes'
        views[1]['edges'][2]['label'] = 'uses'
        problems = TD.check_views(*self.models(views), WORDS)
        self.assertTrue(any("target_x: edge s.c -> s.a label 'calls', expected 'Proposed: calls'" in p for p in problems), problems)
        self.assertTrue(any('diff_x: edge s.a -> s.b' in p for p in problems), problems)
        self.assertTrue(any("expected 'Removed · ADR-0004: uses'" in p for p in problems), problems)

    def test_unmarked_items_take_no_prefix_or_override(self):
        views = self.good_views()
        views[1]['nodes'].append(node('s', 'Renamed system'))
        views[1]['edges'].append(edge('s.a', 's.c', 'New · ADR-0002: imaginary', ['missing']))
        current, target = self.models(views)
        target['relations']['r4'] = rel('r4', 's.a', 's.c', 'pings')
        views[1]['edges'][-1]['relations'] = ['r4']
        problems = TD.check_views(current, target, WORDS)
        self.assertTrue(any("node s title 'Renamed system' differs" in p for p in problems), problems)
        self.assertTrue(any('unmarked edge s.a -> s.c has a status prefix' in p for p in problems), problems)

    def test_changed_node_in_a_diff_view_needs_its_change_line(self):
        views = self.good_views()
        views[1]['nodes'][2]['description'] = {'txt': 'old text'}
        problems = TD.check_views(*self.models(views), WORDS)
        self.assertTrue(any('changed element s.b lacks its change line' in p for p in problems), problems)

    def test_removed_items_never_appear_in_target_views(self):
        views = self.good_views()
        views[0]['nodes'].append(node('p'))
        views[0]['edges'].append(edge('p', 's.a', 'uses', ['r1']))
        current, target = self.models(views)
        target['elements']['p']['tags'] = ['removed', 'adr-0004']
        problems = TD.check_views(current, target, WORDS)
        self.assertTrue(any('removed element p must not appear in a target view' in p for p in problems), problems)
        self.assertTrue(any('removed relation p -> s.a must not appear' in p for p in problems), problems)

    def test_overrides_inherited_from_current_views_are_allowed(self):
        inherited = view('index', [node('p'), node('s')], [edge('p', 's', 'uses the system', ['r1'])])
        views = self.good_views()
        views[0]['nodes'].append(node('p'))
        views[0]['edges'].append(edge('p', 's', 'uses the system', ['r1x']))
        current, target = self.models(views, [inherited])
        target['relations']['r1x'] = rel('r1x', 'p', 's.b', 'stores')
        problems = TD.check_views(current, target, WORDS)
        self.assertEqual(problems, [])
        problems = TD.check_views(self.models(views)[0], target, WORDS)
        self.assertTrue(any('nor an override inherited' in p for p in problems), problems)

    def test_mixed_roll_up_in_a_published_view_fails(self):
        views = self.good_views()
        views[1]['edges'].append(edge('s.c', 's', '[...]', ['r3', 'r2']))
        problems = TD.check_views(*self.models(views), WORDS)
        self.assertTrue(any('mixes statuses' in p for p in problems), problems)

    def test_both_kinds_of_published_view_are_required(self):
        problems = TD.check_views(*self.models(self.good_views()[:1]), WORDS)
        self.assertIn('no diff_* view is published', problems)


class ProposalMutationTests(unittest.TestCase):
    """End to end on a copy of the real proposal: a reverted target view must fail."""

    def test_reverting_a_changed_description_in_the_target_view_fails(self):
        import shutil
        source = ROOT / 'proposals/demerzel-target'
        with tempfile.TemporaryDirectory() as tmp:
            proposal = Path(tmp) / 'demerzel-target'
            shutil.copytree(source, proposal, symlinks=False)
            views = proposal / 'model/views.c4'
            text = views.read_text()
            start = text.index('view target_containers {')
            head, tail = text[:start], text[start:]
            becomes = ('Return reports live in task worktrees. Task records also hold verdicts against the '
                       "collected digest and harness-reported usage.'")
            self.assertIn(becomes, tail)
            views.write_text(head + tail.replace(becomes, "Return reports live in task worktrees.'", 1))
            problems = TD.check_all(proposal)
        self.assertTrue(any('target_containers: changed element demerzel.registryStore shows description' in p
                            for p in problems), problems)


class TextAlternativeTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('text_alt', ROOT / 'tools/text-alternative-from-json.py')
        self.text = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.text)
        self.theme = json.loads((ROOT / 'themes/demerzel/theme-map.json').read_text())
        current, self.target = ViewCheckTests().models(ViewCheckTests().good_views())
        for vid, v in self.target['views'].items():
            v['title'] = vid
            v['notation'] = {'nodes': []}
            for n in v['nodes']:
                n.update(kind='container', shape='rectangle')

    def render(self, vid, adr_dir=None, out_dir=None, with_model=True):
        view = self.target['views'][vid]
        if not with_model:
            return self.text.view_text(view, self.theme)
        return self.text.view_text(view, self.theme, self.target, adr_dir, out_dir)

    def test_diff_section_lists_new_removed_changed_with_adr_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            adr = Path(tmp) / 'adr'
            adr.mkdir()
            for number in ('0002', '0003', '0004'):
                (adr / f'adr-{number}-x.md').write_text('# ADR\n')
            out = Path(tmp) / 'generated'
            text = self.render('diff_x', adr, out)
        section = text.split('## Diff\n\n')[1].split('\n\n')[0].splitlines()
        self.assertEqual(section, [
            '- New: `s.c` (container) - s.c. [ADR-0002](../adr/adr-0002-x.md)',
            '- New: `s.c` → `s.a` (sync) - calls. [ADR-0002](../adr/adr-0002-x.md)',
            '- Removed: `p` → `s.a` (sync) - uses. [ADR-0004](../adr/adr-0004-x.md)',
            '- Changed: `s.a` → `s.b` (data-flow) - reads → reads and writes. [ADR-0003](../adr/adr-0003-x.md)',
            '- Changed: `s.b` (datastore) - old → new. [ADR-0003](../adr/adr-0003-x.md)',
        ])
        self.assertIn('### Proposal marks', text)
        self.assertIn(self.theme['diff']['notation']['removed'], text)

    def test_proposed_section_lists_new_items_only(self):
        text = self.render('target_x')
        section = text.split('## Proposed\n\n')[1].split('\n\n')[0].splitlines()
        self.assertEqual(section, ['- Proposed: `s.c` (container) - s.c. ADR-0002',
                                   '- Proposed: `s.c` → `s.a` (sync) - calls. ADR-0002'])
        self.assertNotIn(self.theme['diff']['notation']['removed'], text)

    def test_without_proposal_options_output_has_no_proposal_blocks(self):
        text = self.render('diff_x', with_model=False)
        for marker in ('## Diff', '## Proposed', '### Proposal marks'):
            self.assertNotIn(marker, text)


class VendorBaselineTests(unittest.TestCase):
    def test_offline_check_fails_when_the_vendored_copy_changes(self):
        spec = importlib.util.spec_from_file_location('vendor_baseline', ROOT / 'tools/vendor-baseline.py')
        vendor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vendor)
        source = ROOT / 'proposals/demerzel-target'
        with tempfile.TemporaryDirectory() as tmp:
            proposal = Path(tmp)
            baseline = json.loads((source / 'baseline.json').read_text())
            (proposal / 'baseline.json').write_text(json.dumps(baseline))
            vendored = proposal / baseline['vendoredPath']
            vendored.parent.mkdir(parents=True)
            vendored.write_bytes((source / baseline['vendoredPath']).read_bytes())
            self.assertEqual(vendor.check(proposal, None), [])
            vendored.write_bytes(vendored.read_bytes().replace(b"'Owner'", b"'Owners'"))
            problems = vendor.check(proposal, None)
            self.assertEqual(len(problems), 1)
            self.assertIn('must stay byte-identical', problems[0])


class ColourTests(unittest.TestCase):
    def test_only_the_theme_boundary_colour_is_allowed(self):
        sources = {
            'ok.c4': "model { x = container { #new #adr-0002 } }\nviews { view v { style s { color boundary } } }\n// color red in a comment",
            'property.c4': "views { view v { style s { color red } } }",
            'literal.c4': "specification { color accent #FF0000 }",
        }
        problems = TD.check_colours(sources)
        self.assertFalse(any(p.startswith('ok.c4') for p in problems), problems)
        self.assertTrue(any("property.c4: colour 'red'" in p for p in problems), problems)
        self.assertTrue(any("literal.c4: colour 'accent'" in p for p in problems), problems)
        self.assertTrue(any("literal.c4: colour literal '#FF0000'" in p for p in problems), problems)


if __name__ == '__main__':
    unittest.main()
