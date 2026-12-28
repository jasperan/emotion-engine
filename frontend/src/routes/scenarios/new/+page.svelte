<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { scenarios, type ScenarioInput } from '$lib/api';
	import { emptyDraft } from '$lib/scenario-draft';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ScenarioForm from '$lib/components/ScenarioForm.svelte';

	const draft = emptyDraft();

	async function create(data: ScenarioInput) {
		const scenario = await scenarios.create(data);
		await goto(`/scenarios/${scenario.id}`);
	}

	onMount(() => {
		setHeader({ breadcrumb: [{ label: 'Library', href: '/library' }], title: 'New scenario' });
		return resetHeader;
	});
</script>

<svelte:head><title>New scenario | EmotionSim</title></svelte:head>

<h1 class="font-display text-[28px] font-medium leading-tight">New scenario</h1>
<p class="mb-6 mt-2 text-on-surface">To start from something that works, open a scenario in the <a class="link" href="/library">library</a> and save a changed copy.</p>

<ScenarioForm {draft} cancelHref="/library" actions={[{ label: 'Create scenario', run: create }]} />
