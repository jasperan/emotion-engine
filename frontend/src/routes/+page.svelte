<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { runs, scenarios, type Run, type Scenario } from '$lib/api';
	import { openingFrame } from '$lib/run-model';
	import { count } from '$lib/format';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';
	import GenerateNote from '$lib/components/GenerateNote.svelte';
	import PlaceMap, { START_COLUMNS } from '$lib/components/PlaceMap.svelte';
	import RunList from '$lib/components/RunList.svelte';

	const PEOPLE = 5;
	const IDEAS = [
		{ name: 'Flash flood', prompt: 'A flash flood hits a coastal village at night. The only bridge is about to go.' },
		{ name: 'Stuck lift', prompt: 'Five strangers are stuck in a lift while smoke spreads through the building.' },
		{ name: 'Water shortage', prompt: 'Neighbours in a small town share a limited water supply during a drought.' }
	];

	let prompt = '';
	let generating = false;
	let generateError = '';
	let promptBox: HTMLTextAreaElement;

	let list: Scenario[] | null = null;
	let recent: Run[] = [];
	let loadError = '';

	// The scene somebody last ran, or else the first in the library.
	$: featured = list?.find((s) => s.id === recent[0]?.scenario_id) ?? list?.[0];
	$: names = Object.fromEntries((list ?? []).map((s) => [s.id, s.name]));
	$: opening = featured && openingFrame(featured);

	async function load() {
		loadError = '';
		try {
			[list, recent] = await Promise.all([scenarios.list(), runs.list()]);
		} catch (e) {
			loadError = (e as Error).message;
		}
	}

	async function generate() {
		if (!prompt.trim() || generating) return;
		generating = true;
		generateError = '';
		try {
			const { scenario } = await scenarios.generate({ prompt: prompt.trim(), persona_count: PEOPLE, save_to_file: false });
			// Generating only returns the scene; it is in the library once it is created.
			const created = await scenarios.create(scenario);
			await goto(`/scenarios/${created.id}`);
		} catch (e) {
			generateError = (e as Error).message;
		} finally {
			generating = false;
		}
	}

	onMount(() => {
		setHeader({ title: 'Simulation lab' });
		load();
		return resetHeader;
	});
</script>

<svelte:head>
	<title>EmotionSim</title>
	<meta name="description" content="Put a group of people played by a language model in a disaster and follow what each of them does, step by step." />
</svelte:head>

<div class="grid gap-x-10 gap-y-8 xl:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
	<div class="min-w-0 xl:pt-6">
		<h1 class="font-display text-[34px] font-medium leading-[1.12] tracking-[-0.01em] md:text-[44px]">Put people in a disaster. Watch who does what</h1>
		<p class="mt-4 max-w-[52ch] text-on-surface">
			A language model plays every person, each with their own character. Follow them step by step.
		</p>

		<form class="mt-8" on:submit|preventDefault={generate}>
			<label for="prompt" class="label">Describe a scene of your own</label>
			<textarea
				id="prompt"
				bind:this={promptBox}
				bind:value={prompt}
				class="input"
				rows="4"
				disabled={generating}
				aria-describedby="prompt-hint"
				on:keydown={(e) => {
					if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) generate();
				}}
			></textarea>
			<p id="prompt-hint" class="hint">
				Or try
				{#each IDEAS as idea, i}{i ? ', ' : ''}<button type="button" class="link" disabled={generating} on:click={() => { prompt = idea.prompt; promptBox.focus(); }}>{idea.name.toLowerCase()}</button>{/each}
			</p>
			<div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-3">
				<button type="submit" class="btn btn-primary" disabled={generating || !prompt.trim()}>{generating ? 'Writing the scene' : `Create it with ${PEOPLE} people`}</button>
				{#if generating}
					<div class="min-w-0 flex-1 basis-60"><GenerateNote /></div>
				{:else}
					<a href="/scenarios/generate" class="link text-sm">More options</a>
				{/if}
			</div>
			{#if generateError}<div class="mt-4"><ErrorNote message={generateError} /></div>{/if}
		</form>
	</div>

	<section class="min-w-0" aria-label="A scene from the library">
		{#if loadError}
			<ErrorNote message={loadError} onRetry={load} />
		{:else if !list}
			<div role="status" class="skeleton h-[460px]"><span class="sr-only">Loading</span></div>
		{:else if featured && opening}
			<div class="card">
				<div class="mb-5 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
					<div class="min-w-0">
						<h2 class="break-words font-display text-xl font-medium">{featured.name}</h2>
						<p class="mt-1 text-sm text-on-surface">Where everybody is before the first step</p>
					</div>
					<a href="/scenarios/{featured.id}" class="btn btn-secondary">Open this scene</a>
				</div>
				<PlaceMap places={featured.config.initial_state?.locations ?? {}} people={opening.people} danger={opening.danger} columns={START_COLUMNS} />
			</div>
			<p class="mt-3 text-sm text-on-surface"><a href="/library" class="link">See all {count(list.length, 'scenario')}</a></p>
		{:else}
			<div class="card text-sm text-on-surface">The library is empty. Describe a scene to begin, or <a class="link" href="/scenarios/new">write one by hand</a>.</div>
		{/if}
	</section>
</div>

{#if recent.length}
	<section class="mt-12" aria-labelledby="recent-title">
		<h2 id="recent-title" class="mb-4 text-base font-medium">Latest runs</h2>
		<RunList runs={recent.slice(0, 4)} {names} />
	</section>
{/if}
