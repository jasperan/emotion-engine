<script lang="ts">
	import type { Frame } from '$lib/run-model';
	import { label, num } from '$lib/format';

	export let frames: Frame[];
	export let index: number;
	export let selected: string | null;
	export let onSelect: (id: string) => void;

	$: frame = frames[index];
	$: moved = new Set(frame.moves.map((m) => m.personId));
	$: rows = frame.people.map((person) => {
		// The newest turn at or before the step on show.
		for (let i = index; i >= 0; i--) {
			const turn = frames[i].turns.find((t) => t.personId === person.id);
			if (turn) return { person, turn, step: frames[i].step };
		}
		return { person, turn: null, step: 0 };
	});
</script>

<div class="head hidden border-b border-outline pb-2 text-sm text-muted md:grid" aria-hidden="true">
	<span>Name</span><span>Where</span><span>Health</span><span>Stress</span><span>Last turn</span>
</div>
<ul>
	{#each rows as { person, turn, step } (person.id)}
		<li class="row border-b border-outline/50 py-3 text-sm">
			<div class="name flex items-center gap-2">
				<button
					type="button"
					class="min-w-0 break-words py-1 text-left font-medium {selected === person.id ? 'text-primary' : 'hover:text-primary'}"
					aria-pressed={selected === person.id}
					on:click={() => onSelect(person.id)}
				>
					{person.name}
				</button>
				{#if person.inTrouble}<span class="whitespace-nowrap text-danger">In trouble</span>{/if}
			</div>
			<p class="where break-words {moved.has(person.id) ? 'text-primary' : 'text-on-surface'}">
				<span class="sr-only">Where: </span>{person.place ? label(person.place) : 'Unknown'}{moved.has(person.id) ? ', just arrived' : ''}
			</p>
			{#each [{ name: 'Health', value: person.health, colour: 'bg-health' }, { name: 'Stress', value: person.stress, colour: 'bg-stress' }] as meter}
				<div class="flex items-center gap-2 {meter.name.toLowerCase()}">
					<span class="text-muted md:sr-only">{meter.name}</span>
					{#if meter.value === null}
						<span class="text-muted">Unknown</span>
					{:else}
						<span class="h-1.5 w-full max-w-20 overflow-hidden rounded-full bg-outline" aria-hidden="true">
							<span class="block h-full {meter.colour}" style:width="{meter.value * 10}%"></span>
						</span>
						<span class="w-8 tabular-nums">{num(meter.value)}</span>
					{/if}
				</div>
			{/each}
			<p class="last min-w-0 text-on-surface">
				{#if turn}
					<span class="line-clamp-2 break-words">
						{#if turn.feeling}<span class="text-stress">{label(turn.feeling)}.</span>{/if}
						{turn.action || turn.speech}
						{#if step !== frame.step}<span class="text-muted"> (step {step})</span>{/if}
					</span>
				{:else}
					<span class="text-muted">None yet</span>
				{/if}
			</p>
		</li>
	{/each}
</ul>

<style>
	.head,
	.row {
		column-gap: 20px;
		grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr) 124px 124px minmax(0, 2.2fr);
	}
	.row {
		display: grid;
		align-items: center;
	}
	@media (max-width: 767px) {
		.row {
			grid-template-columns: 1fr 1fr;
			grid-template-areas: 'name name' 'where where' 'health stress' 'last last';
			row-gap: 6px;
		}
		.name { grid-area: name; }
		.where { grid-area: where; }
		.health { grid-area: health; }
		.stress { grid-area: stress; }
		.last { grid-area: last; }
	}
</style>
