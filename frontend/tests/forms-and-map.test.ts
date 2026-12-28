import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { ScenarioInput } from '../src/lib/api.ts';
import { describeFailure } from '../src/lib/api-errors.ts';
import { layoutPlaces, linksOf } from '../src/lib/place-layout.ts';
import { modelCalls, suggestedSteps } from '../src/lib/run-options.ts';
import { emptyDraft, problems, toDraft, toScenario } from '../src/lib/scenario-draft.ts';

const scenario = (): ScenarioInput =>
	({
		name: 'Flood',
		description: 'Water',
		config: {
			name: 'District',
			max_steps: 20,
			dynamics: { intensity_growth: 0.2 },
			initial_state: {
				hazard_level: 2,
				weather: 'storm',
				locations: {
					old_hall: { description: 'Dry', nearby: ['roof'], capacity: 50 },
					roof: { description: 'High', nearby: ['old_hall'] }
				}
			}
		},
		agent_templates: [
			{ name: 'Water', role: 'environment', model_id: 'm', provider: 'ollama', goals: [], persona: null, environment_type: 'flood' },
			{ name: 'Ana', role: 'human', model_id: 'm', provider: 'ollama', goals: ['Live'], persona: { name: 'Ana', location: 'old_hall', skills: ['rope'] } }
		]
	}) as unknown as ScenarioInput;

test('opening and saving a scenario changes nothing', () => {
	assert.deepEqual(toScenario(toDraft(scenario())), scenario());
});

test('renaming a place follows through to links and people and keeps its data', () => {
	const draft = toDraft(scenario());
	draft.places[0].name = 'School gym';
	const saved = toScenario(draft);
	assert.deepEqual(saved.config.initial_state?.locations?.school_gym, { description: 'Dry', nearby: ['roof'], capacity: 50 });
	assert.deepEqual(saved.config.initial_state?.locations?.roof.nearby, ['school_gym']);
	assert.equal(saved.agent_templates[1].persona?.location, 'school_gym');
});

test('the kind of disaster is stored where the engine reads it', () => {
	const draft = toDraft(scenario());
	assert.equal(draft.kind, 'flood');
	draft.kind = ' gas leak ';
	const saved = toScenario(draft);
	assert.equal(saved.agent_templates[0].environment_type, 'gas leak');
	assert.ok(!('environment_type' in saved.agent_templates[1]));
	assert.equal(toDraft(saved).kind, 'gas leak');
});

test('a scenario from scratch has an environment, and its kind can be left out or taken back', () => {
	const draft = emptyDraft();
	draft.name = 'Lift';
	assert.deepEqual(problems(draft), []);
	assert.equal(toScenario(draft).agent_templates[0].environment_type, undefined);
	draft.kind = 'smoke in a lift';
	assert.equal(toScenario(draft).agent_templates[0].environment_type, 'smoke in a lift');
	const again = toDraft(toScenario(draft));
	again.kind = '';
	assert.equal(toScenario(again).agent_templates[0].environment_type, null);
});

test('a second environment keeps its own kind', () => {
	const two = scenario();
	two.agent_templates.push({ ...two.agent_templates[0], name: 'Fire', environment_type: 'fire' });
	const draft = toDraft(two);
	draft.kind = 'tsunami';
	assert.deepEqual(toScenario(draft).agent_templates.map((t) => t.environment_type), ['tsunami', undefined, 'fire']);
});

test('a place can start in danger, and only a changed mark is written', () => {
	const draft = toDraft(scenario());
	draft.places[0].danger = true;
	const marked = toScenario(draft);
	assert.equal(marked.config.initial_state?.locations?.old_hall.hazard_affected, true);
	assert.ok(!('hazard_affected' in (marked.config.initial_state?.locations?.roof ?? {})));
	const again = toDraft(marked);
	assert.deepEqual(again.places.map((p) => p.danger), [true, false]);
	again.places[0].danger = false;
	assert.equal(toScenario(again).config.initial_state?.locations?.old_hall.hazard_affected, false);
});

test('a draft that cannot run says why', () => {
	const draft = toDraft(scenario());
	draft.name = ' ';
	draft.maxSteps = 0;
	draft.places[1].name = 'Old hall';
	draft.people[1].place = null;
	assert.deepEqual(problems(draft), [
		'Give the scenario a name.',
		'The number of steps has to be a whole number from 1 to 10000.',
		'Two places are called Old hall.',
		'Choose a starting place for Ana.'
	]);
	assert.deepEqual(problems(toDraft(scenario())), []);
});

test('every place gets its own cell, linked places next to each other', () => {
	const chain = { a: { nearby: ['b'] }, b: { nearby: ['a', 'c'] }, c: { nearby: ['b', 'd'] }, d: { nearby: ['c'] } };
	const { cells } = layoutPlaces(chain, 3);
	const spots = Object.values(cells).map((c) => `${c.col},${c.row}`);
	assert.equal(new Set(spots).size, 4);
	for (const { a, b } of linksOf(chain)) {
		assert.equal(Math.abs(cells[a].col - cells[b].col) + Math.abs(cells[a].row - cells[b].row), 1);
	}
	assert.deepEqual(layoutPlaces(chain, 3), layoutPlaces(chain, 3));
	assert.deepEqual(layoutPlaces({}, 3).cells, {});
});

test('a link is one-way only when the other side does not list it', () => {
	assert.deepEqual(linksOf({ a: { nearby: ['b', 'gone'] }, b: { nearby: ['a', 'c'] }, c: {} }), [
		{ a: 'a', b: 'b', oneWay: false },
		{ a: 'b', b: 'c', oneWay: true }
	]);
});

test('failures read as sentences, never as [object Object]', () => {
	assert.match(describeFailure(0, ''), /not answering/);
	assert.match(describeFailure(500, '{"detail":"Generation failed: All connection attempts failed"}'), /language model/);
	assert.equal(
		describeFailure(422, '{"detail":[{"loc":["body","name"],"msg":"Field required"}]}'),
		'name: Field required'
	);
	assert.equal(describeFailure(429, 'Rate limit exceeded'), 'Rate limit exceeded');
	assert.match(describeFailure(502, '<html>'), /error 502/);
});

test('a new run is short, and its cost is known before it starts', () => {
	assert.equal(suggestedSteps(100), 8);
	assert.equal(suggestedSteps(5), 5);
	assert.equal(suggestedSteps(null), 8);
	assert.equal(suggestedSteps(-5), 8);
	assert.equal(modelCalls(10, 8, true), 'About 88 model calls');
	assert.equal(modelCalls(10, 8, false), 'Up to about 248 model calls');
	assert.equal(modelCalls(10, null, true), '');
	assert.equal(modelCalls(10, 1.5, true), '');
});
