// Turns what the backend stores about a run into one frame per step, which is
// all the run page draws from. No DOM and no fetching, so it can be tested alone.
import type { AgentSnapshot, Message, RunStep, Scenario, StepAction, WorldState } from './api';

export const LOW_HEALTH = 3;
export const HIGH_STRESS = 8;

export interface Person {
	id: string;
	/** Full name without the "#4" the scenarios append. */
	name: string;
	/** Shortest form that still tells everybody in the run apart. */
	short: string;
	place: string | null;
	health: number | null;
	stress: number | null;
	inTrouble: boolean;
}

export interface Turn {
	personId: string;
	action: string;
	speech: string;
	/** Named receiver of the speech, empty when everybody could hear it. */
	to: string;
	thought: string;
	feeling: string;
	place: string | null;
}

export interface Move {
	personId: string;
	from: string;
	to: string;
}

export interface Frame {
	step: number;
	hazard: number | null;
	hazardBefore: number | null;
	/** Places the hazard has reached, by key. */
	danger: string[];
	people: Person[];
	avgStress: number | null;
	avgHealth: number | null;
	moves: Move[];
	turns: Turn[];
	/** What the environment said, and events it added to the world. */
	narration: string[];
	/** Actions other than a person's own turn, e.g. picking something up. */
	others: { personId: string; text: string }[];
	/** How often one person physically helped another. */
	helped: number;
}

// Words in front of a name that say what somebody is, not what they are called.
const TITLES = new Set(
	'dr mr mrs ms prof professor captain capt chief officer nurse sergeant sgt lt lieutenant colonel col father sister brother reverend monsignor commander major general private corporal elder uncle aunt aunty abuelo abuela tita tito lola lolo mayor engineer inspector detective pastor specialist pfc ab seaman nanay director flight barangay paramedic firefighter construction foreman office worker teacher retired college student security guard manager supervisor pilot old young'.split(
		' '
	)
);

/** "Marcus Thompson #2" -> name "Marcus Thompson", tag "2" */
function splitName(raw: string): { name: string; tag: string } {
	const match = raw.match(/^(.*?)\s*#(\d+)$/);
	return match ? { name: match[1], tag: match[2] } : { name: raw, tag: '' };
}

/** Full name and shortest unique name for each raw name. */
export function nameEverybody(raw: string[]): { name: string; short: string }[] {
	const split = raw.map(splitName);
	const words = split.map(({ name }) => {
		const plain = name.replace(/["“”(].*?["“”)]/g, ' ').replace(/,.*$/, '');
		const parts = plain.split(/\s+/).filter(Boolean);
		const start = parts.findIndex((part) => !TITLES.has(part.toLowerCase().replace(/\.$/, '')));
		return start > 0 ? parts.slice(start) : parts;
	});
	const first = words.map((w) => w[0] ?? '');
	const withInitial = words.map((w) => {
		const last = w.length > 1 ? w[w.length - 1][0] : '';
		return last ? `${w[0]} ${last}${/\d/.test(last) ? '' : '.'}` : w[0];
	});
	const unique = (all: string[], i: number) => all.filter((v) => v === all[i]).length === 1;

	return split.map(({ name, tag }, i) => {
		const sameName = split.filter((s) => s.name === name).length > 1;
		const short = unique(first, i)
			? first[i]
			: unique(withInitial, i)
				? withInitial[i]
				: `${first[i]} ${tag || i + 1}`;
		return { name: sameName && tag ? `${name} (${tag})` : name, short };
	});
}

function toNumber(value: unknown): number | null {
	const n = typeof value === 'string' ? parseFloat(value) : value;
	return typeof n === 'number' && Number.isFinite(n) ? n : null;
}

function text(value: unknown): string {
	return typeof value === 'string' ? value.trim() : '';
}

function readPeople(entries: [string, AgentSnapshot][]): Person[] {
	const humans = entries.filter(([, agent]) => agent.role === 'human');
	const names = nameEverybody(humans.map(([, agent]) => agent.name));
	return humans.map(([id, agent], i) => {
		const health = toNumber(agent.health);
		const stress = toNumber(agent.stress_level);
		return {
			id,
			...names[i],
			place: agent.location && agent.location !== 'unknown' ? agent.location : null,
			health,
			stress,
			inTrouble:
				(health !== null && health <= LOW_HEALTH) || (stress !== null && stress >= HIGH_STRESS)
		};
	});
}

function average(values: (number | null)[]): number | null {
	const known = values.filter((v): v is number => v !== null);
	return known.length ? known.reduce((a, b) => a + b, 0) / known.length : null;
}

/** The scene as written, before anybody has acted. */
export function openingFrame(scenario: Pick<Scenario, 'config' | 'agent_templates'>): Frame {
	const people = readPeople(
		scenario.agent_templates.map((template, i): [string, AgentSnapshot] => [
			`template-${i}`,
			{
				name: template.persona?.name || template.name,
				role: template.role,
				location: template.persona?.location,
				health: template.persona?.health,
				stress_level: template.persona?.stress_level
			}
		])
	);
	const hazard = toNumber(scenario.config.initial_state?.hazard_level);
	return {
		step: 0,
		hazard,
		hazardBefore: hazard,
		danger: dangerIn(scenario.config.initial_state),
		people,
		avgStress: average(people.map((p) => p.stress)),
		avgHealth: average(people.map((p) => p.health)),
		moves: [],
		turns: [],
		narration: eventTexts(scenario.config.initial_state),
		others: [],
		helped: 0
	};
}

