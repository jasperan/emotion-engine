import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { AgentTemplate, Message, RunStep } from '../src/lib/api.ts';
import { buildFrames, nameEverybody, openingFrame, outOfDanger } from '../src/lib/run-model.ts';

const template = (name: string, location: string, stress = 3) =>
	({
		name,
		role: 'human',
		persona: { name, location, stress_level: stress, health: 10 }
	}) as unknown as AgentTemplate;

const opening = openingFrame({
	config: {
		name: 'World',
		initial_state: {
			hazard_level: 2,
			events: ['Power is out'],
			locations: { hall: { nearby: ['roof'] }, roof: { hazard_affected: true } }
		}
	},
	agent_templates: [
		{ name: 'Flood', role: 'environment' } as unknown as AgentTemplate,
		template('Ana Ruiz #1', 'hall'),
		template('Bo Lind #2', 'hall')
	]
});

const step = (index: number, ana: string, extra: Partial<RunStep> = {}): RunStep => ({
	step_index: index,
	state_snapshot: {
		hazard_level: 5,
		events: ['Power is out', 'A wall gives way'],
		locations: { hall: {}, roof: { hazard_affected: true } },
		agents: {
			env: { name: 'Flood', role: 'environment', location: 'unknown' },
			a: { name: 'Ana Ruiz #1', role: 'human', location: ana, health: 2, stress_level: 6 },
			b: { name: 'Bo Lind #2', role: 'human', location: 'hall', health: 10, stress_level: 6 }
		}
	},
	actions: [],
	step_metrics: {},
	...extra
});

test('a move is drawn from the opening scene to the first step', () => {
	const frames = buildFrames([step(1, 'roof'), step(2, 'roof')], [], opening);
	assert.deepEqual(frames[1].moves, [{ personId: 'a', from: 'hall', to: 'roof' }]);
	assert.deepEqual(frames[2].moves, []);
	assert.equal(outOfDanger(frames[0]), 2);
	assert.equal(outOfDanger(frames[1]), 1);
});

test('without a trustworthy opening scene the first step claims no moves or changes', () => {
	const [first] = buildFrames([step(1, 'roof')], [], null);
	assert.deepEqual(first.moves, []);
	assert.equal(first.hazardBefore, null);
	assert.deepEqual(first.narration, []);
});

test('events already in the world are not reported as news again', () => {
	const frames = buildFrames([step(1, 'hall'), step(2, 'hall')], [], opening);
	assert.deepEqual(frames[1].narration, ['A wall gives way']);
	assert.deepEqual(frames[2].narration, []);
});

test('low health puts a person in trouble, the environment is not a person', () => {
	const [, first] = buildFrames([step(1, 'hall')], [], opening);
	assert.deepEqual(
		first.people.map((p) => [p.short, p.inTrouble]),
		[['Ana', true], ['Bo', false]]
	);
	assert.equal(first.avgHealth, 6);
});

test('a turn carries speech, who it was for, and separate help', () => {
	const said: Message = {
		id: 'm',
		from_agent_id: 'a',
		to_target: 'b',
		message_type: 'direct',
		content: 'Hold on',
		step_index: 1,
		timestamp: ''
	};
	const actions = [
		{ agent_id: 'a', action_type: 'help', target: 'Bo Lind #2' },
		{ agent_id: 'a', action_type: 'cinematic', parameters: { speech: 'Hold on', action: 'Reaches out', emotion: 'fear', thought: '' } },
		{ agent_id: 'env', action_type: 'environment_update' }
	];
	const [, frame] = buildFrames([step(1, 'hall', { actions })], [said], opening);
	assert.equal(frame.turns.length, 1);
	assert.equal(frame.turns[0].to, 'Bo Lind');
	assert.deepEqual(frame.others, [{ personId: 'a', text: 'Helps Bo Lind' }]);
	assert.equal(frame.helped, 1);
});

test('short names stay unique and skip titles', () => {
	const short = (names: string[]) => nameEverybody(names).map((n) => n.short);
	assert.deepEqual(short(['Dr. Sarah Chen #1', 'Sarah Moss #2', 'Father Domingo Reyes #3']), ['Sarah C.', 'Sarah M.', 'Domingo']);
	assert.deepEqual(short(['Marcus Hall #2', 'Marcus Hall #10']), ['Marcus 2', 'Marcus 10']);
	assert.deepEqual(short(['Captain']), ['Captain']);
});
