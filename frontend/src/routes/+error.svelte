<script lang="ts">
	import { page } from '$app/stores';
</script>

<svelte:head><title>{$page.status === 404 ? 'Page not found' : 'Something broke'} | EmotionSim</title></svelte:head>

<h1 class="font-display text-[28px] font-medium leading-tight">{$page.status === 404 ? 'There is no page here' : 'This page broke'}</h1>
<p class="mb-6 mt-2 text-on-surface">
	{$page.status === 404 ? 'The address may be mistyped, or the page was removed.' : `Error ${$page.status}: ${$page.error?.message ?? 'unknown'}`}
</p>
<a href="/library" class="btn btn-primary">Open the library</a>
