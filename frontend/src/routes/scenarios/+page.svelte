<script lang="ts">
	import { onMount } from 'svelte';
	import { scenarios, type Scenario } from '$lib/api';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';
	import ScenarioList from '$lib/components/ScenarioList.svelte';

	let list: Scenario[] = [];
	let loading = true;
	let error = '';

	async function load() {
		loading = true;
		error = '';
		try {
			list = await scenarios.list();
		} catch (e) {
			error = (e as Error).message;
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		setHeader({ breadcrumb: [{ label: 'Library', href: '/library' }], title: 'Scenarios' });
		load();
		return resetHeader;
	});
</script>

<svelte:head><title>Scenarios | EmotionSim</title></svelte:head>

<div class="mb-8 flex flex-wrap items-center justify-between gap-4">
	<h1 class="font-display text-[28px] font-medium leading-tight">Scenarios</h1>
	<div class="flex flex-wrap gap-2">
		<a href="/scenarios/new" class="btn btn-primary">New scenario</a>
		<a href="/scenarios/generate" class="btn btn-secondary">Generate one</a>
	</div>
</div>

{#if error}
	<ErrorNote message={error} onRetry={load} />
{:else if loading}
	<div role="status" class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
		<span class="sr-only">Loading scenarios</span>
		{#each Array(6) as _}<div class="skeleton h-44"></div>{/each}
	</div>
{:else if list.length}
	<ScenarioList scenarios={list} />
{:else}
	<p class="text-sm text-on-surface">No scenarios yet. <a class="link" href="/scenarios/new">Write one</a> or <a class="link" href="/scenarios/generate">generate one</a>.</p>
{/if}
