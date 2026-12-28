<script lang="ts">
	import type { Run } from '$lib/api';
	import { formatDate, num } from '$lib/format';
	import RunStatus from './RunStatus.svelte';

	export let runs: Run[];
	/** Scenario names by id. Without it the scenario column is left out. */
	export let names: Record<string, string> | null = null;

	/** Averages are stored when a run finishes, so other runs have none yet. */
	function average(run: Run, key: 'avg_health' | 'avg_stress'): string {
		const value = run.metrics[key];
		return typeof value === 'number' ? num(value) : '';
	}
</script>

<div class="row head hidden pb-2 text-sm text-muted md:grid {names ? 'named' : ''}" aria-hidden="true">
	{#if names}<span>Scenario</span>{/if}
	<span>{names ? 'Started' : 'Run'}</span>
	<span>Status</span>
	<span class="text-right">Steps</span>
	<span class="text-right">End health</span>
	<span class="text-right">End stress</span>
</div>
<ul class="border-t border-outline">
	{#each runs as run (run.id)}
		{@const health = average(run, 'avg_health')}
		{@const stress = average(run, 'avg_stress')}
		<li class="border-b border-outline/50">
			<a href="/runs/{run.id}" class="row grid items-center py-3 text-sm transition-colors duration-150 hover:bg-surface-alt/60 {names ? 'named' : ''}">
				{#if names}<span class="wide min-w-0 break-words font-medium">{run.scenario_name ?? names[run.scenario_id] ?? 'Deleted scenario'}</span>{/if}
				<span class={names ? 'text-on-surface' : 'wide font-medium'}>{formatDate(run.started_at ?? run.created_at)}</span>
				<span><RunStatus status={run.status} /></span>
				<span class="tabular-nums text-on-surface md:text-right"><span class="md:sr-only">Step </span>{run.current_step}</span>
				<span class="tabular-nums md:text-right {health ? '' : 'max-md:hidden'}"><span class="text-muted md:sr-only">End health </span>{health || '–'}</span>
				<span class="tabular-nums md:text-right {stress ? '' : 'max-md:hidden'}"><span class="text-muted md:sr-only">End stress </span>{stress || '–'}</span>
			</a>
		</li>
	{/each}
</ul>

<style>
	.row {
		column-gap: 20px;
		grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr) 80px 96px 96px;
	}
	.row.named {
		grid-template-columns: minmax(0, 2.2fr) minmax(0, 1.1fr) minmax(0, 1fr) 80px 96px 96px;
	}
	@media (max-width: 767px) {
		a.row,
		a.row.named {
			grid-template-columns: 1fr 1fr;
			row-gap: 4px;
		}
		.wide {
			grid-column: 1 / -1;
		}
	}
</style>
