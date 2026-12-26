import type { WebSocketEvent } from '$lib/stores/websocket';

export interface EventRowMeta {
	time: string;
	color: string;
	summary: string;
}

const ERROR_EVENTS: Record<string, true> = {
	agent_error: true,
	movement_failed: true,
	proposal_rejected: true
};
const LIFECYCLE_EVENTS: Record<string, true> = {
	run_started: true,
	run_completed: true,
	initialized: true,
	resumed: true
};

export function eventColor(type: string): string {
	if (ERROR_EVENTS[type]) return 'text-red-400';
	if (LIFECYCLE_EVENTS[type]) return 'text-flood-400';
	return 'text-storm-300';
}

export function tick(index: number): string {
	return `t·${String(index + 1).padStart(3, '0')}`;
}

export function formatTime(ts?: string): string {
	if (!ts) return '--:--:--';
	try {
		return new Date(ts).toLocaleTimeString(undefined, {
			hour: '2-digit',
			minute: '2-digit',
			second: '2-digit'
		});
	} catch {
		return '--:--:--';
	}
}

export function summarize(ev: WebSocketEvent): string {
	const d = ev.data;
	switch (ev.event) {
		case 'step_completed':
			return `Step ${d.step ?? '?'} — ${(d.messages as unknown[])?.length ?? 0} msg(s)`;
		case 'run_started':
			return `Simulation started at step ${d.step ?? 0}`;
		case 'run_completed':
			return `Simulation complete (step ${d.step ?? '?'})`;
		case 'run_stopped':
			return `Stopped at step ${d.step ?? '?'}`;
		case 'run_paused':
			return `Paused at step ${d.step ?? '?'}`;
		case 'agent_error':
			return `Agent ${d.agent_id ?? '?'}: ${d.error ?? 'error'}`;
		case 'movement_failed':
			return `${d.agent_name ?? d.agent_id ?? '?'} movement failed`;
		case 'message':
			return `[${d.message_type ?? 'msg'}] ${String(d.content ?? '').slice(0, 80)}`;
		case 'proposal_created':
			return `Proposal ${String(d.proposal_id ?? '').slice(0, 8)} by ${d.from_agent ?? '?'}`;
		case 'proposal_accepted':
			return `Proposal accepted by ${d.agent_id ?? '?'}`;
		case 'proposal_rejected':
			return `Proposal rejected by ${d.agent_id ?? '?'}`;
		case 'conversation_outcome':
			return `Conversation ${String(d.conversation_id ?? '').slice(0, 8)}: ${d.outcome ?? '?'}`;
		case 'connected':
			return 'WebSocket connected';
		case 'initialized':
			return `Engine initialized — ${d.agent_count ?? '?'} agents`;
		default:
			return JSON.stringify(d).slice(0, 100);
	}
}

/** Memoized per-event row text: an event's time/colour/summary never change. */
export class EventRowCache {
	private cache = new WeakMap<WebSocketEvent, EventRowMeta>();

	meta(ev: WebSocketEvent): EventRowMeta {
		let hit = this.cache.get(ev);
		if (!hit) {
			hit = {
				time: formatTime(ev.timestamp),
				color: eventColor(ev.event),
				summary: summarize(ev)
			};
			this.cache.set(ev, hit);
		}
		return hit;
	}
}
