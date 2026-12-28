import { writable } from 'svelte/store';
import { browser } from '$app/environment';

const KEY = 'emotionsim.prefs';

export interface Prefs {
	/** Jump to each new step as it finishes. */
	followLive: boolean;
	/** Hide private thoughts in the step log. */
	compactLog: boolean;
}

function load(): Prefs {
	const defaults: Prefs = { followLive: true, compactLog: false };
	if (!browser) return defaults;
	try {
		return { ...defaults, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') };
	} catch {
		return defaults;
	}
}

export const prefs = writable<Prefs>(load());

if (browser) {
	prefs.subscribe((value) => {
		try {
			localStorage.setItem(KEY, JSON.stringify(value));
		} catch {
			// Storage can be blocked; the setting then lasts for this visit only.
		}
	});
}
