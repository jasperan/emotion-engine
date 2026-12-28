<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { ApiError, runs, scenarios, type Run, type Scenario } from '$lib/api';
	import { openingFrame } from '$lib/run-model';
	import { count, label, num } from '$lib/format';
	import { modelCalls, suggestedSteps } from '$lib/run-options';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';
	import PlaceMap, { START_COLUMNS } from '$lib/components/PlaceMap.svelte';
	import RunList from '$lib/components/RunList.svelte';

	const id = $page.params.id ?? '';

	let scenario: Scenario | null = null;
	let runList: Run[] = [];
	let loadError = '';
	let actionError = '';
	let busy = '';
	let seedText = '';
	let maxSteps: number | null = null;
	let grounded = true;

	$: frame = scenario && openingFrame(scenario);
	$: places = scenario?.config.initial_state?.locations ?? {};
	$: people = scenario?.agent_templates.filter((t) => t.role === 'human') ?? [];
	$: others = scenario?.agent_templates.filter((t) => t.role !== 'human') ?? [];

	async function load() {
		loadError = '';
		try {
			[scenario, runList] = await Promise.all([scenarios.get(id), runs.list(id)]);
			maxSteps = suggestedSteps(scenario.config.max_steps);
			setHeader({ breadcrumb: [{ label: 'Library', href: '/library' }], title: scenario.name });
		} catch (e) {
			loadError =
				e instanceof ApiError && e.status === 404
					? 'There is no scenario with this address. It may have been deleted.'
					: (e as Error).message;
		}
	}

	async function start() {
		const seed = seedText.trim() ? Number(seedText) : undefined;
		if (seed !== undefined && !Number.isSafeInteger(seed)) {
			actionError = 'The seed has to be a whole number.';
			return;
		}
		busy = 'Starting';
		actionError = '';
		try {
			const run = await runs.create({ scenario_id: id, seed, max_steps: maxSteps ?? undefined, grounded });
			await runs.control(run.id, 'start');
			await goto(`/runs/${run.id}`);
		} catch (e) {
			actionError = (e as Error).message;
		} finally {
			busy = '';
		}
	}

	async function remove() {
		const what = runList.length ? `this scenario and its ${count(runList.length, 'run')}` : 'this scenario';
		if (!confirm(`Delete ${what}?`)) return;
		busy = 'Deleting';
		actionError = '';
		try {
			await scenarios.delete(id);
			await goto('/library');
		} catch (e) {
			actionError = (e as Error).message;
		} finally {
			busy = '';
		}
	}

	onMount(() => {
		load();
		return resetHeader;
	});
</script>

<svelte:head><title>{scenario?.name ?? 'Scenario'} | EmotionSim</title></svelte:head>

