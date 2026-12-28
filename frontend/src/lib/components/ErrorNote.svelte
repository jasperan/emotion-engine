<script lang="ts">
	export let message: string;
	export let onRetry: (() => void) | null = null;
</script>

<div role="alert" class="flex flex-wrap items-center gap-x-4 gap-y-3 rounded-lg border border-danger/50 bg-surface px-4 py-3 text-sm">
	<p class="min-w-0 flex-1 basis-60 break-words">{message}</p>
	{#if onRetry}<button type="button" class="btn btn-secondary" on:click={onRetry}>Try again</button>{/if}
	<slot />
</div>
