<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { goto } from '$app/navigation';
	import { scenarios, type GenerateResponse } from '$lib/api';
	import { openingFrame } from '$lib/run-model';
	import { count } from '$lib/format';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';
	import GenerateNote from '$lib/components/GenerateNote.svelte';
	import PlaceMap, { START_COLUMNS } from '$lib/components/PlaceMap.svelte';

	const ROLES = ['doctor', 'nurse', 'firefighter', 'police', 'teacher', 'child', 'elderly', 'leader', 'student', 'engineer', 'soldier', 'journalist', 'parent', 'scientist'];
	const EXAMPLES = [
		'Earthquake aftermath in a dense city, with emergency responders and trapped residents',
		'Stranded cruise ship with passengers of all ages and running out of water',
		'Train derailment in a remote valley with injured passengers and no phone signal'
	];

	let prompt = '';
	let personaCount = 6;
	let archetypes: string[] = [];
	let saveToFile = false;
	let busy = '';
	let error = '';
	let result: GenerateResponse | null = null;
	let resultTitle: HTMLElement;

	$: frame = result && openingFrame(result.scenario);
	$: places = result?.scenario.config.initial_state?.locations ?? {};
	$: people = result?.scenario.agent_templates.filter((t) => t.role === 'human') ?? [];

	async function generate() {
		if (!prompt.trim()) return;
		busy = 'Writing the scene';
		error = '';
		try {
			result = await scenarios.generate({
				prompt: prompt.trim(),
				persona_count: personaCount,
				archetypes: archetypes.length ? archetypes : undefined,
				save_to_file: saveToFile
			});
			await tick();
			resultTitle.focus();
		} catch (e) {
			error = (e as Error).message;
		} finally {
			busy = '';
		}
	}

	async function keep() {
		if (!result) return;
		busy = 'Adding';
		error = '';
		try {
			const scenario = await scenarios.create(result.scenario);
			await goto(`/scenarios/${scenario.id}`);
		} catch (e) {
			error = (e as Error).message;
		} finally {
			busy = '';
		}
	}

	onMount(() => {
		setHeader({ breadcrumb: [{ label: 'Library', href: '/library' }], title: 'Generate' });
		return resetHeader;
	});
</script>

<svelte:head><title>Generate a scenario | EmotionSim</title></svelte:head>

<div class="max-w-[880px]">
	<h1 class="font-display text-[28px] font-medium leading-tight">Generate a scenario</h1>
	<p class="mb-6 mt-2 text-on-surface">Describe the disaster. The server’s language model writes the places and the people, and you look it over before it is added.</p>

	{#if result && frame}
		<section class="card">
			<h2 bind:this={resultTitle} tabindex="-1" class="break-words font-display text-xl font-medium outline-none">{result.scenario.name}</h2>
			<p class="mb-5 mt-2 break-words text-on-surface">{result.scenario.description}</p>
			{#if Object.keys(places).length}<PlaceMap {places} people={frame.people} danger={frame.danger} columns={START_COLUMNS} />{/if}
			<h3 class="mb-2 mt-6 text-base font-medium">{count(people.length, 'person', 'people')}</h3>
			<ul>
				{#each people as person}
					<li class="border-t border-outline/50 py-3 text-sm">
						<p class="break-words font-medium">{person.name}{#if person.persona}<span class="font-normal text-on-surface">, {person.persona.occupation}, {person.persona.age}</span>{/if}</p>
						{#if person.persona?.backstory}<p class="mt-1 break-words text-muted">{person.persona.backstory}</p>{/if}
					</li>
				{/each}
			</ul>
			{#if result.filepath}<p class="mt-3 break-all text-sm text-muted">Also saved on the server as {result.filepath}</p>{/if}
		</section>
		{#if error}<div class="mt-4"><ErrorNote message={error} /></div>{/if}
		<div class="mt-6 flex flex-wrap gap-2">
			<button type="button" class="btn btn-primary" disabled={!!busy} on:click={keep}>{busy || 'Add to the library'}</button>
			<button type="button" class="btn btn-secondary" disabled={!!busy} on:click={() => (result = null)}>Discard and try again</button>
		</div>
	{:else}
		<form class="card space-y-6" on:submit|preventDefault={generate}>
			<div>
				<label for="prompt" class="label">What happens, and to whom</label>
				<textarea id="prompt" class="input" rows="4" bind:value={prompt} disabled={!!busy}></textarea>
				<div class="mt-2">
					{#each EXAMPLES as example}
						<button type="button" class="link block py-1 text-left text-sm" disabled={!!busy} on:click={() => (prompt = example)}>{example}</button>
					{/each}
				</div>
			</div>

			<div class="max-w-sm">
				<label for="persona-count" class="label">People: {personaCount}</label>
				<input id="persona-count" type="range" min="2" max="12" class="h-8 w-full accent-primary" bind:value={personaCount} disabled={!!busy} />
			</div>

			<fieldset disabled={!!busy}>
				<legend class="label">Who has to be there</legend>
				<p class="text-sm text-muted">Leave all of these off to let the model choose.</p>
				<div class="mt-2 grid grid-cols-2 gap-x-4 sm:grid-cols-4">
					{#each ROLES as role}
						<label class="flex min-h-[36px] items-center gap-2 text-sm capitalize text-on-surface">
							<input type="checkbox" class="h-4 w-4" value={role} bind:group={archetypes} />
							{role}
						</label>
					{/each}
				</div>
			</fieldset>

			<label class="flex min-h-[36px] items-center gap-2 text-sm text-on-surface">
				<input type="checkbox" class="h-4 w-4" bind:checked={saveToFile} disabled={!!busy} />
				Also save it as a JSON file on the server
			</label>

			{#if error}<ErrorNote message={error} />{/if}
			<div class="flex flex-wrap items-center gap-4">
				<button type="submit" class="btn btn-primary" disabled={!!busy || !prompt.trim()}>{busy || 'Generate'}</button>
				{#if busy}<div class="min-w-0 flex-1 basis-60"><GenerateNote /></div>{/if}
			</div>
		</form>
	{/if}
</div>
