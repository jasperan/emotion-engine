<script lang="ts">
	import type { Agent } from '$lib/api';
	import type { Frame, Person } from '$lib/run-model';
	import { label, num } from '$lib/format';
	import { prefs } from '$lib/stores/prefs';
	import { TRAITS } from '$lib/traits';

	export let person: Person;
	export let agent: Agent | undefined;
	export let frames: Frame[];
	export let index: number;
	export let onStep: (index: number) => void;

	$: persona = agent?.persona;
	$: strong = TRAITS.filter((t) => Number(persona?.[t.key]) >= 7).map((t) => t.high);
	$: weak = TRAITS.filter((t) => Number(persona?.[t.key]) <= 3).map((t) => t.low);
	$: character = [...strong, ...weak].slice(0, 5).join(', ').toLowerCase();

	// Everything this person did up to the step on show, newest first.
	$: history = frames
		.slice(0, index + 1)
		.map((frame, i) => ({
			i,
			step: frame.step,
			turn: frame.turns.find((t) => t.personId === person.id),
			move: frame.moves.find((m) => m.personId === person.id)
		}))
		.filter((entry) => entry.turn || entry.move)
		.reverse();
</script>

<dl class="grid grid-cols-3 gap-3 border-b border-outline/50 pb-4 text-sm">
	<div><dt class="text-muted">Where</dt><dd class="break-words">{person.place ? label(person.place) : 'Unknown'}</dd></div>
	<div><dt class="text-muted">Health</dt><dd class="tabular-nums">{person.health === null ? 'Unknown' : `${num(person.health)} of 10`}</dd></div>
	<div><dt class="text-muted">Stress</dt><dd class="tabular-nums">{person.stress === null ? 'Unknown' : `${num(person.stress)} of 10`}</dd></div>
</dl>

{#if persona}
	<div class="space-y-2 border-b border-outline/50 py-4 text-sm text-on-surface">
		<p>{persona.occupation}, {persona.age}{character ? `. ${character.charAt(0).toUpperCase()}${character.slice(1)}` : ''}</p>
		{#if persona.backstory}
			<details>
				<summary class="cursor-pointer py-1 text-muted hover:text-on-background">Background</summary>
				<p class="mt-1 break-words">{persona.backstory}</p>
			</details>
		{/if}
		{#if agent?.current_plan}
			<p class="break-words"><span class="text-muted">Latest plan:</span> {agent.current_plan.goal} ({agent.current_plan.current_step})</p>
		{/if}
	</div>
{/if}

{#if history.length}
	<ol class="mt-4 space-y-4">
		{#each history as { i, step, turn, move } (step)}
			<li class="border-l-2 pl-3 {i === index ? 'border-primary' : 'border-outline'}">
				<button type="button" class="py-1 text-sm font-medium hover:text-primary" on:click={() => onStep(i)}>Step {step}</button>
				{#if turn?.feeling}<span class="ml-2 text-sm text-stress">{label(turn.feeling)}</span>{/if}
				{#if move}<p class="text-sm text-primary">{label(move.from)} → {label(move.to)}</p>{/if}
				{#if turn?.action}<p class="mt-1 break-words text-sm text-on-surface">{turn.action}</p>{/if}
				{#if turn?.speech}<p class="mt-1 break-words font-display text-[17px] leading-snug">“{turn.speech}”</p>{/if}
				{#if turn?.thought && !$prefs.compactLog}<p class="mt-1 break-words text-sm text-muted">Thinks: {turn.thought}</p>{/if}
			</li>
		{/each}
	</ol>
{:else}
	<p class="mt-4 text-sm text-on-surface">Has not acted yet.</p>
{/if}
