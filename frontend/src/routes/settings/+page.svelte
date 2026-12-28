<script lang="ts">
	import { onMount } from 'svelte';
	import { API_BASE, server, type ModelHealth } from '$lib/api';
	import { prefs } from '$lib/stores/prefs';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from '$lib/components/ErrorNote.svelte';

	const PROVIDERS: Record<string, string> = {
		ollama: 'Ollama',
		vllm: 'vLLM',
		openai: 'OpenAI',
		stub: 'Offline mode, canned replies'
	};

	let version = '';
	let model: ModelHealth | null = null;
	let error = '';
	let checking = true;

	async function check() {
		checking = true;
		error = '';
		try {
			[version, model] = await Promise.all([server.info().then((i) => i.version), server.model()]);
		} catch (e) {
			error = (e as Error).message;
		} finally {
			checking = false;
		}
	}

	onMount(() => {
		setHeader({ title: 'Settings' });
		check();
		return resetHeader;
	});
</script>

<svelte:head><title>Settings | EmotionSim</title></svelte:head>

<div class="max-w-[720px]">
	<h1 class="font-display text-[28px] font-medium leading-tight">Settings</h1>

	<section class="card mt-6" aria-labelledby="display-title">
		<h2 id="display-title" class="text-base font-medium">Run page</h2>
		<p class="hint">Kept in this browser.</p>
		<label class="mt-3 flex cursor-pointer items-start gap-3 py-2">
			<input type="checkbox" class="mt-1 h-4 w-4 shrink-0" bind:checked={$prefs.followLive} />
			<span>Follow a run as it happens<span class="block text-sm text-muted">Open on the newest step and move along with each new one.</span></span>
		</label>
		<label class="flex cursor-pointer items-start gap-3 py-2">
			<input type="checkbox" class="mt-1 h-4 w-4 shrink-0" bind:checked={$prefs.compactLog} />
			<span>Shorter step log<span class="block text-sm text-muted">Leave out what people think and do not say.</span></span>
		</label>
	</section>

	<section class="card mt-6" aria-labelledby="server-title">
		<div class="flex items-center justify-between gap-4">
			<h2 id="server-title" class="text-base font-medium">Simulation server</h2>
			<button type="button" class="btn btn-secondary" disabled={checking} on:click={check}>{checking ? 'Checking' : 'Check again'}</button>
		</div>
		{#if error}
			<div class="mt-4"><ErrorNote message={error} /></div>
		{:else}
			<dl class="mt-4 grid grid-cols-[auto_minmax(0,1fr)] gap-x-8 gap-y-3 text-sm" aria-busy={checking}>
				<dt class="text-muted">Address</dt>
				<dd class="break-all">{API_BASE}</dd>
				<dt class="text-muted">Version</dt>
				<dd>{version || 'Checking'}</dd>
				<dt class="text-muted">Language model</dt>
				<dd>{model ? (PROVIDERS[model.provider] ?? model.provider) : 'Checking'}</dd>
				<dt class="text-muted">Model answers</dt>
				<dd class="break-words {model && model.status !== 'healthy' ? 'text-danger' : ''}">
					{#if !model}Checking{:else if model.provider === 'stub'}No model is used{:else if model.status === 'healthy'}Yes{:else}No{model.error ? `: ${model.error}` : ''}{/if}
				</dd>
			</dl>
		{/if}
		<p class="mt-5 text-sm text-muted">
			The model is chosen where the server starts, not here: set <code class="font-mono text-on-surface">LLM_BACKEND</code> and the matching
			<code class="font-mono text-on-surface">OLLAMA_</code>, <code class="font-mono text-on-surface">VLLM_</code> or <code class="font-mono text-on-surface">OPENAI_</code> variables, then restart it.
		</p>
	</section>
</div>
