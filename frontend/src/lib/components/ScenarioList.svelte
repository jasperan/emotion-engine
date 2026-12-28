<script lang="ts">
	import type { Scenario } from '$lib/api';
	import { count, num } from '$lib/format';

	export let scenarios: Scenario[];

	function facts(scenario: Scenario): string {
		const people = scenario.agent_templates.filter((t) => t.role === 'human').length;
		const world = scenario.config.initial_state;
		const parts = [
			count(people, 'person', 'people'),
			count(Object.keys(world?.locations ?? {}).length, 'place')
		];
		if (typeof world?.hazard_level === 'number') parts.push(`hazard ${num(world.hazard_level)} of 10`);
		return parts.join(', ');
	}
</script>

<ul class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
	{#each scenarios as scenario (scenario.id)}
		<li>
			<a href="/scenarios/{scenario.id}" class="card flex h-full flex-col transition-colors duration-150 hover:border-outline hover:bg-surface-alt/60">
				<h3 class="break-words font-display text-lg font-medium leading-snug">{scenario.name}</h3>
				<p class="mb-4 mt-2 line-clamp-3 break-words text-sm text-on-surface">{scenario.description || 'No description'}</p>
				<p class="mt-auto text-sm tabular-nums text-muted">{facts(scenario)}</p>
			</a>
		</li>
	{/each}
</ul>
