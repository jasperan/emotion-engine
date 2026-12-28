// Puts the places of a scene on a grid so that linked places sit next to each
// other and links do not run underneath a third place. Deterministic: the same
// scene is always drawn the same way.
import type { Place } from './api';

export interface Link {
	a: string;
	b: string;
	/** Set when only `a` lists `b` as nearby: people can walk a -> b, not back. */
	oneWay: boolean;
}

export interface Cell {
	col: number;
	row: number;
}

export interface GridLayout {
	cols: number;
	rows: number;
	cells: Record<string, Cell>;
}

export function linksOf(places: Record<string, Place>): Link[] {
	const links = new Map<string, Link>();
	for (const [from, place] of Object.entries(places)) {
		for (const to of place.nearby ?? []) {
			if (to === from || !(to in places)) continue;
			const back = links.get(`${to}|${from}`);
			if (back) back.oneWay = false;
			else links.set(`${from}|${to}`, { a: from, b: to, oneWay: true });
		}
	}
	return [...links.values()];
}

const STARTS = 14;

export function layoutPlaces(places: Record<string, Place>, maxCols: number): GridLayout {
	const keys = Object.keys(places);
	const n = keys.length;
	const index = new Map(keys.map((key, i) => [key, i]));
	const links = linksOf(places).map(({ a, b }): [number, number] => [
		index.get(a) as number,
		index.get(b) as number
	]);

	let best: { cost: number; cols: number; at: number[] } | null = null;
	for (let cols = Math.min(2, n, maxCols); cols <= Math.min(maxCols, n); cols++) {
		const rows = Math.ceil(n / cols);
		// A wide map reads better than a tall one, and unused cells are wasted space.
		const shapeCost = Math.max(0, rows - cols) * 3 + (cols * rows - n) * 0.4;
		const found = arrange(n, cols, rows, links);
		if (!best || found.cost + shapeCost < best.cost) {
			best = { cost: found.cost + shapeCost, cols, at: found.at };
		}
	}
	if (!best) return { cols: 1, rows: 0, cells: {} };

	const { cols, at } = best;
	return {
		cols,
		rows: Math.ceil(n / cols),
		cells: Object.fromEntries(
			keys.map((key, i) => [key, { col: at[i] % cols, row: Math.floor(at[i] / cols) }])
		)
	};
}

/** Swap places between cells until no swap helps, from several fixed starts. */
function arrange(n: number, cols: number, rows: number, links: [number, number][]) {
	const size = cols * rows;
	const random = seeded(n * 31 + cols);
	let best = { cost: Infinity, at: [] as number[] };
	const starts = n > 14 ? 3 : STARTS;

	for (let start = 0; start < starts; start++) {
		// cellOf[i] is the cell of place i; indexes from n up are the empty cells.
		const cellOf = Array.from({ length: size }, (_, i) => i);
		if (start > 0) {
			for (let i = size - 1; i > 0; i--) {
				const j = Math.floor(random() * (i + 1));
				[cellOf[i], cellOf[j]] = [cellOf[j], cellOf[i]];
			}
		}
		let cost = costOf(cellOf, n, cols, links);
		for (let improved = true; improved; ) {
			improved = false;
			for (let i = 0; i < n; i++) {
				for (let j = i + 1; j < size; j++) {
					[cellOf[i], cellOf[j]] = [cellOf[j], cellOf[i]];
					const next = costOf(cellOf, n, cols, links);
					if (next < cost - 1e-9) {
						cost = next;
						improved = true;
					} else {
						[cellOf[i], cellOf[j]] = [cellOf[j], cellOf[i]];
					}
				}
			}
		}
		if (cost < best.cost) best = { cost, at: cellOf.slice(0, n) };
	}
	return best;
}

function costOf(at: number[], n: number, cols: number, links: [number, number][]): number {
	let cost = 0;
	for (let i = 0; i < links.length; i++) {
		const [a, b] = links[i];
		const ax = at[a] % cols;
		const ay = Math.floor(at[a] / cols);
		const bx = at[b] % cols;
		const by = Math.floor(at[b] / cols);
		cost += Math.hypot(ax - bx, ay - by) * 2;

		for (let k = 0; k < n; k++) {
			if (k === a || k === b) continue;
			if (distance(at[k] % cols, Math.floor(at[k] / cols), ax, ay, bx, by) < 0.4) cost += 12;
		}
		for (let j = i + 1; j < links.length; j++) {
			const [c, d] = links[j];
			if (a === c || a === d || b === c || b === d) continue;
			const cx = at[c] % cols;
			const cy = Math.floor(at[c] / cols);
			const dx = at[d] % cols;
			const dy = Math.floor(at[d] / cols);
			if (
				side(ax, ay, bx, by, cx, cy) * side(ax, ay, bx, by, dx, dy) < 0 &&
				side(cx, cy, dx, dy, ax, ay) * side(cx, cy, dx, dy, bx, by) < 0
			) {
				cost += 4;
			}
		}
	}
	return cost;
}

/** Which side of the line 1-2 the point 3 lies on. */
function side(x1: number, y1: number, x2: number, y2: number, x3: number, y3: number): number {
	return Math.sign((x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1));
}

function distance(px: number, py: number, ax: number, ay: number, bx: number, by: number): number {
	const lengthSquared = (bx - ax) ** 2 + (by - ay) ** 2;
	const t = Math.max(
		0,
		Math.min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / lengthSquared)
	);
	return Math.hypot(px - (ax + t * (bx - ax)), py - (ay + t * (by - ay)));
}

function seeded(seed: number): () => number {
	let state = seed;
	return () => {
		state = (state * 1664525 + 1013904223) % 4294967296;
		return state / 4294967296;
	};
}
