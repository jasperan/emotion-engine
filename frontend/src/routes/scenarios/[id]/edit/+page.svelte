<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { ApiError, scenarios, type ScenarioInput } from '$lib/api';
	import { toDraft, type Draft } from '$lib/scenario-draft';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';
	import ScenarioForm from '$lib/components/ScenarioForm.svelte';

	const id = $page.params.id ?? '';

	let draft: Draft | null = null;
	let originalName = '';
	let loadError = '';

	async function load() {
		loadError = '';
		try {
			const scenario = await scenarios.get(id);
			originalName = scenario.name;
			draft = toDraft(scenario);
			setHeader({
				breadcrumb: [
					{ label: 'Library', href: '/library' },
					{ label: scenario.name, href: `/scenarios/${id}` }
				],
				title: 'Edit'
			});
		} catch (e) {
			loadError =
				e instanceof ApiError && e.status === 404
					? 'There is no scenario with this address. It may have been deleted.'
					: (e as Error).message;
		}
	}

	async function save(data: ScenarioInput) {
		await scenarios.update(id, data);
		await goto(`/scenarios/${id}`);
	}

	async function saveCopy(data: ScenarioInput) {
		const name = data.name === originalName ? `${data.name} (copy)` : data.name;
		const copy = await scenarios.create({ ...data, name });
		await goto(`/scenarios/${copy.id}`);
	}

	onMount(() => {
		load();
		return resetHeader;
	});
</script>

<svelte:head><title>Edit {originalName || 'scenario'} | EmotionSim</title></svelte:head>

<h1 class="font-display text-[28px] font-medium leading-tight">Edit scenario</h1>
<p class="mb-6 mt-2 max-w-[70ch] text-on-surface">Save a copy to keep this version and its runs for comparison. Runs that have already finished keep what they recorded either way.</p>

{#if loadError}
	<ErrorNote message={loadError} onRetry={load}>
		<a href="/library" class="btn btn-secondary">Open the library</a>
	</ErrorNote>
{:else if draft}
	<ScenarioForm
		{draft}
		cancelHref="/scenarios/{id}"
		actions={[
			{ label: 'Save as a copy', run: saveCopy },
			{ label: 'Save changes', run: save }
		]}
	/>
{:else}
	<div role="status" class="grid gap-6 xl:grid-cols-2">
		<span class="sr-only">Loading the scenario</span>
		<div class="skeleton h-96"></div>
		<div class="skeleton h-96"></div>
	</div>
{/if}
