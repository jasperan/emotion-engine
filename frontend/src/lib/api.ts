// API client for the EmotionSim backend.
import { env } from '$env/dynamic/public';
import { describeFailure } from './api-errors';

// Same origin by default (the dev server proxies /api, see vite.config.ts).
// A deployed build talks to PUBLIC_API_URL, e.g. http://localhost:8000.
export const API_BASE = `${(env.PUBLIC_API_URL ?? '').replace(/\/+$/, '')}/api`;

export type RunStatus = 'pending' | 'running' | 'paused' | 'completed' | 'failed' | 'cancelled';

export interface Place {
	description?: string;
	nearby?: string[];
	[key: string]: unknown;
}

export interface AgentSnapshot {
	name: string;
	role: string;
	location?: string;
	stress_level?: number;
	health?: number;
	inventory?: string[];
}

export interface WorldState {
	hazard_level?: number;
	locations?: Record<string, Place>;
	events?: unknown[];
	agents?: Record<string, AgentSnapshot>;
	[key: string]: unknown;
}

export interface StepAction {
	agent_id?: string;
	agent_name?: string;
	action_type: string;
	target?: string | null;
	parameters?: Record<string, unknown>;
}

export interface RunStep {
	step_index: number;
	state_snapshot: WorldState;
	actions: StepAction[];
	step_metrics: Record<string, unknown>;
}

export interface Evaluation {
	scores?: Record<string, number>;
	narrative?: string;
	error?: string;
}

export interface Run {
	id: string;
	scenario_id: string;
	status: RunStatus;
	current_step: number;
	max_steps: number;
	seed: number | null;
	/** Whether people know only what they can perceive. Missing on servers that do not report it. */
	grounded?: boolean;
	/** What answered for the people. Null for a run that has not started or is older than this field. */
	llm_backend?: string | null;
	/** What the scenario was called when the run started. */
	scenario_name?: string | null;
	world_state: WorldState;
	metrics: Record<string, unknown>;
	evaluation: Evaluation;
	created_at: string;
	started_at: string | null;
	completed_at: string | null;
}

/** What the engine holding a run in memory reports. The stored run row does not record a pause. */
export interface EngineStatus {
	status: 'idle' | 'initializing' | 'running' | 'paused' | 'completing' | 'not_found' | string;
	current_step?: number;
	max_steps?: number | null;
}

export interface AgentPlan {
	goal: string;
	current_step: string;
	step_progress: string;
	deadline_step: number | null;
}

export interface Agent {
	id: string;
	name: string;
	role: string;
	model_id: string;
	provider: string;
	persona: Partial<Persona> | null;
	dynamic_state: Record<string, unknown> | null;
	is_active: boolean;
	current_plan?: AgentPlan | null;
	last_reasoning?: string | null;
}

export interface Message {
	id: string;
	from_agent_id: string | null;
	to_target: string;
	message_type: string;
	content: string;
	step_index: number;
	timestamp: string;
}

export interface WorldConfig {
	name: string;
	description?: string;
	initial_state?: WorldState;
	max_steps?: number | null;
	[key: string]: unknown;
}

export interface Scenario {
	id: string;
	name: string;
	description: string;
	config: WorldConfig;
	agent_templates: AgentTemplate[];
	created_at: string;
	updated_at: string;
}

/** The scenario a run was started with, which later edits do not change. */
export type RunScenario = Pick<Scenario, 'id' | 'name' | 'description' | 'config' | 'agent_templates'> & {
	/** False when nothing was stored with the run, so this is the scenario as it is now. */
	as_run: boolean;
};

export interface AgentTemplate {
	name: string;
	role: 'human' | 'environment' | 'designer' | 'evaluator';
	model_id: string;
	provider: string;
	persona?: Persona | null;
	goals: string[];
	[key: string]: unknown;
}

