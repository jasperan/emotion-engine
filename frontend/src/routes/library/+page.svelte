<script lang="ts">
	import { onMount } from 'svelte';
	import { runs, scenarios, type Run, type Scenario } from '$lib/api';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';
	import RunList from '$lib/components/RunList.svelte';
	import ScenarioList from '$lib/components/ScenarioList.svelte';

	const RECENT = 10;

	let scenarioList: Scenario[] = [];
	let runList: Run[] = [];
	let loading = true;
	let error = '';
	let showAll = false;

	$: names = Object.fromEntries(scenarioList.map((s) => [s.id, s.name]));

	async function load() {
		loading = true;
		error = '';
		try {
			[scenarioList, runList] = await Promise.all([scenarios.list(), runs.list()]);
		} catch (e) {
			error = (e as Error).message;
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		setHeader({ title: 'Library' });
		load();
		return resetHeader;
	});
</script>

<svelte:head><title>Library | EmotionSim</title></svelte:head>

<div class="flex flex-wrap items-center justify-between gap-4">
	<h1 class="font-display text-[28px] font-medium leading-tight">Library</h1>
	<div class="flex flex-wrap gap-2">
		<a href="/scenarios/new" class="btn btn-primary">New scenario</a>
		<a href="/scenarios/generate" class="btn btn-secondary">Generate one</a>
	</div>
</div>

{#if error}
	<div class="mt-6"><ErrorNote message={error} onRetry={load} /></div>
{:else if loading}
	<div role="status" class="mt-8 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
		<span class="sr-only">Loading the library</span>
		{#each Array(6) as _}<div class="skeleton h-44"></div>{/each}
	</div>
{:else}
	<section class="mt-8" aria-labelledby="runs-title">
		<h2 id="runs-title" class="mb-4 text-base font-medium">Recent runs</h2>
		{#if runList.length}
			<RunList runs={showAll ? runList : runList.slice(0, RECENT)} {names} />
			{#if runList.length > RECENT && !showAll}
				<button type="button" class="btn btn-secondary mt-4" on:click={() => (showAll = true)}>Show all {runList.length}</button>
			{/if}
		{:else}
			<p class="text-sm text-on-surface">No runs yet. Open a scenario below and start one.</p>
		{/if}
	</section>

	<section class="mt-10" aria-labelledby="scenarios-title">
		<h2 id="scenarios-title" class="mb-4 text-base font-medium">Scenarios</h2>
		{#if scenarioList.length}
			<ScenarioList scenarios={scenarioList} />
		{:else}
			<p class="text-sm text-on-surface">No scenarios yet. <a class="link" href="/scenarios/new">Write one</a> or <a class="link" href="/scenarios/generate">generate one</a>.</p>
		{/if}
	</section>
{/if}
