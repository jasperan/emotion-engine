import type { WebSocketEvent } from '$lib/stores/websocket';

export interface AgentStream {
	name: string;
	tokens: string;
	active: boolean;
	latencyMs: number | null;
	step: number;
	lastUpdate: number;
}

export interface TokenStreamState {
	streams: Record<string, AgentStream>;
	totalTokens: number;
	startTime: number;
}

export function createTokenStreamState(): TokenStreamState {
	return { streams: {}, totalTokens: 0, startTime: 0 };
}

/**
 * Apply only events that have not been applied before.
 *
 * `seen` holds the event objects already folded into `state`. The store keeps
 * the last 200 events in a fresh array on every message, so re-scanning the
 * whole array would re-append every token chunk on every update (O(n^2) work
 * and duplicated token text). Marking each event once keeps both linear.
 */
export function applyNewEvents(
	state: TokenStreamState,
	events: WebSocketEvent[],
	seen: WeakSet<WebSocketEvent>
): boolean {
	let changed = false;
	for (const ev of events) {
		if (seen.has(ev)) continue;
		seen.add(ev);
		if (applyEvent(state, ev)) changed = true;
	}
	return changed;
}

function applyEvent(state: TokenStreamState, ev: WebSocketEvent): boolean {
	if (ev.event === 'token_stream') {
		const { agent_id, agent_name, tokens, step } = ev.data as {
			agent_id: string;
			agent_name: string;
			tokens: string;
			step: number;
		};
		let s = state.streams[agent_id];
		if (!s) {
			s = {
				name: agent_name,
				tokens: '',
				active: true,
				latencyMs: null,
				step,
				lastUpdate: Date.now()
			};
			state.streams[agent_id] = s;
		}
		s.tokens += tokens;
		s.active = true;
		s.step = step;
		s.lastUpdate = Date.now();

		state.totalTokens += tokens.length;
		if (state.startTime === 0) state.startTime = Date.now();
		return true;
	}
	if (ev.event === 'token_done') {
		const { agent_id, latency_ms } = ev.data as {
			agent_id: string;
			agent_name: string;
			latency_ms: number;
		};
		const s = state.streams[agent_id];
		if (s) {
			s.active = false;
			s.latencyMs = latency_ms;
			return true;
		}
		return false;
	}
	if (ev.event === 'step_completed') {
		let changed = false;
		for (const id of Object.keys(state.streams)) {
			if (!state.streams[id].active) {
				delete state.streams[id];
				changed = true;
			}
		}
		return changed;
	}
	return false;
}