function dangerIn(world: WorldState | undefined): string[] {
	return Object.entries(world?.locations ?? {})
		.filter(([, place]) => place.hazard_affected === true)
		.map(([key]) => key);
}

/** People who are not in a place the hazard has reached. */
export function outOfDanger(frame: Frame): number {
	return frame.people.filter((p) => p.place && !frame.danger.includes(p.place)).length;
}

function eventTexts(world: WorldState | undefined): string[] {
	if (!Array.isArray(world?.events)) return [];
	return world.events
		.map((event) =>
			typeof event === 'string'
				? event.trim()
				: text((event as Record<string, unknown> | null)?.description)
		)
		.filter(Boolean);
}

function describeAction(action: StepAction, names: Map<string, string>): string {
	const target = action.target
		? (names.get(action.target) ?? splitName(action.target).name.replace(/_/g, ' '))
		: '';
	if (action.action_type === 'help' && target) return `Helps ${target}`;
	const verb = action.action_type.replace(/_/g, ' ');
	return `${verb.charAt(0).toUpperCase()}${verb.slice(1)}${target ? `: ${target}` : ''}`;
}

/**
 * One frame per stored step, led by the opening scene when it is known.
 * `opening` must describe the scene this run really started from.
 */
export function buildFrames(steps: RunStep[], messages: Message[], opening: Frame | null): Frame[] {
	const frames: Frame[] = [];
	const messagesByStep = new Map<number, Message[]>();
	for (const message of messages) {
		const bucket = messagesByStep.get(message.step_index);
		if (bucket) bucket.push(message);
		else messagesByStep.set(message.step_index, [message]);
	}

	if (opening) {
		// Give the people in the opening scene the ids they get once the run starts.
		const started = readPeople(Object.entries(steps[0]?.state_snapshot.agents ?? {}));
		const ids = new Map(started.map((p) => [p.name, p.id]));
		frames.push({
			...opening,
			people: opening.people.map((p) => ({ ...p, id: ids.get(p.name) ?? p.id }))
		});
	}

	let eventsSeen = opening ? opening.narration.length : null;
	for (const step of steps) {
		const world = step.state_snapshot;
		const entries = Object.entries(world.agents ?? {});
		const people = readPeople(entries);
		const byId = new Map(people.map((p) => [p.id, p]));
		const names = new Map(entries.map(([id, agent]) => [id, byId.get(id)?.name ?? agent.name]));
		const previous = frames[frames.length - 1];
		const stepMessages = messagesByStep.get(step.step_index) ?? [];

		const moves: Move[] = [];
		for (const before of previous?.people ?? []) {
			const now = byId.get(before.id);
			if (now?.place && before.place && now.place !== before.place) {
				moves.push({ personId: now.id, from: before.place, to: now.place });
			}
		}

		const turns: Turn[] = [];
		const others: Frame['others'] = [];
		for (const action of step.actions) {
			const person = action.agent_id ? byId.get(action.agent_id) : undefined;
			if (!person) continue;
			if (action.action_type !== 'cinematic') {
				// Moves are drawn from where people end up; speech is part of the turn.
				if (!['move', 'speak', 'wait'].includes(action.action_type)) {
					others.push({ personId: person.id, text: describeAction(action, names) });
				}
				continue;
			}
			const p = action.parameters ?? {};
			const speech = text(p.speech);
			const sent = stepMessages.find(
				(m) => m.from_agent_id === person.id && m.content.trim() === speech
			);
			turns.push({
				personId: person.id,
				action: text(p.action),
				speech,
				to: sent && sent.message_type === 'direct' ? (names.get(sent.to_target) ?? '') : '',
				thought: text(p.thought),
				feeling: text(p.emotion),
				place: person.place
			});
		}

		const events = eventTexts(world);
		const narration = stepMessages
			.filter((m) => m.from_agent_id && !byId.has(m.from_agent_id) && m.content.trim())
			.map((m) => m.content.trim());
		// The world keeps one growing list of events; only the new ones belong to this step.
		if (eventsSeen !== null) narration.push(...events.slice(eventsSeen));
		eventsSeen = events.length;

		frames.push({
			step: step.step_index,
			hazard: toNumber(world.hazard_level),
			hazardBefore: previous ? previous.hazard : null,
			danger: dangerIn(world),
			people,
			avgStress: average(people.map((p) => p.stress)),
			avgHealth: average(people.map((p) => p.health)),
			moves,
			turns,
			narration: [...new Set(narration)],
			others,
			helped: step.actions.filter((a) => a.action_type === 'help' && a.agent_id && byId.has(a.agent_id)).length
		});
	}
	return frames;
}
