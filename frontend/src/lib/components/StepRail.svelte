<script lang="ts">
	import { onDestroy } from 'svelte';
	import type { Frame } from '$lib/run-model';
	import { count, num } from '$lib/format';

	export let frames: Frame[];
	export let index: number;
	/** The run can still add steps. */
	export let live: boolean;
	export let following: boolean;
	export let onSelect: (index: number) => void;

	const HEIGHT = 76;
	const PLAY_MS = 900;
	// The slider thumb is 16px wide, so its centre travels from 8 to width - 8.
	const INSET = 8;

	let width = 0;
	let player: number | undefined;

	$: last = frames.length - 1;
	$: frame = frames[index];
	$: x = (i: number) => INSET + (last > 0 ? (i / last) * (width - INSET * 2) : 0);
	$: hazardPath = steppedPath(frames.map((f) => f.hazard), x);
	$: stressPath = linePath(frames.map((f) => f.avgStress), x);
	$: healthPath = linePath(frames.map((f) => f.avgHealth), x);
	$: if (player && index >= last) stopPlaying();

	const y = (value: number) => 4 + (1 - value / 10) * (HEIGHT - 16);

	function linePath(values: (number | null)[], at: (i: number) => number): string {
		return values
			.map((v, i) => (v === null ? '' : `${i && values[i - 1] !== null ? 'L' : 'M'}${at(i)} ${y(v)}`))
			.join('');
	}

	function steppedPath(values: (number | null)[], at: (i: number) => number): string {
		return values
			.map((v, i) => (v === null ? '' : i && values[i - 1] !== null ? `H${at(i)}V${y(v)}` : `M${at(i)} ${y(v)}`))
			.join('');
	}

	function stopPlaying() {
		clearInterval(player);
		player = undefined;
	}

	function togglePlay() {
		if (player) return stopPlaying();
		if (index >= last) onSelect(0);
		player = window.setInterval(() => onSelect(Math.min(index + 1, last)), PLAY_MS);
	}

	function choose(i: number) {
		stopPlaying();
		onSelect(Math.max(0, Math.min(last, i)));
	}

	onDestroy(stopPlaying);

	$: valueText = [
		frame.step === 0 ? 'Before the start' : `Step ${frame.step}`,
		frame.hazard !== null && `hazard ${num(frame.hazard)}`,
		frame.avgStress !== null && `average stress ${num(frame.avgStress)}`,
		frame.avgHealth !== null && `average health ${num(frame.avgHealth)}`,
		frame.moves.length > 0 && count(frame.moves.length, 'person moved', 'people moved')
	]
		.filter(Boolean)
		.join(', ');
</script>

<div>
	<div class="flex flex-wrap items-center gap-x-1 gap-y-2">
		<button type="button" class="btn-icon -ml-3" aria-label="Previous step" disabled={index === 0} on:click={() => choose(index - 1)}>
			<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10 3 5 8l5 5" /></svg>
		</button>
		<button type="button" class="btn-icon" aria-label={player ? 'Pause playback' : 'Play the steps back'} disabled={last < 1} on:click={togglePlay}>
			<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
				{#if player}<path d="M4 3h3v10H4zM9 3h3v10H9z" />{:else}<path d="M4.5 2.5v11l9-5.5z" />{/if}
			</svg>
		</button>
		<button type="button" class="btn-icon" aria-label="Next step" disabled={index >= last} on:click={() => choose(index + 1)}>
			<svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="m6 3 5 5-5 5" /></svg>
		</button>
		<p class="ml-2 font-medium tabular-nums">
			{frame.step === 0 ? 'Before the start' : `Step ${frame.step}`}
		</p>
		{#if live && !following}
			<button type="button" class="btn btn-secondary ml-2" on:click={() => choose(last)}>Back to live</button>
		{/if}
	</div>
	<div class="mt-2">
		<dl class="flex flex-wrap gap-x-5 gap-y-1 text-sm text-on-surface">
			{#each [{ name: 'Hazard', value: frame.hazard, colour: 'bg-hazard' }, { name: 'Average stress', value: frame.avgStress, colour: 'bg-stress' }, { name: 'Average health', value: frame.avgHealth, colour: 'bg-health' }] as item}
				{#if item.value !== null}
					<div class="flex items-center gap-2">
						<span aria-hidden="true" class="h-[3px] w-3 rounded-full {item.colour}"></span>
						<dt>{item.name}</dt>
						<dd class="min-w-[2ch] font-medium tabular-nums text-on-background">{num(item.value)}</dd>
					</div>
				{/if}
			{/each}
		</dl>
	</div>

	<div class="relative mt-3" bind:clientWidth={width}>
		<svg class="block" {width} height={HEIGHT} aria-hidden="true">
			{#each [0, 5, 10] as value}
				<line x1={INSET} x2={width - INSET} y1={y(value)} y2={y(value)} class="stroke-outline" stroke-width="1" stroke-dasharray={value === 5 ? '2 4' : undefined} />
			{/each}
			{#each frames as f, i}
				{#if f.moves.length}
					<rect x={x(i) - 1.5} y={HEIGHT - 8} width="3" height="8" rx="1" class="fill-primary" />
				{/if}
			{/each}
			<path d={hazardPath} fill="none" class="stroke-hazard" stroke-width="2" />
			<path d={healthPath} fill="none" class="stroke-health" stroke-width="2" stroke-linejoin="round" />
			<path d={stressPath} fill="none" class="stroke-stress" stroke-width="2" stroke-linejoin="round" />
			<line x1={x(index)} x2={x(index)} y1="0" y2={HEIGHT} class="stroke-on-background" stroke-width="1" />
		</svg>
		<input
			type="range"
			min="0"
			max={last}
			step="1"
			value={index}
			disabled={last < 1}
			aria-label="Step"
			aria-valuetext={valueText}
			on:input={(e) => choose(Number(e.currentTarget.value))}
		/>
	</div>
	<div class="mt-1 flex justify-between text-xs tabular-nums text-muted">
		<span>{frames[0].step === 0 ? 'Start' : `Step ${frames[0].step}`}</span>
		{#if frames.some((f) => f.moves.length)}
			<span class="flex items-center gap-2"><span aria-hidden="true" class="h-2 w-[3px] rounded-sm bg-primary"></span>Somebody moved</span>
		{/if}
		<span>Step {frames[last].step}</span>
	</div>
</div>

<style>
	/* The slider lies over the chart: pointing anywhere in the chart picks that step. */
	input[type='range'] {
		position: absolute;
		inset: 0;
		width: 100%;
		height: 100%;
		margin: 0;
		appearance: none;
		background: transparent;
		cursor: pointer;
		border-radius: 4px;
	}
	input[type='range']::-webkit-slider-runnable-track {
		height: 100%;
	}
	input[type='range']::-moz-range-track {
		height: 100%;
		background: transparent;
	}
	input[type='range']::-webkit-slider-thumb {
		appearance: none;
		width: 16px;
		height: 100%;
		background: transparent;
	}
	input[type='range']::-moz-range-thumb {
		width: 16px;
		height: 100%;
		border: 0;
		background: transparent;
	}
</style>
