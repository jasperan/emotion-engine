<script lang="ts">
	import { onDestroy } from 'svelte';

	let seconds = 0;
	const timer = window.setInterval(() => seconds++, 1000);
	onDestroy(() => clearInterval(timer));
</script>

<p class="text-sm text-on-surface">
	<span role="status">The language model is writing the scene. Local models can take a few minutes; keep this page open.</span>
	<span class="tabular-nums text-muted">{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</span>
</p>
