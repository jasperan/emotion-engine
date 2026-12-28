import { writable, type Readable } from 'svelte/store';
import { API_BASE } from '$lib/api';

export interface FeedEvent {
	event: string;
	data: Record<string, unknown>;
	timestamp?: string;
}

export interface RunFeed {
	connected: Readable<boolean>;
	close(): void;
}

const FIRST_RETRY_MS = 1000;
const MAX_RETRY_MS = 30000;

/**
 * Live events of one run. `onEvent` is called once per event: a store holding
 * "the last event" would drop all but one when several arrive together.
 */
export function openRunFeed(runId: string, onEvent: (event: FeedEvent) => void): RunFeed {
	const connected = writable(false);
	let socket: WebSocket | null = null;
	let timer: number | undefined;
	let retryMs = FIRST_RETRY_MS;
	let closed = false;

	function connect() {
		const url = new URL(`${API_BASE}/ws/${runId}`, window.location.href);
		url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
		socket = new WebSocket(url);
		socket.onopen = () => {
			retryMs = FIRST_RETRY_MS;
			connected.set(true);
		};
		socket.onmessage = (message) => {
			const event = JSON.parse(message.data) as FeedEvent;
			onEvent({ ...event, data: event.data ?? {} });
		};
		socket.onclose = () => {
			connected.set(false);
			if (closed) return;
			timer = window.setTimeout(connect, retryMs);
			retryMs = Math.min(retryMs * 2, MAX_RETRY_MS);
		};
	}

	connect();

	return {
		connected: { subscribe: connected.subscribe },
		close() {
			closed = true;
			clearTimeout(timer);
			socket?.close();
		}
	};
}
