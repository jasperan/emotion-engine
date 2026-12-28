import { writable } from 'svelte/store';

export interface HeaderState {
	title: string;
	breadcrumb?: { label: string; href: string }[];
}

const EMPTY: HeaderState = { title: '' };

export const headerStore = writable<HeaderState>(EMPTY);

export function setHeader(state: HeaderState) {
	headerStore.set(state);
}

export function resetHeader() {
	headerStore.set(EMPTY);
}
