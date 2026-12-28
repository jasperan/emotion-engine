<script lang="ts" context="module">
	/** Columns of a map of how a scene starts: few enough to fit beside the form, so that it looks the same on every page. */
	export const START_COLUMNS = 3;
</script>

<script lang="ts">
	import type { Place } from '$lib/api';
	import { HIGH_STRESS, LOW_HEALTH, type Move, type Person } from '$lib/run-model';
	import { label, num } from '$lib/format';
	import { layoutPlaces, linksOf } from '$lib/place-layout';

	export let places: Record<string, Place>;
	export let people: Person[];
	export let moves: Move[] = [];
	/** Keys of the places the hazard has reached. */
	export let danger: string[] = [];
	/** Everybody's position at every step: rows are sized for the fullest one, so nothing jumps. */
	export let history: Person[][] = [];
	export let selected: string | null = null;
	/** Leave out to draw a map that is only looked at. */
	export let onSelect: ((id: string) => void) | null = null;

	const PAD = 12;
	const CHIP = 26;
	const CHIP_GAP = 4;
	const TITLE_LINE = 18;

	/** The most columns to use, however wide the map is. */
	export let columns = 5;

	let width = 0;

	$: gapX = width >= 620 ? 36 : 24;
	$: gapY = width >= 620 ? 44 : 36;
	$: maxCols = Math.min(columns, width >= 1000 ? 5 : width >= 640 ? 4 : width >= 440 ? 3 : 2);
	$: grid = layoutPlaces(places, maxCols);
	$: links = linksOf(places);
	$: colWidth = Math.floor(Math.min(260, (width - gapX * (grid.cols - 1)) / grid.cols));
	$: left = Math.floor((width - colWidth * grid.cols - gapX * (grid.cols - 1)) / 2);

	$: at = groupByPlace(people);
	$: heights = rowHeights(history.length ? history : [people], colWidth, grid.rows);
	$: tops = heights.map((_, row) => heights.slice(0, row).reduce((sum, h) => sum + h + gapY, 0));
	$: height = heights.reduce((sum, h) => sum + h, 0) + gapY * Math.max(0, grid.rows - 1);
	$: troubled = people.some((p) => p.inTrouble);
	$: movedIds = new Set(moves.map((m) => m.personId));
	$: lost = people.filter((p) => !p.place || !(p.place in places));
	$: arrows = moveArrows(moves, boxes);

	interface Box {
		x: number;
		y: number;
		w: number;
		h: number;
	}
	let boxes: Record<string, Box> = {};
	$: boxes = Object.fromEntries(
		Object.entries(grid.cells).map(([key, { col, row }]) => [
			key,
			{ x: left + col * (colWidth + gapX), y: tops[row], w: colWidth, h: heights[row] }
		])
	);

	function groupByPlace(list: Person[]): Map<string, Person[]> {
		const groups = new Map<string, Person[]>();
		for (const person of list) {
			if (!person.place) continue;
			const group = groups.get(person.place);
			if (group) group.push(person);
			else groups.set(person.place, [person]);
		}
		return groups;
	}

	function rowHeights(all: Person[][], w: number, rows: number): number[] {
		const inner = w - PAD * 2 - 2;
		const result = Array<number>(rows).fill(0);
		const grouped = all.map(groupByPlace);
		for (const [key, { row }] of Object.entries(grid.cells)) {
			const titleLines = label(key).length * 7.4 > inner - 20 ? 2 : 1;
			const lines = Math.max(1, ...grouped.map((g) => chipLines(g.get(key) ?? [], inner)));
			const h = PAD * 2 + 2 + titleLines * TITLE_LINE + 8 + lines * (CHIP + CHIP_GAP) - CHIP_GAP;
			result[row] = Math.max(result[row], h);
		}
		return result;
	}

	/** How many lines the name chips wrap to, from a slightly generous width per letter. */
	function chipLines(list: Person[], inner: number): number {
		let lines = 1;
		let used = 0;
		for (const person of list) {
			const w = Math.min(inner, person.short.length * 7.2 + 18 + (person.inTrouble ? 10 : 0));
			if (used && used + CHIP_GAP + w > inner) {
				lines++;
				used = w;
			} else used += (used ? CHIP_GAP : 0) + w;
		}
		return lines;
	}

	const centre = (b: Box) => ({ x: b.x + b.w / 2, y: b.y + b.h / 2 });

	/** Where the line from the centre of `box` towards `to` leaves the box. */
	function edgePoint(box: Box, to: { x: number; y: number }, margin: number) {
		const c = centre(box);
		const dx = to.x - c.x;
		const dy = to.y - c.y;
		const t = Math.min(
			(box.w / 2 + margin) / Math.abs(dx || 1e-6),
			(box.h / 2 + margin) / Math.abs(dy || 1e-6)
		);
		return { x: c.x + dx * t, y: c.y + dy * t };
	}

	function moveArrows(list: Move[], all: Record<string, Box>) {
		const routes = new Map<string, Move>();
		for (const move of list) {
			if (all[move.from] && all[move.to]) routes.set(`${move.from}|${move.to}`, move);
		}
		return [...routes.values()].map(({ from, to }) => ({
			start: edgePoint(all[from], centre(all[to]), 0),
			end: edgePoint(all[to], centre(all[from]), 5)
		}));
	}

	function describe(person: Person): string {
		const parts = [person.name];
		if (person.health !== null) parts.push(`health ${num(person.health)}`);
		if (person.stress !== null) parts.push(`stress ${num(person.stress)}`);
		if (person.inTrouble) parts.push('in trouble');
		if (movedIds.has(person.id)) parts.push('just moved here');
		return parts.join(', ');
	}

	const chipClass = (person: Person, selectedId: string | null, moved: boolean) =>
		selectedId === person.id
			? 'border-primary bg-primary text-on-primary'
			: person.inTrouble
				? 'border-danger bg-surface-alt text-danger'
				: moved
					? 'border-primary bg-surface-alt text-primary'
					: 'border-outline bg-surface-alt text-on-background';
