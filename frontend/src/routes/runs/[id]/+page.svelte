<script lang="ts">
	import { page } from '$app/stores';
	import RunView from '$lib/components/RunView.svelte';
</script>

<!-- Keyed: going from one run to another starts over instead of mixing the two. -->
{#key $page.params.id}
	<RunView runId={$page.params.id ?? ''} />
{/key}