export interface Persona {
	name: string;
	age: number;
	sex: string;
	occupation: string;
	openness: number;
	conscientiousness: number;
	extraversion: number;
	agreeableness: number;
	neuroticism: number;
	risk_tolerance: number;
	empathy_level: number;
	leadership: number;
	backstory?: string;
	skills?: string[];
	stress_level: number;
	health: number;
	inventory?: string[];
	location?: string;
	[key: string]: unknown;
}

export type ScenarioInput = Pick<Scenario, 'name' | 'description' | 'config' | 'agent_templates'>;

export interface GenerateResponse {
	scenario: ScenarioInput;
	filepath: string | null;
	message: string;
}

export interface ModelHealth {
	provider: string;
	status: 'healthy' | 'unhealthy' | 'error';
	error?: string;
}

export class ApiError extends Error {
	constructor(
		message: string,
		/** 0 when the server could not be reached at all. */
		readonly status: number
	) {
		super(message);
	}
}

async function apiCall<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
	let response: Response;
	try {
		response = await fetch(`${API_BASE}${endpoint}`, {
			...options,
			headers: { 'Content-Type': 'application/json', ...options.headers }
		});
	} catch {
		throw new ApiError(describeFailure(0, ''), 0);
	}
	if (!response.ok) {
		const body = await response.text().catch(() => '');
		const unreachable = response.status >= 500 && !body;
		throw new ApiError(
			describeFailure(unreachable ? 0 : response.status, body),
			unreachable ? 0 : response.status
		);
	}
	return response.json();
}

const post = (body?: unknown): RequestInit => ({
	method: 'POST',
	body: body === undefined ? undefined : JSON.stringify(body)
});

/** Read every page of a list endpoint, starting after the rows already held. */
async function readFrom<T>(endpoint: string, skip: number, pageSize: number): Promise<T[]> {
	const rows: T[] = [];
	for (;;) {
		const page = await apiCall<T[]>(`${endpoint}?skip=${skip + rows.length}&limit=${pageSize}`);
		rows.push(...page);
		if (page.length < pageSize) return rows;
	}
}

export const runs = {
	list: (scenarioId?: string) =>
		apiCall<Run[]>(`/runs/${scenarioId ? `?scenario_id=${encodeURIComponent(scenarioId)}` : ''}`),
	get: (id: string) => apiCall<Run>(`/runs/${id}`),
	scenario: (id: string) => apiCall<RunScenario>(`/runs/${id}/scenario`),
	status: (id: string) => apiCall<EngineStatus>(`/runs/${id}/status`),
	create: (options: { scenario_id: string; seed?: number; max_steps?: number; grounded?: boolean }) =>
		apiCall<Run>('/runs/', post(options)),
	control: (id: string, action: 'start' | 'pause' | 'resume' | 'stop' | 'step') =>
		apiCall<{ status: string }>(`/runs/${id}/control`, post({ action })),
	delete: (id: string) => apiCall<{ status: string }>(`/runs/${id}`, { method: 'DELETE' }),
	agents: (id: string) => apiCall<Agent[]>(`/runs/${id}/agents`),
	stepsFrom: (id: string, skip: number) => readFrom<RunStep>(`/runs/${id}/steps`, skip, 50),
	messagesFrom: (id: string, skip: number) => readFrom<Message>(`/runs/${id}/messages`, skip, 200)
};

export const scenarios = {
	list: () => apiCall<Scenario[]>('/scenarios/'),
	get: (id: string) => apiCall<Scenario>(`/scenarios/${id}`),
	create: (data: ScenarioInput) => apiCall<Scenario>('/scenarios/', post(data)),
	update: (id: string, data: ScenarioInput) =>
		apiCall<Scenario>(`/scenarios/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
	delete: (id: string) => apiCall<{ status: string }>(`/scenarios/${id}`, { method: 'DELETE' }),
	generate: (data: {
		prompt: string;
		persona_count: number;
		archetypes?: string[];
		save_to_file: boolean;
	}) => apiCall<GenerateResponse>('/scenarios/generate', post(data))
};

export const server = {
	info: () => apiCall<{ message: string; version: string }>('/'),
	model: () => apiCall<ModelHealth>('/health/llm')
};
