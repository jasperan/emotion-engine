/** `flooded_house` -> `Flooded house` */
export function label(key: string): string {
	const words = key.replace(/[_-]+/g, ' ').trim();
	return words.charAt(0).toUpperCase() + words.slice(1);
}

/** The backend sends UTC times without a zone when it runs on SQLite. */
export function parseDate(value: string): Date {
	return new Date(/(Z|[+-]\d\d:?\d\d)$/.test(value) ? value : `${value}Z`);
}

export function formatDate(value: string): string {
	return parseDate(value).toLocaleString(undefined, {
		month: 'short',
		day: 'numeric',
		hour: '2-digit',
		minute: '2-digit'
	});
}

/** At most one decimal, none when it is whole. */
export function num(value: number): string {
	return String(Math.round(value * 10) / 10);
}

export function count(n: number, one: string, many = `${one}s`): string {
	return `${n} ${n === 1 ? one : many}`;
}

export function list(items: string[]): string {
	if (items.length < 2) return items.join('');
	return `${items.slice(0, -1).join(', ')} and ${items[items.length - 1]}`;
}

export const STATUS_LABEL: Record<string, string> = {
	pending: 'Not started',
	running: 'Running',
	pausing: 'Pausing after this step',
	paused: 'Paused',
	completed: 'Finished',
	cancelled: 'Stopped',
	failed: 'Failed'
};