{#if loadError}
	<ErrorNote message={loadError} onRetry={load}>
		<a href="/library" class="btn btn-secondary">Open the library</a>
	</ErrorNote>
{:else if !scenario || !frame}
	<div role="status" class="space-y-6">
		<span class="sr-only">Loading the scenario</span>
		<div class="skeleton h-24"></div>
		<div class="skeleton h-[420px]"></div>
	</div>
{:else}
	<header class="flex flex-wrap items-start justify-between gap-x-8 gap-y-5">
		<div class="min-w-0 max-w-[70ch] flex-1 basis-80">
			<h1 class="break-words font-display text-[28px] font-medium leading-tight">{scenario.name}</h1>
			{#if scenario.description}<p class="mt-3 whitespace-pre-line break-words text-on-surface">{scenario.description}</p>{/if}
		</div>
		<div class="flex flex-wrap gap-2">
			<a href="/scenarios/{id}/edit" class="btn btn-secondary">Edit</a>
			<button type="button" class="btn btn-danger" disabled={!!busy} on:click={remove}>Delete</button>
		</div>
	</header>

	<form class="card mt-6 grid gap-5" aria-label="Start a run" on:submit|preventDefault={start}>
		<div class="flex flex-wrap items-start gap-x-6 gap-y-4">
			<div>
				<label for="steps" class="label">Steps</label>
				<input id="steps" type="number" min="1" max="10000" required class="input !w-28" bind:value={maxSteps} />
			</div>
			<div class="min-w-0 flex-1 basis-60">
				<label for="seed" class="label">Seed</label>
				<input id="seed" class="input !w-32" inputmode="numeric" placeholder="Random" bind:value={seedText} aria-describedby="seed-hint" />
				<p id="seed-hint" class="hint">
					{grounded
						? 'Two runs with the same seed get the same chance events, and the model gets the seed too.'
						: 'Two runs with the same seed get the same chance events. What the model says can still differ.'}
				</p>
			</div>
		</div>
		<div class="flex items-start gap-3">
			<input id="grounded" type="checkbox" class="mt-1 h-4 w-4 shrink-0" bind:checked={grounded} aria-describedby="grounded-hint" />
			<div>
				<label for="grounded" class="text-sm font-medium">Grounded mode</label>
				<p id="grounded-hint" class="hint max-w-[70ch]">People know only what they can see or hear and can physically help each other; without it, everybody is told everything.</p>
			</div>
		</div>
		<div class="flex flex-wrap items-center gap-x-4 gap-y-2">
			<button type="submit" class="btn btn-primary" disabled={!!busy || !people.length}>{busy || 'Start a run'}</button>
			<p class="text-sm tabular-nums text-on-surface" aria-live="polite">{people.length ? modelCalls(people.length, maxSteps, grounded) : ''}</p>
		</div>
	</form>
	{#if !people.length}<p class="mt-3 text-sm text-hazard">Add at least one person before starting a run.</p>{/if}
	{#if actionError}<div class="mt-4"><ErrorNote message={actionError} /></div>{/if}

	<section class="card mt-6" aria-labelledby="map-title">
		<div class="mb-5 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
			<h2 id="map-title" class="text-base font-medium">How it starts</h2>
			<p class="text-sm tabular-nums text-on-surface">
				{frame.hazard !== null ? `Hazard ${num(frame.hazard)} of 10` : ''}
			</p>
		</div>
		{#if Object.keys(places).length}
			<PlaceMap {places} people={frame.people} danger={frame.danger} columns={START_COLUMNS} />
		{:else}
			<p class="text-sm text-on-surface">No places defined yet. <a class="link" href="/scenarios/{id}/edit">Add some</a>, so people have somewhere to go.</p>
		{/if}
	</section>

	<section class="mt-10" aria-labelledby="runs-title">
		<h2 id="runs-title" class="mb-4 text-base font-medium">Runs</h2>
		{#if runList.length}
			<RunList runs={runList} />
		{:else}
			<p class="text-sm text-on-surface">No runs yet. Start one above.</p>
		{/if}
		<p class="hint max-w-[70ch]">Each run here gets a disaster of its own. For a fair comparison of two, use <code class="font-mono">emotionsim whatif</code> in a terminal.</p>
	</section>

	<section class="mt-10" aria-labelledby="people-title">
		<h2 id="people-title" class="mb-4 text-base font-medium">{count(people.length, 'person', 'people')}</h2>
		{#if people.length}
			<ul class="grid gap-x-8 md:grid-cols-2">
				{#each people as template, i}
					{@const persona = template.persona}
					<li class="border-t border-outline/50 py-4 text-sm">
						<h3 class="break-words font-medium">{frame.people[i].name}</h3>
						{#if persona}
							<p class="mt-1 break-words text-on-surface">{persona.occupation}, {persona.age}{persona.location ? `. Starts at ${label(persona.location).toLowerCase()}` : ''}</p>
							{#if persona.backstory}<p class="mt-2 line-clamp-3 break-words text-muted">{persona.backstory}</p>{/if}
						{/if}
					</li>
				{/each}
			</ul>
		{:else}
			<p class="text-sm text-on-surface">Nobody is in this scene yet.</p>
		{/if}
		{#if others.length}
			<p class="border-t border-outline/50 pt-4 text-sm text-on-surface">Also taking part: {others.map((t) => `${t.name} (${t.role})`).join(', ')}</p>
		{/if}
	</section>
{/if}