</script>

<div bind:clientWidth={width} class="w-full" style:min-height={width ? null : '320px'}>
	{#if width}
		<div class="relative" style:height="{height}px">
			<svg class="absolute inset-0" {width} {height} aria-hidden="true">
				<defs>
					<marker id="move-head" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto">
						<path d="M0 0 8 4 0 8Z" class="fill-primary" />
					</marker>
				</defs>
				{#each links as link (link.a + link.b)}
					{@const a = edgePoint(boxes[link.a], centre(boxes[link.b]), 0)}
					{@const b = edgePoint(boxes[link.b], centre(boxes[link.a]), 0)}
					<line x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#5a5e6c" stroke-width="1.5" />
					{#if link.oneWay}
						<path
							d="M-4 -4.5 4 0 -4 4.5"
							fill="none"
							stroke="#9194a4"
							stroke-width="1.5"
							transform="translate({(a.x + b.x) / 2} {(a.y + b.y) / 2}) rotate({(Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI})"
						/>
					{/if}
				{/each}
				{#each arrows as { start, end }}
					<line x1={start.x} y1={start.y} x2={end.x} y2={end.y} class="stroke-primary" stroke-width="2.5" marker-end="url(#move-head)" />
				{/each}
			</svg>

			<ul>
				{#each Object.entries(boxes) as [key, box] (key)}
					{@const here = at.get(key) ?? []}
					{@const hit = danger.includes(key)}
					<li
						class="absolute rounded-lg border bg-surface p-3 {hit ? 'border-hazard/70' : here.length ? 'border-[#5a5e6c]' : 'border-outline'}"
						style:left="{box.x}px"
						style:top="{box.y}px"
						style:width="{box.w}px"
						style:height="{box.h}px"
						title={places[key].description}
					>
						<div class="flex items-start justify-between gap-2 text-sm font-medium leading-[18px] {hit ? 'text-hazard' : here.length ? 'text-on-background' : 'text-muted'}">
							<span class="line-clamp-2">{label(key)}</span>
							{#if here.length > 1}<span class="tabular-nums text-muted">{here.length}</span>{/if}
						</div>
						{#if here.length}
							<ul class="mt-2 flex flex-wrap gap-1">
								{#each here as person (person.id)}
									{@const look = chipClass(person, selected, movedIds.has(person.id))}
									<li class="max-w-full">
										<svelte:element
											this={onSelect ? 'button' : 'span'}
											type={onSelect ? 'button' : undefined}
											role={onSelect ? 'button' : undefined}
											class="chip flex h-[26px] max-w-full items-center gap-1 rounded-md border px-2 text-xs font-medium {look}"
											aria-pressed={onSelect ? selected === person.id : undefined}
											aria-label={onSelect ? describe(person) : undefined}
											title={describe(person)}
											on:click={() => onSelect?.(person.id)}
										>
											<span class="truncate">{person.short}</span>
											{#if person.inTrouble}<span aria-hidden="true" class="font-semibold">!</span>{#if !onSelect}<span class="sr-only">, in trouble</span>{/if}{/if}
										</svelte:element>
									</li>
								{/each}
							</ul>
						{:else}
							<p class="mt-2 text-xs leading-[26px] text-muted">Nobody</p>
						{/if}
						{#if hit}<span class="sr-only">In danger</span>{/if}
					</li>
				{/each}
			</ul>
		</div>
		{#if danger.length || troubled || onSelect || links.some((l) => l.oneWay)}
			<ul class="mt-4 flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted" aria-hidden="true">
				{#if danger.length || onSelect}<li class="flex items-center gap-2"><span class="h-3 w-4 rounded-sm border border-hazard"></span>Reached by the hazard</li>{/if}
				{#if troubled}<li class="flex items-center gap-2"><span class="shrink-0 rounded border border-danger px-1 text-xs font-medium text-danger">Name !</span>In trouble: health {LOW_HEALTH} or below, or stress {HIGH_STRESS} or above</li>{/if}
				{#if onSelect}<li class="flex items-center gap-2"><svg width="20" height="8"><path d="M0 4h14" class="stroke-primary" stroke-width="2.5" /><path d="M12 0l8 4-8 4z" class="fill-primary" /></svg>Walked there in this step</li>{/if}
				{#if links.some((l) => l.oneWay)}<li class="flex items-center gap-2"><svg width="20" height="10" fill="none" class="stroke-muted" stroke-width="1.5"><path d="M0 5h20M7 1l5 4-5 4" /></svg>One way only</li>{/if}
			</ul>
		{/if}
		{#if lost.length}
			<p class="mt-4 text-sm text-on-surface">Not at a known place: {lost.map((p) => p.short).join(', ')}</p>
		{/if}
	{/if}
</div>

<style>
	button.chip:hover {
		border-color: theme('colors.primary');
	}
</style>
