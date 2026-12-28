<script lang="ts">
	import { onDestroy, onMount, tick } from 'svelte';
	import { get } from 'svelte/store';
	import { goto, replaceState } from '$app/navigation';
	import { page } from '$app/stores';
	import {
		ApiError,
		runs,
		scenarios,
		server,
		type Agent,
		type EngineStatus,
		type Message,
		type Run,
		type RunScenario,
		type RunStep
	} from '$lib/api';
	import { buildFrames, HIGH_STRESS, LOW_HEALTH, openingFrame, outOfDanger, type Frame } from '$lib/run-model';
	import { count, label, list, num, parseDate } from '$lib/format';
	import { openRunFeed, type FeedEvent, type RunFeed } from '$lib/stores/run-feed';
	import { prefs } from '$lib/stores/prefs';
	import { resetHeader, setHeader } from '$lib/stores/header';
	import ErrorNote from './ErrorNote.svelte';
	import PeopleTable from './PeopleTable.svelte';
	import PersonLog from './PersonLog.svelte';
	import PlaceMap from './PlaceMap.svelte';
	import RunStatus from './RunStatus.svelte';
	import StepLog from './StepLog.svelte';
	import StepRail from './StepRail.svelte';

	export let runId: string;

	const POLL_MS = 4000;
	const MAX_LOG_LINES = 200;

	let run: Run | null = null;
	let engine: EngineStatus | null = null;
	let scenario: RunScenario | null = null;
	/** The scene as it began is lost: nothing was stored with the run and the scenario was edited since. */
	let editedSince = false;
	let agents: Agent[] = [];
	let steps: RunStep[] = [];
	let messages: Message[] = [];
	let serverIsStub = false;

	let loadError = '';
	let syncError = '';
	let actionError = '';
	let busy = '';
	let pauseAsked = false;

	let index = 0;
	let following = get(prefs).followLive;
	let selected: string | null = null;
	let logPanel: HTMLElement;
	let logFrame: HTMLElement;

	// What is happening inside the step that has not finished yet.
	let deciding = '';
	let decided = new Set<string>();
	let output: Record<string, { name: string; text: string }> = {};
	let engineLog: { time: string; event: string; text: string }[] = [];

	let feed: RunFeed | null = null;
	let connected = false;
	let destroyed = false;

	$: status = readStatus(run, engine, pauseAsked);
	$: live = status === 'running' || status === 'pausing' || status === 'paused';
	$: ended = status === 'completed' || status === 'cancelled' || status === 'failed';
	$: opening = scenario && !editedSince ? openingFrame(scenario) : null;
	$: frames = buildFrames(steps, messages, opening);
	$: if (following && frames.length) index = frames.length - 1;
	$: frame = frames[Math.min(index, frames.length - 1)] as Frame | undefined;
	$: places = (steps.length ? steps[steps.length - 1].state_snapshot : scenario?.config.initial_state)?.locations ?? {};
	$: history = frames.map((f) => f.people);
	$: person = frame?.people.find((p) => p.id === selected);
	$: trouble = frame?.people.filter((p) => p.inTrouble) ?? [];
	$: cannedReplies = run?.llm_backend ? run.llm_backend === 'stub' : serverIsStub;
	$: maxSteps = engine?.max_steps ?? run?.max_steps ?? 0;
	$: lastStep = steps.length ? steps[steps.length - 1].step_index : 0;
	$: progress = `${lastStep}${maxSteps >= lastStep ? ` of ${maxSteps}` : ''}`;
	$: if (run) {
		setHeader({
			breadcrumb: [
				{ label: 'Library', href: '/library' },
				{ label: scenario?.name ?? 'Scenario', href: `/scenarios/${run.scenario_id}` }
			],
			title: `Run ${runId.slice(0, 8)}`
		});
	}

	function readStatus(r: Run | null, e: EngineStatus | null, asked: boolean): string {
		if (!r) return 'pending';
		if (r.status !== 'running') return r.status;
		if (e?.status === 'paused') return 'paused';
		return asked ? 'pausing' : 'running';
	}

	let syncing = false;
	let syncAgain = false;

	/** Fetch whatever is new. Calls that arrive during a fetch are folded into one more. */
	async function sync() {
		if (syncing) {
			syncAgain = true;
			return;
		}
		syncing = true;
		try {
			do {
				syncAgain = false;
				const [nextRun, nextEngine, nextAgents, newSteps, newMessages] = await Promise.all([
					runs.get(runId),
					runs.status(runId),
					runs.agents(runId),
					runs.stepsFrom(runId, steps.length),
					runs.messagesFrom(runId, messages.length)
				]);
				run = nextRun;
				engine = nextEngine;
				agents = nextAgents;
				if (newSteps.length) steps = [...steps, ...newSteps];
				if (newMessages.length) messages = [...messages, ...newMessages];
				if (nextEngine.status === 'paused' || nextRun.status !== 'running') pauseAsked = false;
			} while (syncAgain && !destroyed);
			syncError = '';
		} finally {
			syncing = false;
		}
	}

	async function refresh() {
		try {
			await sync();
		} catch (e) {
			syncError = (e as Error).message;
		}
	}

	async function load() {
		loadError = '';
		try {
			await sync();
			if (!run) return;
			const scene = await runs.scenario(runId);
			if (!scene.as_run && run.started_at) {
				const now = await scenarios.get(run.scenario_id);
				editedSince = parseDate(now.updated_at) > parseDate(run.started_at);
			}
			scenario = scene;
		} catch (e) {
			loadError =
				e instanceof ApiError && e.status === 404
					? 'There is no run with this address. It may have been deleted.'
					: (e as Error).message;
			return;
		}
		await tick();
		const wanted = Number($page.url.searchParams.get('step') ?? NaN);
		const found = frames.findIndex((f) => f.step === wanted);
		if (found >= 0) {
			index = found;
			following = false;
		} else index = frames.length - 1;

		if (destroyed) return;
		feed = openRunFeed(runId, onEvent);
		feed.connected.subscribe((value) => {
			// Steps may have finished while the line was down.
			if (value && !connected) refresh();
			connected = value;
		});
		// Only decides whether to show a note, so a failure here changes nothing.
		server.model().then((m) => (serverIsStub = m.provider === 'stub')).catch(() => {});
	}

	function onEvent({ event, data, timestamp }: FeedEvent) {
		if (event === 'ping' || event === 'pong') return;
		if (event === 'token_stream') {
			const id = String(data.agent_id);
			const name = String(data.agent_name);
			deciding = name;
			output[id] = { name, text: ((output[id]?.text ?? '') + String(data.tokens)).slice(-4000) };
			return;
		}
		engineLog = [
			...engineLog.slice(1 - MAX_LOG_LINES),
			{
				time: timestamp ? new Date(timestamp).toLocaleTimeString() : '',
				event: event.replace(/_/g, ' '),
				text: summarise(event, data)
			}
		];
		if (event === 'token_done') {
			decided = new Set([...decided, String(data.agent_id)]);
			if (deciding === data.agent_name) deciding = '';
		} else if (event === 'step_completed' || event.startsWith('run_')) {
			deciding = '';
			decided = new Set();
			output = {};
			refresh();
		}
	}

	function summarise(event: string, data: Record<string, unknown>): string {
		const inner = (data.data ?? data) as Record<string, unknown>;
		const parts = [inner.agent_name, inner.error, inner.content, inner.reason].filter(
			(v) => typeof v === 'string' && v
		);
		if (inner.from && inner.to) parts.push(`${inner.from} to ${inner.to}`);
		if (event === 'token_done') parts.push(`${data.tokens_this_tick} tokens, ${data.latency_ms} ms`);
		else if (typeof inner.step === 'number') parts.push(`step ${inner.step}`);
		return parts.join(', ').slice(0, 240);
	}

	const BUSY_LABEL = {
		start: 'Starting',
		resume: 'Resuming',
		pause: 'Pausing',
		step: 'Running one step',
		stop: 'Stopping'
	};

	async function control(action: keyof typeof BUSY_LABEL) {
		if (action === 'stop' && !confirm('Stop this run? A stopped run cannot be continued.')) return;
		busy = BUSY_LABEL[action];
		actionError = '';
		try {
			await runs.control(runId, action);
			if (action === 'pause') pauseAsked = true;
			if (action === 'start' || action === 'resume' || action === 'step') following = true;
			await refresh();
		} catch (e) {
			actionError = (e as Error).message;
		} finally {
			busy = '';
		}
	}

	async function runAgain() {
		if (!run) return;
		busy = 'Creating the run';
		actionError = '';
		try {
			const next = await runs.create({
				scenario_id: run.scenario_id,
				seed: run.seed ?? undefined,
				max_steps: run.max_steps,
				grounded: run.grounded
			});
			await runs.control(next.id, 'start');
			await goto(`/runs/${next.id}`);
		} catch (e) {
			actionError = (e as Error).message;
			busy = '';
		}
	}

	async function removeRun() {
		if (!run || !confirm('Delete this run and everything recorded in it?')) return;
		busy = 'Deleting';
		try {
			await runs.delete(runId);
			await goto(`/scenarios/${run.scenario_id}`);
		} catch (e) {
			actionError = (e as Error).message;
			busy = '';
		}
	}

	function showStep(next: number) {
		index = next;
		following = live && next === frames.length - 1;
		const url = new URL($page.url);
		if (next === frames.length - 1) url.searchParams.delete('step');
		else url.searchParams.set('step', String(frames[next].step));
		replaceState(url, $page.state);
		logPanel?.scrollTo({ top: 0 });
	}

	async function choosePerson(id: string) {
		selected = selected === id ? null : id;
		logPanel?.scrollTo({ top: 0 });
		await tick();
		// Their story opens in the log, which can be off screen on a phone or from the table.
		if (selected) logFrame.scrollIntoView({ block: 'nearest' });
	}

	let poll: number | undefined;
	onMount(() => {
		setHeader({ breadcrumb: [{ label: 'Library', href: '/library' }], title: `Run ${runId.slice(0, 8)}` });
		load();
		// The feed says when to fetch. Without it, look every few seconds.
		poll = window.setInterval(() => {
			if (run && !connected && status !== 'paused' && !ended) refresh();
		}, POLL_MS);
	});
	onDestroy(() => {
		destroyed = true;
		clearInterval(poll);
		feed?.close();
		resetHeader();
	});

	const troubleReason = (p: Frame['people'][number]) =>
		[
			p.health !== null && p.health <= LOW_HEALTH && `health ${num(p.health)}`,
			p.stress !== null && p.stress >= HIGH_STRESS && `stress ${num(p.stress)}`
		]
			.filter(Boolean)
			.join(', ');

	$: first = frames[0];
	$: final = frames[frames.length - 1];
	$: scores = Object.entries(run?.evaluation?.scores ?? {}).filter(([, v]) => typeof v === 'number');
	$: totalMoves = frames.reduce((sum, f) => sum + f.moves.length, 0);
	$: helped = frames.reduce((sum, f) => sum + f.helped, 0);
	$: tokens = Number(run?.metrics.tokens) || 0;
	$: minutes =
		run?.started_at && run.completed_at
			? (parseDate(run.completed_at).getTime() - parseDate(run.started_at).getTime()) / 60000
			: null;
	const change = (a: number | null | undefined, b: number | null | undefined) =>
		a == null || b == null ? 'Unknown' : num(a) === num(b) ? `${num(b)}, no change` : `${num(a)} → ${num(b)}`;
