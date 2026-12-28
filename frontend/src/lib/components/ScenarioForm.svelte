<script lang="ts">
	import { beforeNavigate } from '$app/navigation';
	import type { ScenarioInput } from '$lib/api';
	import { openingFrame } from '$lib/run-model';
	import { USUAL_STEPS } from '$lib/run-options';
	import { hasEnvironment, newPersona, newUid, problems, toScenario, type Draft, type PersonDraft } from '$lib/scenario-draft';
	import ErrorNote from './ErrorNote.svelte';
	import PersonDialog from './PersonDialog.svelte';
	import PlaceMap, { START_COLUMNS } from './PlaceMap.svelte';

	export let draft: Draft;
	/** Each button saves the scenario its own way; the first one is the main action. */
	export let actions: { label: string; run: (data: ScenarioInput) => Promise<void> }[];
	export let cancelHref: string;

	let busy = '';
	let error = '';
	let blockers: string[] = [];
	let summary: HTMLElement;
	let editing: { draft: PersonDraft; isNew: boolean } | null = null;

	const before = JSON.stringify(toScenario(draft));
	let saved = false;

	$: preview = toScenario(draft);
	$: opening = openingFrame(preview);
	$: placeNames = new Map(draft.places.map((p) => [p.uid, p.name || 'Unnamed place']));
	$: if (blockers.length) blockers = problems(draft);

	beforeNavigate(({ cancel, willUnload }) => {
		if (saved || JSON.stringify(toScenario(draft)) === before) return;
		if (willUnload || !confirm('Leave without saving your changes?')) cancel();
	});

	async function submit(action: (typeof actions)[number]) {
		blockers = problems(draft);
		if (blockers.length) {
			summary?.focus();
			return;
		}
		busy = action.label;
		error = '';
		saved = true;
		try {
			await action.run(toScenario(draft));
		} catch (e) {
			saved = false;
			error = (e as Error).message;
		} finally {
			busy = '';
		}
	}

	function addPlace() {
		draft.places = [...draft.places, { uid: newUid(), name: '', description: '', nearby: [], danger: false, key: '', original: {} }];
	}

	function removePlace(uid: number) {
		draft.places = draft.places
			.filter((p) => p.uid !== uid)
			.map((p) => ({ ...p, nearby: p.nearby.filter((n) => n !== uid) }));
		draft.people = draft.people.map((p) => (p.place === uid ? { ...p, place: null } : p));
	}

	/** Paths are walked both ways, so both ends get the link. */
	function toggleLink(a: number, b: number, on: boolean) {
		draft.places = draft.places.map((p) => {
			const other = p.uid === a ? b : p.uid === b ? a : null;
			if (other === null) return p;
			const rest = p.nearby.filter((n) => n !== other);
			return { ...p, nearby: on ? [...rest, other] : rest };
		});
	}

	function addPerson() {
		const model = draft.people[0]?.template;
		editing = {
			isNew: true,
			draft: {
				uid: newUid(),
				place: draft.places[0]?.uid ?? null,
				template: {
					name: '',
					role: 'human',
					model_id: model?.model_id ?? 'qwen3.5:4b',
					provider: model?.provider ?? 'ollama',
					persona: newPersona(),
					goals: []
				}
			}
		};
	}

	function keepPerson(person: PersonDraft) {
		draft.people = editing?.isNew
			? [...draft.people, person]
			: draft.people.map((p) => (p.uid === person.uid ? person : p));
		editing = null;
	}
</script>

