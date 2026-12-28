<script lang="ts">
	import type { Frame, Turn } from '$lib/run-model';
	import { label, list, num } from '$lib/format';
	import { prefs } from '$lib/stores/prefs';

	export let frame: Frame;
	export let selected: string | null;
	export let onSelect: (id: string) => void;

	$: byId = new Map(frame.people.map((p) => [p.id, p]));
	$: moveOf = new Map(frame.moves.map((m) => [m.personId, m]));
	$: acted = new Set(frame.turns.map((t) => t.personId));
	$: quiet = frame.people.filter((p) => !acted.has(p.id));
	$: movedQuietly = frame.moves.filter((m) => !acted.has(m.personId));
	$: hazardChange =
		frame.hazard !== null && frame.hazardBefore !== null && frame.hazard !== frame.hazardBefore
			? `Hazard ${frame.hazard > frame.hazardBefore ? 'rose' : 'fell'} from ${num(frame.hazardBefore)} to ${num(frame.hazard)}`
			: '';
	$: othersOf = (turn: Turn) => frame.others.filter((o) => o.personId === turn.personId);
</script>

{#if hazardChange || frame.narration.length}
	<section class="mb-5 border-l-2 border-hazard pl-3">
		<h3 class="text-sm font-medium text-hazard">
			{frame.step === 0 ? 'The situation' : hazardChange || 'The environment'}
		</h3>
		{#each frame.narration as line}
			<p class="mt-1 break-words text-sm text-on-surface">{line}</p>
		{/each}
	</section>
{/if}

{#if frame.turns.length}
	<ol class="space-y-5">
		{#each frame.turns as turn}
			{@const person = byId.get(turn.personId)}
			{@const move = moveOf.get(turn.personId)}
			<li class="border-l-2 pl-3 {selected === turn.personId ? 'border-primary' : 'border-outline'}">
				<div class="flex flex-wrap items-baseline gap-x-2">
					<button type="button" class="py-1 text-left text-sm font-medium hover:text-primary" on:click={() => onSelect(turn.personId)}>
						{person?.name}
					</button>
					{#if turn.feeling}<span class="text-sm text-stress">{label(turn.feeling)}</span>{/if}
				</div>
				<p class="text-sm {move ? 'text-primary' : 'text-muted'}">
					{#if move}{label(move.from)} → {label(move.to)}{:else if turn.place}{label(turn.place)}{/if}
				</p>
				{#if turn.action}<p class="mt-2 break-words text-sm text-on-surface">{turn.action}</p>{/if}
				{#each othersOf(turn) as other}<p class="mt-1 text-sm text-on-surface">{other.text}</p>{/each}
				{#if turn.speech}
					<p class="mt-2 break-words font-display text-[17px] leading-snug">
						{#if turn.to}<span class="font-sans text-sm text-muted">To {turn.to}: </span>{/if}“{turn.speech}”
					</p>
				{/if}
				{#if turn.thought && !$prefs.compactLog}
					<p class="mt-2 break-words text-sm text-muted">Thinks: {turn.thought}</p>
				{/if}
			</li>
		{/each}
	</ol>
{:else if frame.step > 0}
	<p class="text-sm text-on-surface">Nobody took a turn in this step.</p>
{/if}

{#each movedQuietly as move}
	<p class="mt-5 border-l-2 border-outline pl-3 text-sm">
		{byId.get(move.personId)?.name}
		<span class="block text-primary">{label(move.from)} → {label(move.to)}</span>
	</p>
{/each}

{#if frame.turns.length && quiet.length}
	<p class="mt-5 text-sm text-muted">No turn this step: {list(quiet.map((p) => p.short))}</p>
{/if}
