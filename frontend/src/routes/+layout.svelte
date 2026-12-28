<script lang="ts">
	import '../app.css';
	import { tick } from 'svelte';
	import { afterNavigate } from '$app/navigation';
	import { page } from '$app/stores';
	import { headerStore } from '$lib/stores/header';

	let menuOpen = false;
	let menuButton: HTMLButtonElement;
	let sidebar: HTMLElement;
	let scroller: HTMLElement;

	const NAV = [
		{ href: '/', name: 'Simulation lab', also: [] },
		{ href: '/library', name: 'Library', also: ['/scenarios', '/runs'] },
		{ href: '/settings', name: 'Settings', also: [] }
	];

	$: path = $page.url.pathname;
	$: isCurrent = (item: (typeof NAV)[number]) =>
		path === item.href || [item.href, ...item.also].some((p) => p !== '/' && path.startsWith(p));

	afterNavigate(({ from, to }) => {
		menuOpen = false;
		// The page scrolls inside <main>, where the browser does not reset it.
		if (from && from.url.pathname !== to?.url.pathname) scroller.scrollTo(0, 0);
	});

	async function toggleMenu() {
		menuOpen = !menuOpen;
		await tick();
		if (menuOpen) sidebar.querySelector('a')?.focus();
	}

	function closeMenu() {
		menuOpen = false;
		menuButton.focus();
	}
</script>

<svelte:window on:keydown={(e) => e.key === 'Escape' && menuOpen && closeMenu()} />

<a href="#main-content" class="btn btn-primary fixed left-4 top-2 z-50 -translate-y-20 focus:translate-y-0">Skip to content</a>

<div class="flex h-dvh overflow-hidden">
	{#if menuOpen}
		<button type="button" class="fixed inset-0 z-30 bg-black/60 md:hidden" aria-label="Close menu" tabindex="-1" on:click={closeMenu}></button>
	{/if}

	<aside
		bind:this={sidebar}
		class="fixed inset-y-0 left-0 z-40 flex w-60 flex-col border-r border-outline/50 bg-surface transition-transform duration-200 ease-out md:visible md:relative md:translate-x-0 {menuOpen ? 'visible translate-x-0' : 'invisible -translate-x-full'}"
	>
		<a href="/" class="flex h-14 items-center gap-3 px-6 font-medium">
			<svg aria-hidden="true" width="20" height="20" viewBox="0 0 20 20"><path d="M4 14 10 4l7 9" fill="none" stroke="currentColor" stroke-width="1.5" class="text-primary" /><g class="fill-primary"><circle cx="4" cy="14" r="3" /><circle cx="10" cy="4" r="3" /></g><circle cx="17" cy="13" r="3" class="fill-hazard" /></svg>
			EmotionSim
		</a>
		<nav class="space-y-1 px-3 py-4" aria-label="Main">
			{#each NAV as item}
				<a
					href={item.href}
					aria-current={isCurrent(item) ? 'page' : undefined}
					class="flex min-h-[40px] items-center rounded-lg px-3 text-sm transition-colors duration-150 {isCurrent(item) ? 'bg-surface-alt text-on-background' : 'text-on-surface hover:bg-surface-alt/60 hover:text-on-background'}"
				>
					{item.name}
				</a>
			{/each}
		</nav>
	</aside>

	<div class="flex min-w-0 flex-1 flex-col">
		<div class="flex h-14 shrink-0 items-center gap-2 border-b border-outline/50 px-4 md:px-6">
			<button
				type="button"
				bind:this={menuButton}
				class="btn-icon -ml-2 md:hidden"
				aria-label="Menu"
				aria-expanded={menuOpen}
				on:click={toggleMenu}
			>
				<svg aria-hidden="true" width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M3 6h14M3 10h14M3 14h14" /></svg>
			</button>
			{#if $headerStore.breadcrumb}
				<nav aria-label="Breadcrumb" class="min-w-0">
					<ol class="flex items-center gap-2 text-sm text-on-surface">
						{#each $headerStore.breadcrumb as crumb, i}
							<li class="min-w-0 items-center gap-2 {i === $headerStore.breadcrumb.length - 1 ? 'flex' : 'hidden sm:flex'}">
								<a href={crumb.href} class="truncate py-2 hover:text-on-background">{crumb.label}</a>
								<span aria-hidden="true" class="text-muted">/</span>
							</li>
						{/each}
						<li class="shrink-0 truncate text-on-background" aria-current="page">{$headerStore.title}</li>
					</ol>
				</nav>
			{:else}
				<p class="truncate text-sm">{$headerStore.title}</p>
			{/if}
		</div>

		<main bind:this={scroller} id="main-content" class="relative flex-1 overflow-y-auto" tabindex="-1">
			<div class="mx-auto max-w-[1440px] px-4 py-6 md:px-6">
				<slot />
			</div>
		</main>
	</div>
</div>