<form class="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]" novalidate on:submit|preventDefault={() => submit(actions[0])}>
	<div class="min-w-0 space-y-6">
		<section class="card space-y-4" aria-label="Basics">
			<div>
				<label class="label" for="name">Name</label>
				<input id="name" class="input" bind:value={draft.name} maxlength="255" autocomplete="off" />
			</div>
			<div>
				<label class="label" for="description">What is going on</label>
				<textarea id="description" class="input" rows="5" bind:value={draft.description}></textarea>
			</div>
			<div>
				<label class="label" for="kind">Kind of disaster</label>
				<input id="kind" class="input" bind:value={draft.kind} maxlength="100" autocomplete="off" disabled={!hasEnvironment(draft)} aria-describedby="kind-hint" />
				<p id="kind-hint" class="hint">
					{hasEnvironment(draft)
						? 'For example flood, bushfire or gas leak. The model that plays the environment is told this and the text above.'
						: 'Only the environment uses this, and nobody plays it yet.'}
				</p>
			</div>
			<div class="grid gap-4 sm:grid-cols-2">
				<div>
					<label class="label" for="hazard">Hazard at the start: {draft.hazard} of 10</label>
					<input id="hazard" type="range" min="0" max="10" class="h-10 w-full accent-hazard" bind:value={draft.hazard} />
				</div>
				<div>
					<label class="label" for="steps">Step limit</label>
					<input id="steps" class="input" type="number" min="1" max="10000" bind:value={draft.maxSteps} aria-describedby="steps-hint" />
					<p id="steps-hint" class="hint">When you start a run it suggests {USUAL_STEPS} steps, or this many if that is fewer.</p>
				</div>
			</div>
		</section>

		<section class="card" aria-labelledby="places-title">
			<div class="flex items-center justify-between gap-4">
				<h2 id="places-title" class="text-base font-medium">Places</h2>
				<button type="button" class="btn btn-secondary" on:click={addPlace}>Add a place</button>
			</div>
			{#if draft.places.length}
				<p class="hint">Whoever is in a place in danger loses health every step. Once in danger, a place stays in danger.</p>
				<ul>
					{#each draft.places as place (place.uid)}
						<li class="mt-4 border-t border-outline/50 pt-4">
							<div class="flex items-end gap-2">
								<div class="min-w-0 flex-1">
									<label class="label" for="place-{place.uid}">Place name</label>
									<input id="place-{place.uid}" class="input" bind:value={place.name} autocomplete="off" />
								</div>
								<button type="button" class="btn btn-danger" aria-label="Remove {place.name || 'this place'}" on:click={() => removePlace(place.uid)}>Remove</button>
							</div>
							<label class="label mt-3" for="about-{place.uid}">Description</label>
							<textarea id="about-{place.uid}" class="input" rows="2" bind:value={place.description}></textarea>
							<label class="mt-2 flex min-h-[36px] w-fit items-center gap-2 text-sm font-medium">
								<input type="checkbox" class="h-4 w-4" bind:checked={place.danger} />
								In danger at the start
							</label>
							{#if draft.places.length > 1}
								<fieldset class="mt-3">
									<legend class="text-sm font-medium">People can walk to</legend>
									<div class="mt-1 flex flex-wrap gap-x-4">
										{#each draft.places.filter((p) => p.uid !== place.uid) as other (other.uid)}
											<label class="flex min-h-[36px] items-center gap-2 text-sm text-on-surface">
												<input type="checkbox" class="h-4 w-4" checked={place.nearby.includes(other.uid)} on:change={(e) => toggleLink(place.uid, other.uid, e.currentTarget.checked)} />
												{other.name || 'Unnamed place'}
											</label>
										{/each}
									</div>
								</fieldset>
							{/if}
						</li>
					{/each}
				</ul>
			{:else}
				<p class="mt-3 text-sm text-on-surface">Add the places people can be in and link the ones they can walk between.</p>
			{/if}
		</section>
	</div>

	<div class="min-w-0 space-y-6">
		<section class="card" aria-labelledby="preview-title">
			<h2 id="preview-title" class="mb-5 text-base font-medium">How it starts</h2>
			{#if draft.places.length}
				<PlaceMap places={preview.config.initial_state?.locations ?? {}} people={opening.people} danger={opening.danger} columns={START_COLUMNS} />
			{:else}
				<p class="text-sm text-on-surface">The map appears here once there is a place on it.</p>
			{/if}
		</section>

		<section class="card" aria-labelledby="people-title">
			<div class="flex items-center justify-between gap-4">
				<h2 id="people-title" class="text-base font-medium">People</h2>
				<button type="button" class="btn btn-secondary" on:click={addPerson}>Add somebody</button>
			</div>
			{#if draft.people.length}
				<ul>
					{#each draft.people as person (person.uid)}
						<li class="mt-3 flex items-center gap-2 border-t border-outline/50 pt-3 text-sm">
							<div class="min-w-0 flex-1">
								<p class="break-words font-medium">{person.template.name}</p>
								<p class="break-words text-on-surface">
									{#if person.template.role === 'human'}
										{person.template.persona?.occupation ?? ''}{person.place === null ? '' : `, ${placeNames.get(person.place)}`}
									{:else}
										{person.template.role === 'environment' ? 'Changes the hazard and the world' : 'Steers the scene'}
									{/if}
								</p>
							</div>
							<button type="button" class="btn btn-secondary" aria-label="Edit {person.template.name}" on:click={() => (editing = { draft: person, isNew: false })}>Edit</button>
							<button type="button" class="btn btn-danger" aria-label="Remove {person.template.name}" on:click={() => (draft.people = draft.people.filter((p) => p.uid !== person.uid))}>Remove</button>
						</li>
					{/each}
				</ul>
				{#if !hasEnvironment(draft)}
					<p class="hint">Nobody plays the environment, so the hazard will stay as it starts. Add somebody with that part to change it.</p>
				{/if}
			{/if}
			{#if !draft.people.some((p) => p.template.role === 'human')}
				<p class="mt-3 text-sm text-on-surface">A run needs at least one person.</p>
			{/if}
		</section>
	</div>

	<div class="sticky bottom-0 z-10 -mx-4 border-t border-outline/50 bg-background px-4 py-4 md:-mx-6 md:px-6 xl:col-span-2">
		<div bind:this={summary} tabindex="-1" role="alert" class="outline-none">
			{#if blockers.length}
				<ul class="mb-4 space-y-1 rounded-lg border border-danger/50 bg-surface px-4 py-3 text-sm text-danger">
					{#each blockers as blocker}<li>{blocker}</li>{/each}
				</ul>
			{/if}
		</div>
		{#if error}<div class="mb-4"><ErrorNote message={error} /></div>{/if}
		<div class="flex flex-wrap gap-2">
			{#each actions as action, i}
				<button
					type={i === 0 ? 'submit' : 'button'}
					class="btn {i === 0 ? 'btn-primary' : 'btn-secondary'}"
					disabled={!!busy}
					on:click={i === 0 ? undefined : () => submit(action)}>{busy === action.label ? 'Saving' : action.label}</button
				>
			{/each}
			<a href={cancelHref} class="btn text-on-surface hover:text-on-background">Cancel</a>
		</div>
	</div>
</form>

{#if editing}
	<PersonDialog draft={editing.draft} places={draft.places} isNew={editing.isNew} onSave={keepPerson} onClose={() => (editing = null)} />
{/if}
