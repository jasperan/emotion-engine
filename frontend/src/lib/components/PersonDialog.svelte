<script lang="ts">
	import { onMount } from 'svelte';
	import type { AgentTemplate, Persona } from '$lib/api';
	import { newPersona, type PersonDraft, type PlaceDraft } from '$lib/scenario-draft';
	import { TRAITS } from '$lib/traits';

	/** Edited on a copy: nothing changes until it is saved. */
	export let draft: PersonDraft;
	export let places: PlaceDraft[];
	export let isNew: boolean;
	export let onSave: (draft: PersonDraft) => void;
	export let onClose: () => void;

	let dialog: HTMLDialogElement;
	const template: AgentTemplate = structuredClone(draft.template);
	let persona: Persona = { ...newPersona(), ...template.persona };
	let place = draft.place;
	let goals = template.goals.join('\n');

	const ROLES = [
		{ value: 'human', name: 'Person in the scene' },
		{ value: 'environment', name: 'Environment, which changes the hazard and the world' },
		{ value: 'designer', name: 'Director, who steers the scene' }
	];

	onMount(() => dialog.showModal());

	function save() {
		onSave({
			uid: draft.uid,
			place: template.role === 'human' ? place : null,
			template: {
				...template,
				name: template.name.trim(),
				goals: goals.split('\n').map((g) => g.trim()).filter(Boolean),
				persona:
					template.role === 'human'
						? { ...persona, name: template.name.trim(), occupation: persona.occupation.trim() }
						: template.persona
			}
		});
	}
</script>

<dialog
	bind:this={dialog}
	on:close={onClose}
	aria-labelledby="person-title"
	class="m-auto max-h-[90dvh] w-[min(640px,calc(100vw-32px))] rounded-xl border border-outline bg-surface p-0 text-on-background backdrop:bg-black/60"
>
	<form class="p-5 md:p-6" on:submit|preventDefault={save}>
		<h2 id="person-title" class="font-display text-xl font-medium">{isNew ? 'Add somebody' : `Edit ${draft.template.name}`}</h2>

		<div class="mt-5 grid gap-4 md:grid-cols-2">
			<div>
				<label class="label" for="p-name">Name</label>
				<input id="p-name" class="input" bind:value={template.name} required pattern=".*\S.*" autocomplete="off" />
			</div>
			<div>
				<label class="label" for="p-role">Part</label>
				<select id="p-role" class="input" bind:value={template.role}>
					{#each ROLES as role}<option value={role.value}>{role.name}</option>{/each}
				</select>
			</div>

			{#if template.role === 'human'}
				<div>
					<label class="label" for="p-job">Occupation</label>
					<input id="p-job" class="input" bind:value={persona.occupation} required pattern=".*\S.*" autocomplete="off" />
				</div>
				<div>
					<label class="label" for="p-place">Starts at</label>
					<select id="p-place" class="input" bind:value={place} required={places.length > 0}>
						{#if !places.length}<option value={null}>No places yet</option>{/if}
						{#each places as option (option.uid)}<option value={option.uid}>{option.name || 'Unnamed place'}</option>{/each}
					</select>
				</div>
				<div class="grid grid-cols-2 gap-4 md:col-span-2 md:grid-cols-4">
					<div>
						<label class="label" for="p-age">Age</label>
						<input id="p-age" class="input" type="number" min="1" max="120" required bind:value={persona.age} />
					</div>
					<div>
						<label class="label" for="p-sex">Sex</label>
						<select id="p-sex" class="input" bind:value={persona.sex}>
							<option value="female">Female</option>
							<option value="male">Male</option>
							<option value="non-binary">Non-binary</option>
						</select>
					</div>
					<div>
						<label class="label" for="p-health">Health, 0–10</label>
						<input id="p-health" class="input" type="number" min="0" max="10" required bind:value={persona.health} />
					</div>
					<div>
						<label class="label" for="p-stress">Stress, 1–10</label>
						<input id="p-stress" class="input" type="number" min="1" max="10" required bind:value={persona.stress_level} />
					</div>
				</div>
				<div class="md:col-span-2">
					<label class="label" for="p-story">Background</label>
					<textarea id="p-story" class="input" rows="3" bind:value={persona.backstory}></textarea>
				</div>
			{/if}
			<div class="md:col-span-2">
				<label class="label" for="p-goals">Goals, one per line</label>
				<textarea id="p-goals" class="input" rows="3" bind:value={goals}></textarea>
			</div>
		</div>

		{#if template.role === 'human'}
			<fieldset class="mt-5">
				<legend class="text-sm font-medium">Personality</legend>
				<div class="mt-3 grid gap-x-6 gap-y-4 md:grid-cols-2">
					{#each TRAITS as trait}
						<div class="text-sm">
							<div class="flex justify-between">
								<label for="t-{trait.key}">{trait.name}</label>
								<span class="tabular-nums" aria-hidden="true">{persona[trait.key]}</span>
							</div>
							<input
								id="t-{trait.key}"
								type="range"
								min="1"
								max="10"
								class="my-1 h-6 w-full accent-primary"
								bind:value={persona[trait.key]}
								aria-valuetext="{persona[trait.key]} of 10, from {trait.low} to {trait.high}"
							/>
							<div class="flex justify-between text-xs text-muted"><span>{trait.low}</span><span>{trait.high}</span></div>
						</div>
					{/each}
				</div>
			</fieldset>
		{/if}

		<details class="mt-5 text-sm">
			<summary class="cursor-pointer py-1 text-on-surface hover:text-on-background">Language model</summary>
			<label class="label mt-3" for="p-model">Model name, used when the server runs on Ollama</label>
			<input id="p-model" class="input" bind:value={template.model_id} required autocomplete="off" />
		</details>

		<div class="mt-6 flex gap-2">
			<button type="submit" class="btn btn-primary">{isNew ? 'Add to the scene' : 'Keep changes'}</button>
			<button type="button" class="btn btn-secondary" on:click={() => dialog.close()}>Cancel</button>
		</div>
	</form>
</dialog>
