<script lang="ts">
	import { STATUS_LABEL } from '$lib/format';

	export let status: string;

	const COLOUR: Record<string, string> = {
		running: 'bg-health',
		pausing: 'bg-hazard',
		paused: 'bg-hazard',
		completed: 'bg-primary',
		failed: 'bg-danger'
	};
</script>

<span class="inline-flex items-center gap-2 whitespace-nowrap text-sm">
	<span aria-hidden="true" class="h-2 w-2 rounded-full {COLOUR[status] ?? 'bg-muted'}"></span>
	{STATUS_LABEL[status] ?? status}
</span>