</script>

<svelte:head><title>{scenario ? `${scenario.name}, run ${runId.slice(0, 8)}` : 'Run'} | EmotionSim</title></svelte:head>

{#if loadError}
	<ErrorNote message={loadError} onRetry={load}>
		<a href="/library" class="btn btn-secondary">Open the library</a>
	</ErrorNote>
{:else if !run || !scenario || !frame}
	<div role="status" class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
		<span class="sr-only">Loading the run</span>
		<div class="skeleton h-16 lg:col-span-2"></div>
		<div class="skeleton h-[560px]"></div>
		<div class="skeleton h-[560px]"></div>
	</div>
{:else}
	<header class="flex flex-wrap items-start justify-between gap-x-6 gap-y-4">
		<div class="min-w-0">
			<h1 class="break-words font-display text-[28px] font-medium leading-tight">{scenario.name}</h1>
			<p class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-on-surface">
				<RunStatus {status} />
				{#if lastStep || maxSteps > 0}
					<span class="tabular-nums">{lastStep ? `Step ${progress}` : `Up to ${count(maxSteps, 'step')}`}</span>
				{/if}
				{#if run.seed !== null}<span class="tabular-nums">Seed {run.seed}</span>{/if}
				{#if run.grounded !== undefined}<span>{run.grounded ? 'Grounded mode' : 'Older mode'}</span>{/if}
				{#if live && !connected}<span class="text-hazard">Live line down, checking every few seconds</span>{/if}
			</p>
			{#if run.grounded !== undefined}
				<p class="mt-2 text-sm text-muted">
					{run.grounded
						? 'People know only what they can see or hear, and can physically help each other.'
						: 'Everybody is told everything, wherever they are, and nobody can physically help.'}
				</p>
			{/if}
		</div>
		<div class="flex flex-wrap items-center gap-2">
			{#if busy}<span role="status" class="mr-2 text-sm text-on-surface">{busy}</span>{/if}
			{#if status === 'pending'}
				<button class="btn btn-primary" disabled={!!busy} on:click={() => control('start')}>Start the run</button>
				<button class="btn btn-danger" disabled={!!busy} on:click={removeRun}>Delete</button>
			{:else if status === 'running' || status === 'pausing'}
				<button class="btn btn-secondary" disabled={!!busy || status === 'pausing'} on:click={() => control('pause')}>Pause</button>
				<button class="btn btn-danger" disabled={!!busy} on:click={() => control('stop')}>Stop</button>
			{:else if status === 'paused'}
				<button class="btn btn-primary" disabled={!!busy} on:click={() => control('resume')}>Resume</button>
				<button class="btn btn-secondary" disabled={!!busy} on:click={() => control('step')}>Run one step</button>
				<button class="btn btn-danger" disabled={!!busy} on:click={() => control('stop')}>Stop</button>
			{:else}
				<button class="btn btn-primary" disabled={!!busy} on:click={runAgain}>Run again</button>
				<a class="btn btn-secondary" href="/scenarios/{run.scenario_id}/edit">Change the scene</a>
				<button class="btn btn-danger" disabled={!!busy} on:click={removeRun}>Delete</button>
			{/if}
		</div>
	</header>

	<div class="mt-4 space-y-3 empty:hidden">
		{#if actionError}<ErrorNote message={actionError} />{/if}
		{#if syncError}<ErrorNote message="{syncError} What you see below is the last known state." onRetry={refresh} />{/if}
	</div>
	{#if cannedReplies}
		<p class="mt-4 text-sm text-hazard">{ended ? 'No language model took part: everybody was given the same canned replies.' : 'No language model is connected: this server answers for everybody with canned replies.'}</p>
	{/if}

	<div class="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
		<div class="min-w-0 space-y-6">
			<section class="card" aria-labelledby="map-title">
				<div class="mb-5">
					<h2 id="map-title" class="text-base font-medium">Where everybody is</h2>
					<p class="mt-1 text-sm">
						{#if trouble.length}
							<span class="font-medium text-danger">In trouble:</span>
							{list(trouble.slice(0, 3).map((p) => `${p.short} (${troubleReason(p)})`).concat(trouble.length > 3 ? [`${trouble.length - 3} more`] : []))}
						{:else}
							<span class="text-on-surface">Nobody is in trouble</span>
						{/if}
					</p>
				</div>
				{#if Object.keys(places).length}
					<PlaceMap {places} people={frame.people} moves={frame.moves} danger={frame.danger} {history} {selected} onSelect={choosePerson} />
				{:else}
					<p class="text-sm text-on-surface">This scene has no places defined, so there is no map to draw.</p>
				{/if}
			</section>

			<section class="card" aria-label="Steps">
				{#if steps.length}
					<StepRail {frames} index={Math.min(index, frames.length - 1)} {live} {following} onSelect={showStep} />
				{:else}
					<p class="text-sm text-on-surface">
						{live ? 'The first step is being worked out. It shows up here as soon as it ends.' : ended ? 'This run ended before its first step was finished.' : 'Nothing has happened yet. Start the run and each step lands here, so you can go back through them.'}
					</p>
				{/if}
			</section>
		</div>

		<div bind:this={logFrame} class="log-frame min-w-0 scroll-my-6">
			<section class="log card flex flex-col p-0" aria-labelledby="log-title">
				<div class="flex min-h-[56px] items-center justify-between gap-3 border-b border-outline/50 px-5 py-2">
					<h2 id="log-title" class="min-w-0 break-words text-base font-medium">
						{person ? person.name : frame.step === 0 ? 'Before the start' : `What happened in step ${frame.step}`}
					</h2>
					{#if person}
						<button type="button" class="btn btn-secondary shrink-0" on:click={() => (selected = null)}>Show everybody</button>
					{/if}
				</div>
				<!-- svelte-ignore a11y-no-noninteractive-tabindex -->
				<div bind:this={logPanel} class="min-h-0 flex-1 overflow-y-auto rounded-b-xl px-5 py-4 -outline-offset-2" tabindex="0" role="region" aria-labelledby="log-title">
					{#if live && status !== 'paused' && index === frames.length - 1}
						<p role="status" class="mb-4 text-sm text-on-surface">
							{#if maxSteps && lastStep >= maxSteps}
								That was the last step. The run is being evaluated.
							{:else}Step {lastStep + 1} is in progress.{/if}
							{#if decided.size}{count(decided.size, 'turn')} taken so far.{/if}
							{#if deciding}{deciding.replace(/\s*#\d+$/, '')} is deciding.{/if}
						</p>
					{/if}
					{#if person}
						<PersonLog {person} agent={agents.find((a) => a.id === selected)} {frames} {index} onStep={showStep} />
					{:else}
						<StepLog {frame} {selected} onSelect={choosePerson} />
						{#if frame.step === 0}
							<p class="mt-4 break-words text-sm text-on-surface">{scenario.description}</p>
						{/if}
					{/if}
				</div>
			</section>
		</div>
	</div>

	<section class="card mt-6" aria-labelledby="people-title">
		<h2 id="people-title" class="mb-4 text-base font-medium">
			{count(frame.people.length, 'person', 'people')}{frame.step ? ` at step ${frame.step}` : ' before the start'}
		</h2>
		<PeopleTable {frames} index={Math.min(index, frames.length - 1)} {selected} onSelect={choosePerson} />
		<p class="mt-3 text-sm text-muted">In trouble means health {LOW_HEALTH} or below, or stress {HIGH_STRESS} or above, out of 10.</p>
	</section>

	{#if ended && steps.length}
		<section class="card mt-6" aria-labelledby="end-title">
			<h2 id="end-title" class="mb-4 text-base font-medium">How it ended</h2>
			<dl class="grid grid-cols-[repeat(auto-fit,minmax(144px,1fr))] gap-x-6 gap-y-4 text-sm">
				<div><dt class="text-muted">Average health</dt><dd class="mt-1 text-base tabular-nums">{change(first.avgHealth, final.avgHealth)}</dd></div>
				<div><dt class="text-muted">Average stress</dt><dd class="mt-1 text-base tabular-nums">{change(first.avgStress, final.avgStress)}</dd></div>
				<div><dt class="text-muted">Hazard</dt><dd class="mt-1 text-base tabular-nums">{change(first.hazard, final.hazard)}</dd></div>
				{#if frames.some((f) => f.danger.length)}
					<div><dt class="text-muted">Out of danger, of {final.people.length}</dt><dd class="mt-1 text-base tabular-nums">{change(outOfDanger(first), outOfDanger(final))}</dd></div>
				{/if}
				<div><dt class="text-muted">Moves between places</dt><dd class="mt-1 text-base tabular-nums">{totalMoves}</dd></div>
				{#if helped}<div><dt class="text-muted">Times somebody helped</dt><dd class="mt-1 text-base tabular-nums">{helped}</dd></div>{/if}
			</dl>
			<p class="mt-6 text-sm text-muted">
				{count(messages.length, 'message')}{tokens ? `, ${tokens.toLocaleString()} tokens written` : ''}{minutes !== null ? `, ${minutes < 1 ? 'under a minute' : count(Math.round(minutes), 'minute')} of running time` : ''}{Number(run.metrics.cost_estimate_usd) > 0 ? `, about $${Number(run.metrics.cost_estimate_usd).toFixed(2)}` : ''}
			</p>
		</section>

		{#if run.evaluation?.narrative || scores.length || run.evaluation?.error}
			<section class="mt-6 rounded-xl border border-dashed border-outline p-5 text-sm" aria-labelledby="opinion-title">
				<h2 id="opinion-title" class="text-base font-medium">What the language model thought of it</h2>
				{#if run.evaluation.error}
					<p class="mt-2 text-on-surface">It was asked to judge the run and failed: {run.evaluation.error}</p>
				{:else if cannedReplies}
					<p class="mt-2 text-hazard">Nothing: no model took part in this run, and a canned reply judges nothing.</p>
				{:else}
					<p class="mt-1 text-muted">An opinion, asked for after the last step. Nothing here was counted.</p>
					{#if run.evaluation.narrative}
						<p class="mt-4 max-w-[75ch] whitespace-pre-wrap break-words text-on-surface">{run.evaluation.narrative}</p>
					{/if}
					{#if scores.length}
						<h3 class="mt-4 font-medium">Scores it gave, out of 10</h3>
						<dl class="mt-2 flex flex-wrap gap-x-6 gap-y-2">
							{#each scores as [key, value]}
								<div class="flex gap-2"><dt class="text-on-surface">{label(key)}</dt><dd class="tabular-nums">{num(value)}</dd></div>
							{/each}
						</dl>
					{/if}
				{/if}
			</section>
		{/if}
	{/if}

	{#if live}
		<details class="card mt-6">
			<summary class="cursor-pointer text-base font-medium">Raw engine output</summary>
			{#each Object.values(output) as stream}
				<h3 class="mt-4 text-sm font-medium">{stream.name}</h3>
				<pre class="mt-1 max-h-48 overflow-auto whitespace-pre-wrap break-words font-mono text-xs text-on-surface">{stream.text}</pre>
			{/each}
			<ol class="mt-4 max-h-80 overflow-auto font-mono text-xs text-on-surface">
				{#each engineLog.slice().reverse() as line}
					<li class="flex flex-wrap gap-x-4 py-1"><span class="text-muted">{line.time}</span><span class="text-on-background">{line.event}</span><span class="min-w-0 break-words">{line.text}</span></li>
				{:else}
					<li>No events since this page was opened.</li>
				{/each}
			</ol>
		</details>
	{/if}
{/if}

<style>
	/* On wide screens the log is exactly as tall as the map and the steps beside it, and scrolls inside. */
	@media (min-width: 1024px) {
		.log-frame {
			position: relative;
			min-height: 480px;
		}
		.log {
			position: absolute;
			inset: 0;
		}
	}
</style>
