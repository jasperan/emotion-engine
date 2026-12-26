<script lang="ts">
	import type { WebSocketEvent } from '$lib/stores/websocket';
	import { afterUpdate } from 'svelte';
	import { EventRowCache, tick } from '$lib/eventRows';

	export let events: WebSocketEvent[] = [];

	let container: HTMLDivElement;
	let autoScroll = true;

	afterUpdate(() => {
		if (autoScroll && container) {
			container.scrollTop = container.scrollHeight;
		}
	});

	function onScroll() {
		if (!container) return;
		autoScroll = container.scrollHeight - container.scrollTop - container.clientHeight < 40;
	}

	// Row text (time, colour, summary) is derived once per event object.
	const rows = new EventRowCache();

	// Filter out noisy heartbeat events for display
	$: displayEvents = events.filter(e => e.event !== 'ping' && e.event !== 'pong');
</script>

<div class="card h-full flex flex-col">
	<div class="flex items-center justify-between mb-3">
		<h3 class="text-lg font-medium">Live Event Stream</h3>
		<div class="flex items-center gap-3">
			{#if !autoScroll}
				<button
					class="text-xs text-flood-400 hover:text-flood-300 underline"
					on:click={() => { autoScroll = true; if (container) container.scrollTop = container.scrollHeight; }}
				>↓ latest</button>
			{/if}
			<span class="flex items-center gap-1.5 text-xs text-storm-400">
				<span class="inline-block w-1.5 h-1.5 rounded-full {displayEvents.length > 0 ? 'bg-green-500 animate-pulse' : 'bg-storm-600'}"></span>
				{displayEvents.length} events
			</span>
		</div>
	</div>

	<div
		class="flex-1 overflow-y-auto font-mono text-xs space-y-0.5 max-h-[400px] scrollbar-thin"
		style="scrollbar-color: #3a3d48 transparent;"
		bind:this={container}
		on:scroll={onScroll}
	>
		{#if displayEvents.length === 0}
			<div class="text-center py-8 text-storm-500 font-sans text-sm">
				Waiting for simulation events&hellip;
			</div>
		{:else}
			{#each displayEvents as ev, i (ev)}
				{@const row = rows.meta(ev)}
				<div class="flex items-start gap-2 py-0.5 px-1 hover:bg-surface-alt/60 rounded">
					<span class="text-storm-500 shrink-0 w-12">{tick(i)}</span>
					<span class="text-storm-500 shrink-0 w-20">{row.time}</span>
					<span class="shrink-0 w-36 {row.color}">{ev.event}</span>
					<span class="text-storm-300 truncate">{row.summary}</span>
				</div>
			{/each}
		{/if}
	</div>
</div>
