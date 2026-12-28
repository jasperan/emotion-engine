// The editable form of a scenario. Everything the form does not show is carried
// through untouched, so editing one thing changes only that thing.
import type { AgentTemplate, Persona, Place, Scenario, ScenarioInput, WorldConfig } from './api';
import { label } from './format.ts';

export interface PlaceDraft {
	/** Stable id for links and people while the name is being typed. */
	uid: number;
	name: string;
	description: string;
	/** uids of the places people can walk to from here. */
	nearby: number[];
	/** Whether the hazard has reached it before the first step. */
	danger: boolean;
	/** Key and data this place was loaded with. */
	key: string;
	original: Place;
}

export interface PersonDraft {
	uid: number;
	template: AgentTemplate;
	place: number | null;
}

export interface Draft {
	name: string;
	description: string;
	/** What the environment simulates, e.g. "bushfire". Stored on whoever plays the environment. */
	kind: string;
	hazard: number;
	maxSteps: number;
	places: PlaceDraft[];
	people: PersonDraft[];
	config: WorldConfig;
}

let nextUid = 1;
export const newUid = () => nextUid++;

export function newPersona(): Persona {
	return {
		name: '',
		age: 35,
		sex: 'female',
		occupation: '',
		openness: 5,
		conscientiousness: 5,
		extraversion: 5,
		agreeableness: 5,
		neuroticism: 5,
		risk_tolerance: 5,
		empathy_level: 5,
		leadership: 5,
		backstory: '',
		stress_level: 3,
		health: 10
	};
}

export function emptyDraft(): Draft {
	return toDraft({
		name: '',
		description: '',
		config: { name: '', initial_state: { hazard_level: 3, locations: {} }, max_steps: 10 },
		agent_templates: [{ name: 'Environment', role: 'environment', model_id: 'qwen3.5:4b', provider: 'ollama', goals: [] }]
	});
}

function kindOf(templates: AgentTemplate[]): string {
	const kind = templates.find((t) => t.role === 'environment')?.environment_type;
	return typeof kind === 'string' ? kind : '';
}

export function toDraft(scenario: ScenarioInput | Scenario): Draft {
	const locations = scenario.config.initial_state?.locations ?? {};
	const uids = new Map(Object.keys(locations).map((key) => [key, newUid()]));
	return {
		name: scenario.name,
		description: scenario.description,
		kind: kindOf(scenario.agent_templates),
		hazard: scenario.config.initial_state?.hazard_level ?? 0,
		maxSteps: scenario.config.max_steps ?? 100,
		places: Object.entries(locations).map(([key, place]) => ({
			uid: uids.get(key) as number,
			name: label(key),
			description: place.description ?? '',
			nearby: (place.nearby ?? []).flatMap((other) => uids.get(other) ?? []),
			danger: place.hazard_affected === true,
			key,
			original: place
		})),
		people: scenario.agent_templates.map((template) => ({
			uid: newUid(),
			template: structuredClone(template),
			place: uids.get(template.persona?.location ?? '') ?? null
		})),
		config: scenario.config
	};
}

/** The key the engine knows a place by. An unchanged name keeps its key. */
function keyOf(place: PlaceDraft): string {
	if (place.key && label(place.key) === place.name.trim()) return place.key;
	return place.name
		.trim()
		.toLowerCase()
		.replace(/[^\p{L}\p{N}]+/gu, '_')
		.replace(/^_+|_+$/g, '');
}

export function toScenario(draft: Draft): ScenarioInput {
	const keys = new Map(draft.places.map((place) => [place.uid, keyOf(place)]));
	const kind = draft.kind.trim();
	const loadedKind = kindOf(draft.people.map((p) => p.template));
	const locations = Object.fromEntries(
		draft.places.map((place) => [
			keys.get(place.uid) as string,
			{
				...place.original,
				description: place.description.trim(),
				...(place.danger === (place.original.hazard_affected === true) ? {} : { hazard_affected: place.danger }),
				// Links to places this form never knew about stay as they were.
				nearby: [
					...place.nearby.flatMap((uid) => keys.get(uid) ?? []),
					...(place.original.nearby ?? []).filter(
						(key) => !(key in (draft.config.initial_state?.locations ?? {}))
					)
				]
			}
		])
	);
	const name = draft.name.trim();
	return {
		name,
		description: draft.description.trim(),
		config: {
			...draft.config,
			name: draft.config.name || name,
			max_steps: draft.maxSteps,
			initial_state: { ...draft.config.initial_state, hazard_level: draft.hazard, locations }
		},
		agent_templates: draft.people.map(({ template, place }) => {
			const { persona } = template;
			if (template.role === 'environment') {
				// A second environment that simulates something else keeps doing so.
				const own = template.environment_type;
				return (own ?? '') === loadedKind && kind !== loadedKind ? { ...template, environment_type: kind || null } : template;
			}
			if (!persona) return template;
			const location = place === null ? undefined : keys.get(place);
			// No place in the list: keep what was written, unless that place was just removed.
			const kept =
				persona.location && persona.location in (draft.config.initial_state?.locations ?? {})
					? undefined
					: persona.location;
			return { ...template, persona: { ...persona, name: template.name, location: location ?? kept ?? 'unknown' } };
		})
	};
}

export const hasEnvironment = (draft: Draft) => draft.people.some((p) => p.template.role === 'environment');

/** What stands in the way of saving, in the order the form shows it. */
export function problems(draft: Draft): string[] {
	const found: string[] = [];
	if (!draft.name.trim()) found.push('Give the scenario a name.');
	if (!Number.isInteger(draft.maxSteps) || draft.maxSteps < 1 || draft.maxSteps > 10000) {
		found.push('The number of steps has to be a whole number from 1 to 10000.');
	}
	const keys = draft.places.map(keyOf);
	if (keys.some((key) => !key)) found.push('Every place needs a name.');
	const twice = draft.places.find((_, i) => keys[i] && keys.indexOf(keys[i]) !== i);
	if (twice) found.push(`Two places are called ${twice.name.trim()}.`);
	const homeless = draft.people.filter((p) => p.template.role === 'human' && p.place === null);
	if (draft.places.length && homeless.length) {
		found.push(`Choose a starting place for ${homeless.map((p) => p.template.name).join(', ')}.`);
	}
	return found;
}
