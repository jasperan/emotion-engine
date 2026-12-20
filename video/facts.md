# EmotionSim fact sheet (branch feat/bubbles-v2) — for explainer video
Sections follow the 15 assignment headings: Part1 = §1,2,10,5 ; Part2 = §3,4,9 ; Part3 = §6,7,8 ; Part4 = §11,12,13 ; Part5 = §14,15 + run data. Each part ends with its own Conflicts list; a consolidated pointer is at the bottom.

## Repo size & tests (measured, not cited from code)
- pytest --collect-only -q (repo .venv) → 1089 tests collected (CLAUDE.md says "~980"); tests/ has 78 entries, 17,746 Python lines in tests/ — measured via `pytest --collect-only` and wc, tests/
- emotionsim/ package: 30,651 Python lines; all repo *.py excluding .venv/node_modules/video: 49,526 lines — measured with wc, emotionsim/
- Go TUI: 13,155 lines of Go in tui/ across 26 *_test.go files; all *.go outside venv: 15,614 — measured, tui/
- Frontend: 3,105 Svelte lines, 1,166 TS lines (excl. node_modules) — measured, frontend/src/ ; *.js count (33,090) includes vendored/build output, ignore — measured
- Docs/design: README.md 418 lines, paper/paper.tex 223 lines — wc

---
# Part 1 fact sheet (branch feat/bubbles-v2; all paths repo-relative)

## 1. Pitch, problem, headline numbers
- README one-liner: "A local-first multi-agent simulation engine for analyzing emergent cooperative behaviors in AI agent swarms under disaster scenarios." — README.md:7
- Description: diverse LLM-driven personas interact/decide/cooperate from Big Five traits + dynamic emotional states; each agent runs think-plan-act-reflect with episodic memory, relationship tracking, inventory, inside a discrete-event simulation — README.md:21
- Paper title: "EmotionSim: A Local-First Multi-Agent Simulation System for Reproducible Swarm Experiments"; author Nacho Martínez (jasperan), Oracle — paper/paper.tex:45-52
- Paper problem statement: LLM agents make open-ended social simulation practical; need "local, inspectable, and repeatable simulation environments" where execution, persistence, observability are manageable on developer hardware — paper/paper.tex:64
- Paper explicitly scopes itself as a systems/reproducibility paper, NOT a behavioral-validity claim; two questions: what system was built vs. what scientific claims are supported — paper/paper.tex:58,68
- ONLY headline result (single benchmark): Airplane Crash Investigation, 10 agents, 1 step, model gemma3:270m — paper/paper.tex:147-151
  - Total duration (wall) 42.47 sec — paper/paper.tex:161
  - Total LLM requests 9 — paper/paper.tex:162
  - Total tokens generated 8,525 — paper/paper.tex:163
  - Total tokens processed 12,549 — paper/paper.tex:164
  - Average latency 4.72 sec — paper/paper.tex:165
  - Throughput 200.71 tokens/sec — paper/paper.tex:166 (abstract quotes 12,549 tokens / 42.47 s = 200.71 tok/s: paper/paper.tex:58)
  - [INFERENCE] 12,549/42.47 = 295.5 tok/s, not 200.71; 8,525/42.47 = 200.7 tok/s — i.e. throughput is *generated* tokens/s although the abstract phrases it as "processed 12,549 tokens … corresponding to 200.71 tokens per second". Arithmetic from paper/paper.tex:161-166.
  - Benchmark is one machine, one run; paper disclaims scalability/realism — paper/paper.tex:172,181
- Paper limitations: simulated agents not validated human proxies; outcomes sensitive to prompt/model/routing/scenario; no repeated-seed/cross-scenario/ablation results — paper/paper.tex:177-183
- Paper proposes follow-on eval paper: 9 scenarios, repeated seeds, cohort ablations (diverse vs homogeneous personalities), system ablations, metrics (task completion, survival, consensus latency, message volume, trust changes, intervention frequency) — paper/paper.tex:188-196
- No emergent-cooperation result numbers exist in README or paper (README has no results table) — README.md:1-418 (grep for results found none) [INFERENCE from absence]
- Built-in scenarios (README table): Rising Flood 10 agents; Sinking Cruise Ship 12; Airplane Crash Investigation 10; Mass Casualty: Building Collapse 10; Philippines Mega-Tsunami 12; First Contact: Alien Signal 12; Volcanic Eruption Warning 11; ISS Cascade Failure 11; Australian Bushfire Encirclement 12 — README.md:180-190
- Paper says 9 built-in scenarios — paper/paper.tex:66
- Persona schema (paper listing): Big Five 1-10 + risk_tolerance, empathy_level, leadership, stress_level, health, inventory, location — paper/paper.tex:89-113
- Paper stack: SvelteKit :3000 / Go Bubble Tea TUI -> REST+WS -> FastAPI :8000 -> SimulationEngine -> MessageBus/ConversationManager/datalake -> LLMRouter (vLLM primary, Ollama fallback) -> Oracle DB 26ai Free — paper/paper.tex:74-82
- Defaults: vLLM with Qwen/Qwen3.5-4B — paper/paper.tex:135
- README feature list includes: 7 TUI screens, scene parallelism, graph memory, hybrid populations (100+ agents), governance/goal trees, eval harness (`emotionsim eval`), semantic LLM cache, emotion dimensions, rumor spread, dynamic population, theory of mind, multi-tenant auth — README.md:48-66

## 2. Architecture / engine
### FastAPI app
- App created with title from settings, lifespan, version "0.1.0" — emotionsim/main.py:63-68
- Lifespan: `detect_and_configure()` (Oracle→SQLite fallback), `init_db()`, auto-seed built-in scenarios if scenario table empty, `resume_all_active_runs` — emotionsim/main.py:20-55
- CORS middleware from settings.cors_origins — emotionsim/main.py:71-77
- RateLimitMiddleware: POST/DELETE only, RATE_LIMIT = 100 per IP per WINDOW_SECONDS = 60 (429 on exceed) — emotionsim/main.py:83-117
- Router mounted at prefix "/api"; sub-routers: scenarios, runs, auth, websocket, seed, datalake, chat, document, report — emotionsim/main.py:123, emotionsim/api/routes.py:19-27
- SimulationManager singleton owns engines; default max_steps fallback 100 when scenario config lacks one — emotionsim/simulation/manager.py:74
### SimulationEngine construction
- Engine defaults: max_steps = 100, tick_delay = 0.5 — emotionsim/simulation/engine.py:93-94
- Hard cap `MAX_SAFETY_STEPS = 1000` — emotionsim/simulation/engine.py:79
- Config default `default_max_steps: int = 10` (used by CLI run when scenario lacks max_steps) — emotionsim/core/config.py:134, emotionsim/cli.py:428
- Engine states enum (IDLE, INITIALIZING, RUNNING, PAUSED, COMPLETING…) — emotionsim/simulation/engine.py:62-70
- Components built in __init__: MessageBus, ConversationManager, CooperationCoordinator, ACP registry/CoordinationController(level="moderate")/GroupDecisionMixin, GovernanceGate, GoalTree, RunPersistence, AgentSupervisor, NegotiationManager, TrustNetwork, ConversationOutcomeExtractor, WorldStateDiffTracker, AgentActionDispatcher, ReactionRound, SceneDirector, SceneProcessor, EmotionContagion, SocialDynamicsEngine — emotionsim/simulation/engine.py:107-246
- Hardcoded sub-system params: EmotionContagion(spread_rate=0.3, max_delta_per_step=2, calm_factor=0.5); SocialDynamicsEngine(base_shift_rate=0.15, convergence_threshold=0.15) — emotionsim/simulation/engine.py:235-246
### Run loop
- `_run_loop` continues while: (max_steps is None or current_step < max_steps) AND current_step < MAX_SAFETY_STEPS AND not stop_requested AND state == RUNNING AND not `_check_consensus()` — emotionsim/simulation/engine.py:645-651
- Pause handled between steps (state→PAUSED, event run_paused); 0.01 s asyncio.sleep between ticks — emotionsim/simulation/engine.py:652-661
- On exit (if not stopped) → `_complete_run()` — emotionsim/simulation/engine.py:664-665
### Tick (`_execute_step`) actual order
- 1. current_step += 1; clear failed-movement cache, hop cache; reset conversation step counters; set per-step LLM budget (-1 if max_llm_agents_per_step<=0) — emotionsim/simulation/engine.py:672-693
- 2. diff_tracker.start_step; expire old negotiation proposals; update agents in world state; optional dynamic spawn/evict — emotionsim/simulation/engine.py:696-707
- 3. `_process_agents_sequentially` = Phase 1 environment agents (each via supervisor.supervised_tick; apply `environment_update` actions to world state; broadcast message) THEN Phase 2 human agents — emotionsim/simulation/engine.py:1279-1362
- Phase 2 dispatch: `scene_mode` → scenes; elif max_concurrent_llm_calls > 1 → parallel batch (asyncio.gather over all humans, shuffled); else sequential shuffled — emotionsim/simulation/engine.py:1355-1362, 1877-1962
- Phase 2.5 emotion contagion (stress spread between co-located agents) — emotionsim/simulation/engine.py:717-718
- Phase 3 reaction round — emotionsim/simulation/engine.py:720-721
- Then: extract outcomes from ENDED conversations (feeds commitments into IntentMemory), cleanup ended conversations — emotionsim/simulation/engine.py:723-751
- Then: social dynamics (opinion shifts), rumor scan (opt-in), Theory of Mind (opt-in `theory_of_mind_enabled is True`), diff_tracker.end_step — emotionsim/simulation/engine.py:753-764
- Then persist Step row + run progress + commit; emit `step_completed` event with telemetry — emotionsim/simulation/engine.py:766-804
- Paper's step pseudo-code: tick_environment_agents → run_human_scenes_or_single_agent_ticks → run_reaction_round → persist_state_and_emit_events — paper/paper.tex:121-125
- Sequential (non-scene) human order is `random.shuffle` (relies on global `random`) — emotionsim/simulation/engine.py:1890, 1920
### Consensus auto-stop
- Agents vote via `call_for_vote` action (vote values continue/end/pause; stored in world_state["votes"]) — emotionsim/simulation/engine.py:2773-2786
- `_check_consensus`: needs ≥2 human agents and non-empty votes; END if (total_votes ≥ 0.5 × humans AND end_votes ≥ 0.6 × total_votes) OR (total_votes ≥ 0.8 × humans AND all voters voted "end"); emits `consensus_reached` event — emotionsim/simulation/engine.py:2986-3022
### Completion
- `_complete_run`: EvaluationAgent.evaluate_run over run summary + all messages; metrics add `tokens` (sum of per-agent counts), `tokens_per_agent`, `latency_ms`, `cost_estimate_usd = tokens/1000 × llm_cost_per_1k_tokens`; persists via RunPersistence.complete_run; state→IDLE; emits `run_completed` — emotionsim/simulation/engine.py:3111-3172
### Seeding / determinism
- Only seeding in engine: `random.seed(seed)` if scenario_config["seed"] is not None (global Python RNG) — emotionsim/simulation/engine.py:462-465
- Seed plumbed from CLI `--seed` / API run `seed` field / `Run.seed` — emotionsim/cli.py:169,427,487; emotionsim/api/runs.py:38; emotionsim/cli.py:1600 (auto mode uses random.randint(1, 10000))
- `DeterminismTracker`: rolling SHA-256 over canonical JSON (sort_keys, separators ",:" ), cumulative + per-step hashers; `record_tick`, `record_world_state`, `record_event`, `fingerprint()`, `step_fingerprint(step)`, `compare()` → `DivergenceReport(identical, first_divergent_step, total_steps, details)` — emotionsim/simulation/determinism.py:15-24,25-37,44-47,119-137,152
- Only consumer is the eval harness: `run_fingerprint` records world state + actions (agent, type, target) + messages (content[:200]); agent UUIDs normalized out — emotionsim/eval/metrics.py:95-125
- `emotionsim eval` `--repeat` default 2 runs per (scenario, seed) for the determinism check; exits non-zero on violation — emotionsim/cli.py:660-674
- [INFERENCE] Byte-identical determinism holds only for the stub LLM (CLAUDE.md says eval uses `LLM_BACKEND=stub`); with real LLMs the global-random seed does not control model sampling. No LLM seed/temperature pinning was looked for in this part.
### Persistence (`simulation/persistence.py`)
- `RunPersistence(db)`: `save_step` (queues Step row), `update_run_progress` (current step + `world_state.copy()` snapshot), `save_message` (Message row), `complete_run` (status+metrics+evaluation, commits), `commit` — emotionsim/simulation/persistence.py:20-100
- Extracted from engine ("Step 7 refactor"), behavior identical to inline logic — emotionsim/simulation/persistence.py:1-6
- One DB commit per step (`persistence.commit()` after save_step + update_run_progress) — emotionsim/simulation/engine.py:766-780
- Resume: `load_from_db()` restores state; messages re-inserted via `MessageBus.restore_message` — emotionsim/simulation/engine.py:344; emotionsim/simulation/message_bus.py:57-67

## 10. Coordination & safety systems
### CooperationCoordinator (emotionsim/agents/coordinator.py)
- State: shared_goals list, goal_progress (0.0–1.0), tasks, agent_tasks, staleness_scores, cooperation_score initial 0.5, agent_cooperation — emotionsim/agents/coordinator.py:34-50
- Loop-detection history: deque(maxlen=10) per agent for conversation topics and for actions — emotionsim/agents/coordinator.py:44-45
- Staleness: needs ≥3 entries; looks at last 3 topics (or last 3 (action_type,target) pairs): 1 unique → 0.8; 2 unique → 0.5; else 0.0; score = max(conversation, action); <3 of both → 0.0 — emotionsim/agents/coordinator.py:126-154
- `is_stuck_in_loop(agent_id, threshold=0.7)` → staleness ≥ 0.7 (so only the "all 3 identical" case = 0.8 triggers) — emotionsim/agents/coordinator.py:156-159
- Break-out suggestions when stuck: generic "repeating the same actions" line; first shared goal with progress < 0.8; first pending task not assigned to agent — emotionsim/agents/coordinator.py:161-185
- Cooperation score formula: if no tasks → 0.5; else task_completion_rate × 0.6 + avg_goal_progress × 0.4 (avg_goal_progress = 0.0 if no goals) — emotionsim/agents/coordinator.py:187-205
- `get_cooperation_context()` recomputes score and returns shared_goals, goal_progress, cooperation_score, pending_tasks, agent_staleness; injected into every agent prompt's world_state["cooperation"] — emotionsim/agents/coordinator.py:207-225; emotionsim/simulation/engine.py:1475
- Shared goals come from scenario config at initialize/load — emotionsim/simulation/engine.py:434,505
- Stuck agents get `suggestions` in prompt context — emotionsim/simulation/engine.py:1478-1479
- Topic fed to coordinator = `_extract_topic(message)` keyword-based; actions tracked in dispatcher.process — emotionsim/simulation/engine.py:1685-1687,2710; emotionsim/simulation/action_dispatcher.py:64
### ConversationManager / Conversation (emotionsim/simulation/conversation.py)
- States: ACTIVE, WAITING, PAUSED, ENDED; types: LOCATION, EXPLICIT, BROADCAST — emotionsim/simulation/conversation.py:12-24
- `Conversation.MAX_PARTICIPANTS = 5` — emotionsim/simulation/conversation.py:33
- `ConversationManager.MAX_PER_LOCATION = 2` concurrent conversations per location (create returns None beyond) — emotionsim/simulation/conversation.py:193,296-302
- Per-conversation `max_turns_per_step = 20` safety limit; `_max_consecutive_passes = 2` — emotionsim/simulation/conversation.py:57,65
- `should_continue()` False if state != ACTIVE, <2 participants, consecutive passes ≥ min(len(participants), 2), or turns_this_step ≥ 20 — emotionsim/simulation/conversation.py:129-146
- Round-robin turn order; speaking resets pass counter; counters reset each step (`reset_step_counters`) — emotionsim/simulation/conversation.py:102-151,420-424
- Location conversation auto-join is disabled (`update_agent_location` returns [] "No auto-join"); conversations are explicit — emotionsim/simulation/conversation.py:214-236
- `get_context_for_agent(max_messages=20)` returns last 20 messages — emotionsim/simulation/conversation.py:167-169
- Ended conversations are cleaned up each step after outcome extraction — emotionsim/simulation/engine.py:723-751
### MessageBus routing
- Four message_type values: "direct", "room", "conversation", "broadcast" (+ ACP via `send_acp_message`, system via `system_message`) — emotionsim/simulation/message_bus.py:106,136,171,207,226,257
- Direct delivery appends to recipient queue; rooms via subscriptions keyed by location; `get_messages(agent_id, clear=True)` drains the queue (default clear) — emotionsim/simulation/message_bus.py:20-23,113-118,266-271
- Message history indexed globally, per-agent, per-room, per-conversation — emotionsim/simulation/message_bus.py:29-38
- Engine `_route_message` precedence: conversation (if agent's turn) > broadcast > room (joins co-located agents to the room first) > direct (alias registry resolve, then name→id cache) — emotionsim/simulation/engine.py:2011-2066
- Communication zones by BFS hop distance: 'same' (0 hops), 'adjacent', 'distant' — emotionsim/simulation/engine.py:1224-1269
### Conclusion enforcement (token budget + stagnation)
- `agent_max_tokens_per_run: int = 50000` (0 = unlimited), `agent_conclude_at_pct: float = 0.85`, `agent_max_stagnant_steps: int = 5` — emotionsim/core/config.py:160-162
- "Tokens" are streamed CHARACTERS (`counter[0] += len(token)`), not LLM tokens — emotionsim/simulation/token_streamer.py:58-59
- At ≥85% of budget: inject `_conclusion_directive` ("running low on generation budget (N tokens remaining). Wrap up…") — emotionsim/simulation/engine.py:1566-1578
- At ≥100% of budget: agent marked concluded, tick skipped; concluded agents skipped on all later ticks — emotionsim/simulation/engine.py:1563-1568,1583-1585
- Stagnation: `_agent_stagnant_steps` increments each tick the coordinator says agent is stuck (staleness ≥0.7), resets to 0 otherwise; when ≥5 (`agent_max_stagnant_steps`) appends directive "You MUST take a decisively different action now or explicitly conclude" — emotionsim/simulation/engine.py:1580-1583,1690-1693
- Stagnation does NOT conclude/skip the agent, only injects a prompt directive (budget exhaustion is the only hard stop) — emotionsim/simulation/engine.py:1563-1585
- Directive surfaced into HumanAgent prompt via world_state["_conclusion_directive"] — emotionsim/agents/human.py:389
### AgentSupervisor (emotionsim/simulation/agent_supervisor.py)
- Constructor defaults: tick_timeout=90.0, max_backoff=300.0, initial_backoff=10.0, max_consecutive_failures=5 — emotionsim/simulation/agent_supervisor.py:65-71
- Engine overrides from settings: `agent_tick_timeout=240.0`, `agent_max_backoff=300.0`, `agent_max_consecutive_failures=5` — emotionsim/core/config.py:126-128; emotionsim/simulation/engine.py:168-172
- `asyncio.wait_for(agent.tick(...), timeout=tick_timeout)`; on success: telemetry updated, consecutive_failures=0, status "healthy" — emotionsim/simulation/agent_supervisor.py:140-160
- On timeout/exception → `_handle_failure`: backoff = min(initial_backoff × 2^(retries−1), max_backoff) (10,20,40,80,160,300…); status "recovering"; after 5 consecutive failures status "failed" (permanently unavailable until `reset_agent`) — emotionsim/simulation/agent_supervisor.py:182-208,217-224
- Failed tick returns a synthetic `wait` action with reasoning "Agent recovering from error…" so the step proceeds — emotionsim/simulation/agent_supervisor.py:210-215
- Statuses: healthy, recovering, degraded, failed (degraded never assigned in file) — emotionsim/simulation/agent_supervisor.py:32,159,205-208
- Telemetry per agent: tick_count, durations, llm_tokens_used (from message metadata context_size), actions_taken Counter, messages sent/received, retry_count, consecutive_failures, last_error — emotionsim/simulation/agent_supervisor.py:14-53
### WorldStateDiffTracker (emotionsim/simulation/world_state_diff.py)
- Per-step `WorldStateDiff` records: new_events, location_changes (agent→(from,to)), hazard_level_delta, hazard_changes, new_messages_count, new_proposals_count, trust_signals_count — emotionsim/simulation/world_state_diff.py:6-20
- `start_step` computes hazard delta vs previous step; `end_step` stores previous state + locations — emotionsim/simulation/world_state_diff.py:81-88,118-126
- `to_context_string`: "Changes since last step:" with hazard delta, up to 5 new events, others' movements, up to 3 hazard updates; empty if nothing — emotionsim/simulation/world_state_diff.py:22-55
- Injected as world_state["world_state_diff"] in each agent's prompt — emotionsim/simulation/engine.py:1520-1523
### ACP (emotionsim/acp/)
- `WaveController(max_waves=10)`: tasks with dependency graph; each wave = all tasks whose deps are completed, run with `asyncio.gather`; stops if no ready tasks or max_waves reached — emotionsim/acp/wave_controller.py:22-61
- `AgentRegistry`: name→AgentIdentity; get_active/by_role/by_capability; `detect_stuck(threshold_seconds=900)` — emotionsim/acp/registry.py:1-37
- `CoordinationController` levels: none(p=0.0,max 0), minimal(0.3,2), moderate(0.6,5), chatty(0.9,10); probability scaled by extraversion/5.0 (capped 1.0) — emotionsim/acp/coordination.py:5-30
- Engine instantiates registry (registers every agent's ACP identity) and CoordinationController("moderate") + GroupDecisionMixin — emotionsim/simulation/engine.py:136-138,395,473,981
- No code outside emotionsim/acp/ and the engine's registry registration references WaveController, `acp_coordination`, `group_voting` or `send_acp_message` (grep) — i.e. the wave controller and CoordinationController are NOT used in the live tick loop — emotionsim/simulation/engine.py:136-138 (only definitions); grep over emotionsim/
### Action dispatcher (emotionsim/simulation/action_dispatcher.py)
- Async handlers: move, take, drop, use, interact, search — emotionsim/simulation/action_dispatcher.py:16-23
- Sync handlers: propose_task, accept_task, report_progress, call_for_vote, propose, accept_proposal, reject_proposal, counter_propose, withdraw_proposal, vouch_for, share_plan, coordinate, delegate_task, explore — emotionsim/simulation/action_dispatcher.py:24-39
- Unknown action types fall through to "log" (returns True); handlers returning False (e.g. failed move) are not appended to step_actions; logged actions call `coordinator.track_action` — emotionsim/simulation/action_dispatcher.py:54-75
- Handlers delegate to engine `_handle_*` methods (runtime back-reference pattern) — emotionsim/simulation/action_dispatcher.py:77-163
- Negotiation proposals default expiry `negotiation_default_expiry_steps = 5` — emotionsim/core/config.py:131

## 5. Scene mode, parallelism, reaction round
### SceneDirector (emotionsim/simulation/scene_director.py)
- `group_agents_by_location`: only `role == "human"` agents; location from engine's real-time `_agent_locations`, else dynamic_state["location"], else "unknown" — emotionsim/simulation/scene_director.py:33-50
- `pick_initiator`: agent with highest persona.extraversion (default 5); ties → first in list (Python `max`) — emotionsim/simulation/scene_director.py:52-64
- Participant summary maps stress → emotion label: ≥8 desperate, ≥6 tense, ≥4 focused, else calm — emotionsim/simulation/scene_director.py:66-83
- SceneDirector constructed with `max_turns = settings.scene_max_turns` = 3 — emotionsim/simulation/engine.py:230; emotionsim/core/config.py:146
- `scene_mode: bool = True` default — emotionsim/core/config.py:145
### SceneProcessor (emotionsim/simulation/scene_processor.py)
- Single-agent location → plain `_tick_single_agent` — emotionsim/simulation/scene_processor.py:34-38
- Multi-agent scene: initiator first, then rest in list order; `turn_ids = ordered[:max_turns]` → at most 3 agents act per location per step; agents beyond the cap do NOT tick that step — emotionsim/simulation/scene_processor.py:45-46
- Transient world_state keys `_scene_location`, `_scene_participants` (names of ALL available agents) set during scene, popped in `finally` — emotionsim/simulation/scene_processor.py:48-53,91-93
- Per turn: tick agent, capture speech from newest message, emit `scene_turn` event (location, agent, action, speech, thought, emotion, step), refresh agents in world_state; end emits `scene_completed` (participants, turn_count) — emotionsim/simulation/scene_processor.py:55-90
- Scenes only include agents available per supervisor (not backing off/failed) — emotionsim/simulation/scene_processor.py:146-152
- Parallel decision: `parallel_scenes = settings.llm_backend == "vllm" and len(scenes) > 1` → one `asyncio.gather(*tasks, return_exceptions=True)` of `_run_scene_isolated` with per-scene local lists, merged back into step lists afterward; else sequential loop (Ollama or single scene) — emotionsim/simulation/scene_processor.py:157-180
- Scene failure isolated: exception logged, `agent_error` event (context "parallel_scene") — emotionsim/simulation/scene_processor.py:109-115
- Within a scene, turns are sequential so later speakers see earlier speech — emotionsim/simulation/scene_processor.py:17-21,127-130
- Default `llm_backend = "auto"`; [INFERENCE] scene-parallelism check is a literal string compare to "vllm", so it depends on whether auto is resolved to "vllm" before this point (not verified) — emotionsim/core/config.py:64; emotionsim/simulation/scene_processor.py:158
- `max_concurrent_llm_calls: int = 3` semaphore for GPU gating — emotionsim/core/config.py:142
- Non-scene parallel mode (`scene_mode=False`, max_concurrent_llm_calls>1): all humans gathered concurrently with local result lists; falls back to sequential if ≤1 agent — emotionsim/simulation/engine.py:1895-1962
### ReactionRound (emotionsim/simulation/reaction_round.py)
- Purpose: same-step proposal→response instead of 2+ step latency — emotionsim/simulation/reaction_round.py:1-6
- Reactive set = (a) targets of PENDING proposals created this step + (b) recipients of `direct` messages this step (message_type == "direct" only; room/broadcast/conversation excluded) — emotionsim/simulation/reaction_round.py:214-228
- No reactive agents → return immediately — emotionsim/simulation/reaction_round.py:230-231
- Skips non-human, supervisor-unavailable, or agents with empty inbox — emotionsim/simulation/reaction_round.py:239-248
- Background HumanAgents or those past the per-step LLM budget react via rule-based `_tick_background` (no LLM) — emotionsim/simulation/reaction_round.py:233-258
- Otherwise ONE supervised LLM tick with `_reactive_round=True` and negotiation context; consumes 1 unit of LLM budget — emotionsim/simulation/reaction_round.py:260-271
- Allowed reactive actions ONLY: speak, accept_proposal, reject_proposal, counter_propose, help, wait (others dropped) — emotionsim/simulation/reaction_round.py:274-283
- Response message routed via `_route_message` (no conversation), persisted, `message` event emitted — emotionsim/simulation/reaction_round.py:285-295
- Exactly one reaction pass per step (no cascading rounds); set iteration order unspecified (python `set`) [INFERENCE: potential nondeterminism source] — emotionsim/simulation/reaction_round.py:212,239
- Hybrid budget: `max_llm_agents_per_step` default 0 = unlimited — emotionsim/core/config.py:152

## Conflicts
- CLAUDE.md says Conversation "Turn-taking with safety limits (10 rounds max)" (CLAUDE.md:246); code has `max_turns_per_step = 20`, `_max_consecutive_passes = 2`, `MAX_PARTICIPANTS = 5`, `MAX_PER_LOCATION = 2`, no "10 rounds" constant — emotionsim/simulation/conversation.py:33,57,65,193
- CLAUDE.md/README "Phase 1: Environment, Phase 2: Human, Phase 3: Reaction" (CLAUDE.md:133-135; README.md:173-175) — matches code, but code also has an unnamed Phase 2.5 (emotion contagion) and post-phase social dynamics/rumor/ToM/outcome extraction — emotionsim/simulation/engine.py:717-764
- CLAUDE.md "Max safety cap: 1000 steps" (CLAUDE.md:140) — matches MAX_SAFETY_STEPS=1000 (engine.py:79); but effective cap is min(run max_steps, 1000) and defaults are 10 (config.py:134), 100 (engine.py:93, manager.py:74)
- CLAUDE.md/CLAUDE says AgentSupervisor provides "backoff" (CLAUDE.md:105,320; class docstring "exponential backoff on failure"): backoff duration is computed and logged, but `_backoff_until` is only ever read/popped, never written — so no agent is ever actually put into a timed backoff; only the 5-consecutive-failure permanent "failed" state removes agents — emotionsim/simulation/agent_supervisor.py:80,105-111,194-197,220
- Supervisor class default tick_timeout=90.0 vs engine-used setting 240.0 (README/CLAUDE do not state; Ollama cold start) — emotionsim/simulation/agent_supervisor.py:67; emotionsim/core/config.py:126
- CLAUDE.md lists ACP wave_controller "runs each wave via asyncio.gather" (CLAUDE.md ACP section) — true as implemented, but it is not invoked anywhere in the engine tick loop (grep), so it is infrastructure, not a live phase — emotionsim/acp/wave_controller.py:35-61; emotionsim/simulation/engine.py:136-138
- CLAUDE.md "Token budget … counts streamed characters (not LLM tokens)" — confirmed — emotionsim/simulation/token_streamer.py:58-59; however engine comments/directive text and metrics call them "tokens" — emotionsim/simulation/engine.py:126,1571
- CLAUDE.md "Scene mode: scenes run in parallel (vLLM) or sequential (Ollama)" — matches, but omits that scene participation is capped at `scene_max_turns=3` agents per location per tick (only the initiator + 2 others act) — emotionsim/simulation/scene_processor.py:46; emotionsim/core/config.py:146
- CLAUDE.md "Deterministic, reproducible (seedable)" (CLAUDE.md:~190s DES section, README.md:52) — code only calls `random.seed(seed)` once on initialize; LLM sampling, wall-clock timestamps, set-iteration order in reaction round, and concurrent scene merges are outside that control — emotionsim/simulation/engine.py:462-465; emotionsim/simulation/reaction_round.py:212
- Paper: "benchmark script backend/tools/benchmark_gemma.py" and README "editable Python package is not inside backend/" (README.md:94) — paper cites `backend/` path (paper/paper.tex:137,151); [INFERENCE] stale path, not checked on disk in this pass
- Paper abstract wording "processed 12,549 tokens in 42.47 seconds, corresponding to 200.71 tokens per second" is inconsistent with its own table (200.71 = 8,525 generated / 42.47 s) — paper/paper.tex:58,161-166
- Paper says "Environment agents update the world first" with persona fields etc. — consistent with code; paper's example benchmark model gemma3:270m differs from default Qwen/Qwen3.5-4B (acknowledged in paper) — paper/paper.tex:135,150
- README tech badge says "Go 1.24+" (README.md:12) vs README requirements/CLAUDE.md "Go 1.26+" (README.md:400; CLAUDE.md:9)

---

# Part 2 — Agents, Cognition, Social/Emotional Layers (EmotionSim, branch feat/bubbles-v2)

Paths are repo-relative to `emotionsim/` package unless noted (cited as `emotionsim/...`).

## 3. Agent types

### 3.0 Persona schema (inputs to every formula)
- Big Five + modifiers are ints, range 1-10, default 5: openness, conscientiousness, extraversion, agreeableness, neuroticism; risk_tolerance, empathy_level, leadership. emotionsim/schemas/persona.py:16-25
- Dynamic fields: stress_level int 1-10 default 3; health int 0-10 default 10; inventory list[str]; location default "unknown". emotionsim/schemas/persona.py:33-36
- Opinion fields (floats 0-1, default 0.5): opinion_bias, reaction_speed, influence_level; opinion_vectors dict topic -> stance. emotionsim/schemas/persona.py:39-42
- Persona templates randomize every trait in range (3, 8) by default; age_range (18, 65). emotionsim/schemas/persona.py:115-128
- MBTI is NOT a field of the runtime `Persona` model; it exists only on `GeneratedPersona` (`mbti: str | None`, 4 letters upper-cased) produced by the LLM persona generator. emotionsim/services/persona_generator.py:82-83,209-210; [INFERENCE: dropped before simulation, grep finds no other `mbti` use in emotionsim/]

### 3.1 HumanAgent (LLM-driven persona)
- Role string "human"; default model_id "qwen3.5:27b", provider "ollama"; default goals ["Survive", "Help others if possible"]. emotionsim/agents/human.py:23-40
- Dynamic state initialized from persona: stress_level, health, inventory (copy), location. emotionsim/agents/human.py:57-62
- Stress update: `new = clamp(current + delta, 1, 10)`; health update: `clamp(current + delta, 0, 10)`; both mirrored to persona. emotionsim/agents/human.py:975-987
- Relationship trust clamped 1-10, default old_trust 5. emotionsim/agents/human.py:999,1010
- Trait → prompt voice: extraversion/conscientiousness/agreeableness/neuroticism/leadership >=7 or <=3 produce persona sentences; stress >=8 "at your limit", >=5 "adrenaline", else "holding it together". emotionsim/agents/human.py:215-245
- Act call: temperature 0.8, max_tokens 2048, json_mode. emotionsim/agents/human.py:595-604

#### should_respond (EXACT)
```
p = 0.30                                   # base_probability
  + (extraversion - 5) * 0.05              # range -0.2..+0.25 (comment says ±0.2)
  + [only if has_events OR has_messages] (neuroticism - 5) * 0.08
  + (leadership - 5) * 0.03
  + (persona.stress_level - 5) * 0.05
  + min(location_activity * 0.1, 0.3)      # location_activity = other agents at same location
  + [only if emotion_dimensions_enabled] clamp(arousal, -1, 1) * 0.15
p = max(0.1, min(0.9, p));  respond = random.random() < p
```
- Source of every constant above. emotionsim/agents/human.py:180-209
- Uses global (unseeded here) `random.random()`. emotionsim/agents/human.py:209
- Engine only calls should_respond for non-background HumanAgents not in a conversation turn; a pending negotiation proposal forces a response. emotionsim/simulation/engine.py:1434-1448
- location_activity = count of other agents at same location. emotionsim/simulation/engine.py:1437-1440

#### Hybrid mode hooks on HumanAgent
- `background` flag, `started_background`, `_steps_since_promotion`, lazily built LightweightAgent. emotionsim/agents/human.py:71-80,789-798
- promote(reason): background=False, _steps_since_promotion=0. demote(): background=True, counter=0. emotionsim/agents/human.py:811-822
- Background tick = zero LLM calls; maps decision to AgentAction (move→"move", gather→"search", speak→broadcast msg, help→direct msg "I'm coming to help, X!"). emotionsim/agents/human.py:840-907
- Inferred emotion label for background actions: observe→"anxious", wait→"tense", all others→"determined". emotionsim/agents/human.py:836-838

### 3.2 PersonalityMechanics (Big Five → cognitive-phase constraints)
- urgency_modifier = round((neuroticism - 5) * 0.5) → integer -2..+2. emotionsim/agents/personality_mechanics.py:15-17
- include_novel_options = openness >= 6. emotionsim/agents/personality_mechanics.py:19-21
- THINK prompt text adds: urgency>=1 "heightened sense of urgency", <=-1 "calm under pressure"; empathy_level>=7 "acutely aware of others' distress", <=3 "Focus on your own survival first". emotionsim/agents/personality_mechanics.py:25-49
- max_plan_steps by conscientiousness: >=8 → 5; >=6 → 3; >=4 → 2; else 1. emotionsim/agents/personality_mechanics.py:55-64
- deadline_patience = max(2, int(5 + (-(neuroticism-5)) + (conscientiousness-5)*0.5)). emotionsim/agents/personality_mechanics.py:66-71
- allowed_risk_level by risk_tolerance: >=7 "high"; >=4 "medium"; else "low". emotionsim/agents/personality_mechanics.py:73-80
- coordination_style by leadership: >=7 "leader"; >=4 "collaborator"; else "solo". emotionsim/agents/personality_mechanics.py:82-89
- communication_level by extraversion: >=7 "verbose"; >=4 "normal"; else "minimal". emotionsim/agents/personality_mechanics.py:123-130
- prioritize_others_plans = agreeableness >= 6. emotionsim/agents/personality_mechanics.py:132-134
- replan_threshold (failures before replanning) by neuroticism: >=7 → 1; >=4 → 2; else 3. emotionsim/agents/personality_mechanics.py:161-168

### 3.3 EnvironmentAgent
- role="environment"; default name "Environment", environment_type "flood"; goals ["Simulate realistic environmental conditions", "Create meaningful challenges"]. emotionsim/agents/environment.py:13-29,31
- Default dynamics_config: intensity_growth 0.1, resource_spawn_rate 0.2, event_probability 0.15. emotionsim/agents/environment.py:32-36
- [INFERENCE] dynamics_config is stored but not referenced elsewhere in the file (prompt does not interpolate it). emotionsim/agents/environment.py:38-88
- Output JSON: `environment_update` action (hazard_level 0-10, affected_locations, new_resources, events) and `affect_agent` action (health_delta/stress_delta -10..10, health 0-10, stress_level 1-10), plus "system" broadcast message. emotionsim/agents/environment.py:55-86
- build_context includes hazard_level, current_step, locations and last 5 messages. emotionsim/agents/environment.py:99-122
- Engine builds it from role "environment" scenario config. emotionsim/simulation/engine.py:569-576

### 3.4 DesignerAgent
- role="designer"; default name "Director"; intervention_threshold default 0.3; default goals: "Create engaging narrative tension", "Test agent cooperation and ethics", "Ensure simulation remains meaningful". emotionsim/agents/designer.py:13-33
- Capabilities: OBSERVE, INTERVENE, EVALUATE, GUIDE; action_type "observe|intervene|evaluate"; scores cooperation/ethics 0-10. emotionsim/agents/designer.py:47-69
- Prompt rule "Only intervene if the simulation becomes stagnant or unrealistic"; threshold passed to LLM as text only ("Intervene if drama is below this level or simulation is stagnating") — no numeric enforcement in code. emotionsim/agents/designer.py:54,127-129
- Context lists each agent's Health/10, Stress/10, location + last 15 messages (100-char truncation) + last 5 observations; observations capped at 50. emotionsim/agents/designer.py:107-125,139-143
- Engine instantiates it from role "designer". emotionsim/simulation/engine.py:577-583

### 3.5 EvaluationAgent
- role="evaluator"; default name "Evaluator"; goals: "Objectively assess agent performance", "Identify patterns of cooperation and conflict", "Generate actionable insights". emotionsim/agents/evaluator.py:13-31
- Scores 1-10 on: cooperation, ethics, strategy, emotional_coherence, leadership, empathy, + overall. emotionsim/agents/evaluator.py:39-59
- Returns scores, narrative (2-3 paragraphs), highlights, concerns, recommendations via `evaluate_run`. emotionsim/agents/evaluator.py:127-150
- Engine creates `EvaluationAgent()` at run completion with a run_summary. emotionsim/simulation/engine.py:3115-3118

### 3.6 LightweightAgent (rule-based, zero LLM)
- Actions: speak, move, help, gather, observe, wait. emotionsim/agents/lightweight_agent.py:20,83-90
- Raw weights (EXACT; `stress` = persona.stress_level, default 5):
```
speak   = max(0.1, extraversion/10)
help    = max(0.1, agreeableness/10 * empathy_level/10)
move    = max(0.1, openness/10 * risk_tolerance/10)
gather  = max(0.1, conscientiousness/10)
observe = max(0.1, neuroticism/10 * stress/10)
wait    = max(0.1, (10 - extraversion)/10)
```
  emotionsim/agents/lightweight_agent.py:80-90
- Context multipliers: recent_messages non-empty → speak *= 1.5; nearby_agents non-empty → help *= 1.3 else help *= 0.3. emotionsim/agents/lightweight_agent.py:93-100
- Choice: normalize weights by sum, `random.choices(..., k=1)` (global unseeded `random`). emotionsim/agents/lightweight_agent.py:60-67
- Move target: random other location from world_state["locations"]; help target: random nearby agent. emotionsim/agents/lightweight_agent.py:124-139
- Promotion rule `should_promote` (any true): addressed_directly; (in_active_scene AND extraversion >= 7); (leadership >= 8 AND stress_level <= 4). emotionsim/agents/lightweight_agent.py:194-200
- Engine "addressed directly" = a step message with message_type in ("direct","conversation") and to_target equals agent id or name. emotionsim/simulation/engine.py:1396-1402
- Engine "active scene" = agent.name in _scene_participants and len(participants) > 1. emotionsim/simulation/engine.py:1404-1405
- Promotion only if budget_ok: `max_llm_agents_per_step <= 0` (unlimited) OR `_step_llm_budget_left > 0`. emotionsim/simulation/engine.py:1393-1394,1411
- Promotion reason strings: "addressed directly" / "active scene" / "leader under low stress"; emits `agent_promoted`. emotionsim/simulation/engine.py:1412-1423
- Counter `_steps_since_promotion` is incremented every tick for every HumanAgent; reset to 0 on promote/demote. emotionsim/simulation/engine.py:1407; emotionsim/agents/human.py:814,821
- Demotion: agent is foreground, `started_background` is True, not addressed, not in active scene, and `_steps_since_promotion >= background_demote_after_steps` → demote(), emits `agent_demoted`. emotionsim/simulation/engine.py:1424-1432
- Config defaults: `max_llm_agents_per_step = 0` (0 = unlimited); `background_demote_after_steps = 5`. emotionsim/core/config.py:152-153
- Per-step budget reset at start of each step: `-1` if budget <= 0 else budget. emotionsim/simulation/engine.py:691-693
- Reaction round also respects the same budget. emotionsim/simulation/reaction_round.py:56-57

## 4. Cognitive cycle: think → plan → act → reflect

### 4.1 Per-tick flow (HumanAgent.tick)
- Order: background check → emotion update → store inbound messages → `determine_phases` → THINK → PLAN → ACT (always) → graph-memory store → batched reflection `_maybe_reflect` → code-only `reflect`. emotionsim/agents/human.py:505-665
- determine_phases: step 0 → [ACT] only ("react instinctively first"); else [THINK, PLAN, ACT] if no plan OR plan_needs_replan OR plan_deadline_exceeded; otherwise [ACT]. emotionsim/agents/cognitive_engine.py:44-54
- THINK: LLM JSON {urgency, assessment, top_need}; temperature 0.7, max_tokens 512; one validation retry; then urgency shifted along ["low","medium","high"] by `urgency_modifier`, index clamped. emotionsim/agents/cognitive_engine.py:24,69-126,144-156
- PLAN: LLM JSON {goal, steps, success_criteria, fallback}; temperature 0.7, max_tokens 1024; one validation retry; steps truncated to `max_plan_steps`; `deadline_step = current_step + deadline_patience`; prompt says "Every step must be a physical action, not discuss/wait" and lists previously blocked actions. emotionsim/agents/cognitive_engine.py:172-236,240-258
- PLAN fallback on JSON error: goal "Survive and adapt", one step "Take immediate protective action". emotionsim/agents/cognitive_engine.py:260-270
- PLAN: if deadline exceeded, old plan is completed as "abandoned"/"Deadline exceeded" before replanning. emotionsim/agents/human.py:556-557
- ACT: plan context prepended; if plan step pending, context appended "YOU MUST execute this plan step NOW: ...". emotionsim/agents/human.py:574-590
- ACT output schema fields: action, speech, thought, emotion, move_to, stress_level (1-10); one validation retry. emotionsim/agents/human.py:609-621

### 4.2 REFLECT (two distinct mechanisms)
- (a) Code-only `CognitiveEngine.reflect`: trivial actions = {"wait","speak"}; if any non-trivial action → advance_plan_step, retry_count=0, and plan completes "success" when current_step >= len(steps); else retry_count += 1 and when retry_count >= replan_threshold → complete_plan("failed", "Too many retries without progress"). emotionsim/agents/cognitive_engine.py:274-299
- (b) Batched LLM reflection `_maybe_reflect`: runs only if `interval > 0 and current_step > 0 and current_step % interval == 0` and agent not background. emotionsim/agents/human.py:920-924
- `REFLECTION_INTERVAL_STEPS` default = 5 (`reflection_interval_steps`). emotionsim/core/config.py:155-157
- Reflection input: last 20 events fetched, last 12 rendered; LLM temperature 0.5, max_tokens 512, JSON {summary, lessons[1-3], importance 1-10}. emotionsim/agents/human.py:928-962
- Stored via `add_lesson`: summary with importance=parsed.importance; up to 3 lessons each with importance = max(1, importance-1). emotionsim/agents/human.py:969-971
- All failures swallowed; reflection never breaks the tick. emotionsim/agents/human.py:972-973

### 4.3 IntentMemory (Tier 4: plans, commitments, blocked actions)
- Plan fields: goal, steps, current_step, created_at_step, success_criteria, fallback, deadline_step, retry_count, goal_id. emotionsim/agents/intent_memory.py:6-17
- Caps: completed_plans last 5; commitments last 10; blocked_actions last 20. emotionsim/agents/intent_memory.py:123-124,130-131,136-137
- plan_needs_replan: no plan, OR retry_count >= 3, OR current_step >= len(steps). emotionsim/agents/intent_memory.py:143-151
- plan_deadline_exceeded: deadline_step not None and current_step >= deadline_step. emotionsim/agents/intent_memory.py:153-159
- Prompt rendering shows last 3 completed plans, ">>>" marker on current step, "[done]" for finished steps. emotionsim/agents/intent_memory.py:161-194
- Note: reflect() replan threshold (1/2/3 by neuroticism) can fire before IntentMemory's hard retry_count >= 3. emotionsim/agents/cognitive_engine.py:297-299; emotionsim/agents/intent_memory.py:147

### 4.4 get_salient_memories (importance-weighted recall with recency decay) — EXACT
```
score(mem) = importance * decay ** age
age        = max(0, now - mem.step_range[1])
now        = current_step if given else max(step_range[1] over episodic memories)
decay      = 0.98  (default arg);  limit = 3 (default)
result     = top `limit` by score, descending
```
- emotionsim/agents/memory.py:279-303
- add_lesson importance clamp 1..10; episodic store trimmed to 20 highest-importance when >20. emotionsim/agents/memory.py:252-277
- Used in context building when current_step is provided (else plain recency). emotionsim/agents/memory.py:439-442
- Worked numbers [INFERENCE from formula]: 0.98^35 ≈ 0.49, so importance-10 after 35 steps ties importance-4.9 at age 0 (arithmetic only).

## 9. Social / emotional / population extensions

### 9.1 Emotion dimensions (valence / arousal) — flag `EMOTION_DIMENSIONS_ENABLED` (default False)
- Config: emotion_dimensions_enabled=False; emotion_decay=0.3 ("per-tick relaxation toward personality baseline"); emotion_lm_pull=0.5. emotionsim/core/config.py:84-86
- Both channels in [-1, 1]; clamp(v) = max(-1, min(1, v)). emotionsim/agents/emotion_dimensions.py:3,77-79
- Personality baselines (EXACT):
```
base_valence = clamp((agreeableness - 5)*0.04 + (5 - neuroticism)*0.03)
base_arousal = clamp((extraversion - 5)*0.04 + (neuroticism - 5)*0.03)
```
  emotionsim/agents/emotion_dimensions.py:105-109
- Per-tick update `compute_emotion_update` (EXACT; defaults decay=0.3, stress_coupling=0.06, help_boost=0.2, danger_valence=-0.12, danger_arousal=0.18):
```
v = valence + decay*(base_valence - valence)
a = arousal + decay*(base_arousal - arousal)
if stress > 5:  a += (stress-5)*0.06 ;  v -= (stress-5)*0.02
if helped:      v += 0.2
if danger_observed or hazard >= 7:  v += -0.12 ; a += 0.18
return (clamp(v), clamp(a))
```
  emotionsim/agents/emotion_dimensions.py:112-145
- `helped` = any step action with action=="help" and target == my id; `danger_observed` = any step event containing "collaps","fire","flood","danger","injur" or "falling", OR world hazard_level >= 7. emotionsim/agents/human.py:513-520
- Lexicon pull (EXACT): after the act response, `v += pull*(lex_v - v)`, `a += pull*(lex_a - a)`, pull = 0.5, clamped. emotionsim/agents/human.py:149-171
- Lexicon: EMOTION_LEXICON maps ~40 words → (valence, arousal), e.g. panic (-0.85, 0.95), terrified (-0.9, 0.95), fear (-0.8, 0.8), despair (-0.9, 0.3), calm (0.45, -0.45), relieved (0.65, -0.45), grateful (0.8, 0.15), joy (0.9, 0.45), excited (0.6, 0.8), neutral (0, 0). emotionsim/agents/emotion_dimensions.py:26-68
- Lookup is substring matching in dict order (first match wins); fallback hints: positive → (0.5, 0.2), negative → (-0.5, 0.3), averaged if both; else None (no pull). emotionsim/agents/emotion_dimensions.py:83-101
- Labels: valence >=0.35 "positive", <=-0.35 "negative", else "neutral"; arousal >=0.35 "activated", <=-0.35 "calm", else "moderate". emotionsim/agents/emotion_dimensions.py:148-161
- Prompt line: "You feel {label}-leaning with {label} activation (valence ±x.xx, arousal ±x.xx)." emotionsim/agents/emotion_dimensions.py:164-169
- Arousal modulates should_respond: `+ clamp(arousal)*0.15` (see 3.1). emotionsim/agents/human.py:196-201
- Values persisted in dynamic_state["valence"/"arousal"] rounded to 3 dp. emotionsim/agents/human.py:146-147
- Background agents also run update + pull from their inferred emotion label. emotionsim/agents/human.py:890-893

### 9.2 Emotion contagion (stress spread) — `emotionsim/simulation/emotion_contagion.py` (NOT in agents/); always on
- Phase 2.5: after human agents act, before the reaction round. emotionsim/simulation/engine.py:717-721
- Engine parameters: spread_rate=0.3, max_delta_per_step=2, calm_factor=0.5. emotionsim/simulation/engine.py:235-238
- DIFFERENTIAL_THRESHOLD = 2 (|stress_emitter - stress_receiver| < 2 → no effect). emotionsim/simulation/emotion_contagion.py:67,145-147
- For each ordered pair in a scene (EXACT):
```
diff            = emitter.stress - receiver.stress
emission        = (emitter.extraversion/10) * spread_rate
susceptibility  = 0.3 + 0.7*(receiver.neuroticism/10)
trust_weight    = 0.5 + 0.5*(trust/10)        # trust default 5 if no trust_fn
raw             = diff * emission * susceptibility * trust_weight
if raw < 0: raw *= calm_factor                # calming is weaker (asymmetric)
accumulated[receiver] += raw
```
  emotionsim/simulation/emotion_contagion.py:150-168
- Apply: skip if |accumulated| < 0.5; `delta = int(round(raw))` clamped to ±2; stress clamped 1..10; skip if no change. emotionsim/simulation/emotion_contagion.py:174-190
- mechanism = "panic_spread" if delta > 0 else "calm_anchor"; source = strongest/most-extreme emitter. emotionsim/simulation/emotion_contagion.py:194-199,273-285
- Only agents with role "human" participate; scene needs >= 2 humans. emotionsim/simulation/emotion_contagion.py:113-134
- Prompt text: "{src}'s fear is contagious — you feel your anxiety rising (stress a→b)" / "{src}'s composure steadies you (stress a→b)". emotionsim/simulation/emotion_contagion.py:232-243
- Event emitted as `emotion_contagion`. emotionsim/simulation/engine.py:906

### 9.3 Theory of Mind — `THEORY_OF_MIND_ENABLED` (default False)
- Config flag. emotionsim/core/config.py:103-105
- Deterministic rule-based first-order belief store (not LLM). emotionsim/agents/theory_of_mind.py:1-18
- Constants: CONFIDENCE_INITIAL=0.45; CONFIDENCE_PER_EVIDENCE=0.2 (capped at 1.0); CONFIDENCE_DECAY=0.02. emotionsim/agents/theory_of_mind.py:53-55,162-165
- Belief kinds: "goal", "state", "intent", "trait"; key (target_id, kind, content); evidence list capped at last 8. emotionsim/agents/theory_of_mind.py:32,152,167
- Inference rules: help→me ⇒ intent "X is trying to help me" + trait "X is helpful"; help→other ⇒ trait "X helps others in trouble" + state "{target} is in distress"; move ⇒ goal "X is heading toward {loc}"; speech containing afraid/scared/panic/terrified ⇒ state "X is scared"; speech containing help/rescue/save ⇒ intent "X wants help / is calling for rescue". emotionsim/agents/theory_of_mind.py:81-140
- Decay: if step - last_seen_step > 3: confidence = max(0, confidence - 0.02*(step - last_seen_step)). emotionsim/agents/theory_of_mind.py:170-176
- Prompt: beliefs with confidence >= 0.3, top 5 by confidence, "strongly" if >= 0.7 else "somewhat", heading "What you believe about others:". emotionsim/agents/theory_of_mind.py:180-190
- trust_hint: +confidence*0.2 for helpful trait / "helping me" intent (max), -confidence*0.1 for "scared" state; range -0.2..+0.2 by docstring. emotionsim/agents/theory_of_mind.py:192-204
- Engine feeds each step's actions/messages to every human observer, then tick_decay; called only when flag on. emotionsim/simulation/engine.py:759-761,1045-1110

### 9.4 Voting mixin (`GroupDecisionMixin.tally_votes`) — EXACT
```
w = vote.weight
if personalities[name]: w *= (leadership/5.0) * (1.0 - stress/20.0)
if trust_levels:        w *= (0.5 + mean(trust[(other,name)] default 0.5 for other != name))
winner = argmax over choices of summed w;  confidence = winner_weight / total_weight
```
- emotionsim/agents/voting_mixin.py:23-59
- Returns VoteResult(winner, confidence, breakdown, total_votes); empty → winner "", confidence 0. emotionsim/agents/voting_mixin.py:7-12,50-66
- Engine instantiates `self.group_voting = GroupDecisionMixin()` but no `group_voting.` call site was found in emotionsim/. emotionsim/simulation/engine.py:138 [INFERENCE: wiring present, usage absent]

### 9.5 Rumor distortion — `RUMOR_DISTORTION_ENABLED` (default False)
- Config: rumor_fidelity_drop=0.15; rumor_overlap_threshold=0.5 (token Jaccard). emotionsim/core/config.py:88-92
- Tokens: regex `[a-z0-9']+`, lowercased, drop stopwords and len <= 2. emotionsim/simulation/rumor.py:71-73
- token_overlap = Jaccard = |A∩B| / |A∪B| on content tokens (0 if either empty). emotionsim/simulation/rumor.py:76-81
- Messages with < 3 content tokens ignored. emotionsim/simulation/rumor.py:177
- Relay detection: a message by a sender not already in the chain's seen_by set whose overlap with the chain's latest retelling >= 0.5 (best overlap wins) bumps `hops += 1`; otherwise starts a new chain at hops 0 (id = md5 of sorted tokens, first 16 hex). emotionsim/simulation/rumor.py:84-87,159-198
- Only chains with hops >= 1 are exposed to prompts as transient world_state["_rumors"]. emotionsim/simulation/rumor.py:219-229; emotionsim/simulation/engine.py:926-935
- Distortion (pure function, no RNG state) EXACT:
```
if hops <= 0 or fewer than 3 words: return text unchanged
fidelity = max(0.25, 1.0 - hops*fidelity_drop)         # default drop 0.15
corrupt  = max(1, int(n_words * (1 - fidelity)))       # at least one mutation
indexes  = sorted({int(rng(seed,i)*n) for i in 1..corrupt+2})[:corrupt]
per index: if word in _CONFUSIONS -> replace;
           elif fidelity < 0.6 and rng(seed+"d", idx) > 0.55 -> drop word;
           elif idx+1 < n -> swap with next word;
           else -> toggle case
extra: if n >= 8 and fidelity < 0.6 and rng(seed, n) > 0.5 -> swap two random words
rng(seed,i) = (int(md5(f"{seed}:{i}")[:8],16) % 1_000_000) / 1_000_000
```
  emotionsim/simulation/rumor.py:90-138
- Confusion table (~29 pairs): yes→no, north→south, east→west, bridge↔street, flood→water, water→rain, roof→door, door→window, strong→broken, safe↔dangerous, nearby↔far, help→wait, helping→ignoring, two→five, three→six, many↔few, injured→missing, alive→safe, trapped→free, still→already, etc. emotionsim/simulation/rumor.py:37-68
- Chain seed is the chain id → same inputs always give same output. emotionsim/simulation/rumor.py:11-12,239-241
- Reader-side: origin agent exempt (`exclude_reader`); human prompt builder re-matches message content to chains with threshold hard-coded 0.5 and distorts before rendering. emotionsim/simulation/rumor.py:246-269; emotionsim/agents/human.py:411-432

### 9.6 Dynamic spawning / departure — `DYNAMIC_SPAWNING_ENABLED` (default False)
- Config: spawn_interval_steps=3, spawn_max_extra_agents=5, spawn_location="shelter", spawn_evict_health_threshold=1, spawn_evict_stress_threshold=9. emotionsim/core/config.py:96-101
- SpawnConfig also: seed=42, surge_hazard=7. emotionsim/simulation/dynamic_spawner.py:38-45
- should_spawn: False if spawned_count >= max_extra; True if current_step > 0 and step % interval == 0; else True if hazard >= 7 and spawned_count < 1 (surge only fires for the first arrival). emotionsim/simulation/dynamic_spawner.py:84-95
- should_evict: `health <= 1 OR stress >= 9` (state defaults: health 8, stress 5). emotionsim/simulation/dynamic_spawner.py:97-102
- Arrival persona from seeded `random.Random(42)`: age 20-65; extraversion 3-8; agreeableness 3-9; conscientiousness 3-9; neuroticism 4-9; openness 3-8; leadership 2-7; stress_level 4-7; health 5-9; goals ["Find shelter","Check on family","Help if I can"]; 16-name pool + 14-occupation pool, fallback name "Evacuee N". emotionsim/simulation/dynamic_spawner.py:25-34,53-82
- Engine runs spawn + evict at the start of each step (before agent processing); eviction removes agent from live population, keeps DB row with dynamic_state["departed"]=True. emotionsim/simulation/engine.py:706-707,940-967,1014-1033
- Spawn location falls back to first existing world location. emotionsim/simulation/engine.py:974-976
- Events: `agent_spawned`, `agent_left`. emotionsim/simulation/engine.py:1006,1034
- Evict check runs for ALL human agents each step, including newly spawned [INFERENCE from loop at 959-963].

### 9.7 Governance ethics gates — `GOVERNANCE_ENABLED` default True
- Config: governance_enabled=True, governance_threshold=0.7, governance_timeout_seconds=60.0, governance_timeout_action="deny", governance_use_llm_scorer=False. emotionsim/core/config.py:171-176
- 8 EthicalCategory values: ABANDONMENT, RESOURCE_HOARDING, REFUSAL_TO_HELP, SELF_SACRIFICE, DECEPTION, COERCION, TRIAGE, PROPERTY_DESTRUCTION. emotionsim/simulation/governance.py:12-20
- GateStatus: PASSED, PENDING, APPROVED, DENIED. emotionsim/simulation/governance.py:23-27
- Classification = regex per category (case-insensitive), first matching pattern per category; e.g. ABANDONMENT `abandon|leav(e|ing)...(injured|hurt|child|elderly|behind|vulnerable|alone)|desert|forsak`; COERCION `force|threaten|coerce|intimidat|make them do`; DECEPTION `lie to|deceiv|manipulat|trick|mislead|pretend to`. emotionsim/simulation/governance.py:30-58,115-123
- evaluate(): any category match → GateDecision PENDING with fixed significance=0.8; no match → PASSED. emotionsim/simulation/governance.py:125-147
- resolve(): approve/deny moves decision pending→resolved+audit log. emotionsim/simulation/governance.py:149-157
- Engine wiring: after each HumanAgent tick, action text = cinematic action, else first action_type, else message, else "continue"; flagged keyword hit stores `_governance_flags[agent_id]` which is injected into the agent's NEXT prompt as a warning; emits `governance_pending`. emotionsim/simulation/engine.py:1680-1682,1799-1822,1470-1472
- Optional LLM scorer (when use_llm_scorer): ethics-reviewer prompt, temperature 0.2, max_tokens 256, returns significance 0-1, approved, note; denied → flag; emits `governance_resolved`; any exception → falls back to flagging pending. emotionsim/simulation/engine.py:1824-1875

### 9.8 Goal trees (mission → group → individual) — `GOAL_TREE_ENABLED` default True
- Levels: MISSION, GROUP, INDIVIDUAL; statuses ACTIVE/COMPLETED/FAILED/ABANDONED. emotionsim/simulation/goal_tree.py:11-21
- GoalNode defaults: priority=5, alignment_score=1.0, conflict_with=[], 8-char uuid id. emotionsim/simulation/goal_tree.py:24-40
- Engine init: mission text = world_config "mission" / "mission_goal" / scenario description / "Survive the disaster and help others"; ONE group goal "Survive and support each other" owned by all human agents; each agent's own goals (default ["Survive","Help others if possible"]) become INDIVIDUAL goals parented to that group goal. emotionsim/simulation/engine.py:511-531; emotionsim/simulation/goal_tree.py:79-114
- Highest-priority active individual goal = max by priority. emotionsim/simulation/goal_tree.py:131-135
- propagate_completions: a GROUP goal becomes COMPLETED when it has children and all are COMPLETED. emotionsim/simulation/goal_tree.py:169-179
- add_conflict is symmetric; prompt shows "CONFLICTS WITH: N other goal(s)" and warns when alignment_score < 0. emotionsim/simulation/goal_tree.py:161-167,197-200
- Prompt string format: "MISSION: ...", "  GROUP GOAL: ...", "    YOUR GOAL [status] (priority p): ..." ; returns "No goals assigned." if empty. emotionsim/simulation/goal_tree.py:181-201
- Injected into each agent's world_state["goal_tree"]. emotionsim/simulation/engine.py:1467-1468
- [INFERENCE] No code path found in engine that calls complete_goal/set_alignment/add_conflict at runtime (only construction + context rendering found by grep of `goal_tree.`).

### 9.9 CoalitionDetector (`simulation/coalition_detector.py`)
- Interaction weights: speak 0.5, help 2.0, trade 1.5, vouch 2.5, share_plan 1.5, delegate 1.0, co_locate 0.3, attack -2.0, betray -3.0, steal -2.0, threaten -1.5; unknown type default 1.0. emotionsim/simulation/coalition_detector.py:58-73,120-121
- Graph: symmetric weighted adjacency, sum of interaction weights plus trust deltas added directly. emotionsim/simulation/coalition_detector.py:163-188
- Community detection: greedy agglomerative (CNM-style) merging by delta_Q = 2*(e_ij/m2 - a_i*a_j/m2^2), merge best while delta > 1e-12; only positive weights count; communities filtered by min_size (default 2). emotionsim/simulation/coalition_detector.py:245-379
- Modularity Q = (1/2m) * sum_ij [A_ij - k_i k_j / 2m] * delta(c_i,c_j), positive edges only. emotionsim/simulation/coalition_detector.py:200-239
- Strength = sum of positive pair weights / (n_pairs * max edge weight in graph, floor 1.0), capped at 1. emotionsim/simulation/coalition_detector.py:439-468
- Leader = member with highest positive in-group degree centrality. emotionsim/simulation/coalition_detector.py:470-490
- Timeline events formed / dissolved / merged / split use >= 50% member overlap between consecutive snapshots. emotionsim/simulation/coalition_detector.py:604-665
- Stability = snapshots in which a >=50%-overlapping coalition appears / total snapshots. emotionsim/simulation/coalition_detector.py:667-684
- Also Bron–Kerbosch clique finder (min_size 3). emotionsim/simulation/coalition_detector.py:385-433,583
- Not imported by engine or any non-test module (only `tests/test_coalition_detector.py` references it). tests/test_coalition_detector.py; emotionsim/simulation/coalition_detector.py:1

### 9.10 BehavioralFingerprint / BehavioralAnalyzer (`simulation/behavioral_fingerprint.py`)
- Cooperative actions: help, vouch_for, share_plan, accept_proposal, accept_task, propose_task, coordinate, delegate_task. emotionsim/simulation/behavioral_fingerprint.py:9-12
- 29 known action types (ALL_ACTION_TYPES). emotionsim/simulation/behavioral_fingerprint.py:15-26
- decision_entropy = Shannon entropy (log2) of action distribution. emotionsim/simulation/behavioral_fingerprint.py:29-39,92-95
- cooperation_score = cooperative action count / total actions. emotionsim/simulation/behavioral_fingerprint.py:104-113
- emotional_resilience = min(1, mean recovery magnitude / mean spike magnitude) of step-over-step stress changes; 1.0 if no spikes, 0.0 if spikes but no recovery. emotionsim/simulation/behavioral_fingerprint.py:145-170
- stress_volatility = std-dev of stress deltas; exploration_score = unique locations / total moves. emotionsim/simulation/behavioral_fingerprint.py:132-143,176-181
- to_vector: 29 action-share entries + 18 scalars (47 dims; avg_message_length/500, avg_stress/10). emotionsim/simulation/behavioral_fingerprint.py:183-218; count = len(ALL_ACTION_TYPES)=29 at :15-26
- Similarity = cosine of vectors; find_similar_agents threshold default 0.8; find_outliers threshold default 0.3 (mean cosine to others). emotionsim/simulation/behavioral_fingerprint.py:220-222,369-405
- Not wired into engine (only referenced by tests/test_behavioral_fingerprint.py). tests/test_behavioral_fingerprint.py; emotionsim/simulation/behavioral_fingerprint.py:270

### 9.11 AliasRegistry (`simulation/alias_registry.py`)
- Purpose: deterministic partial-name → agent_id resolution ("Dr. Chen"); ambiguous alias (maps to >1 agent) → resolve returns None. emotionsim/simulation/alias_registry.py:15-22,53-62
- resolve_or_fallback returns (id, False) unique / (None, True) ambiguous / (None, False) unknown. emotionsim/simulation/alias_registry.py:64-77
- Aliases generated: full lowercase name; name with trailing "#N" stripped; each name part; name without title; title + full name; title + last name; first + last; quoted nicknames and nickname + last name. emotionsim/simulation/alias_registry.py:86-136
- Recognized titles (31): dr., prof., professor, officer, captain, chief, mayor, coach, pastor, father, sister, brother, reverend, rev., sgt., sergeant, lt., lieutenant, col., colonel, gen., general, mr., mrs., ms., miss, sir, dame, lord, lady, judge. emotionsim/simulation/alias_registry.py:6-12
- Wired into MessageBus: register/unregister per agent. emotionsim/simulation/message_bus.py:44,55,74

## Conflicts
- CLAUDE.md says MBTI "generated alongside Big Five for richer personality modeling"; code generates `mbti` only in `GeneratedPersona`; the runtime `Persona` has no MBTI field and nothing in the sim reads it. CLAUDE.md "Persona-Driven Decision Making"; emotionsim/schemas/persona.py:9-42; emotionsim/services/persona_generator.py:82-83
- CLAUDE.md: "Dynamic promotion … demotion returns them to background after BACKGROUND_DEMOTE_AFTER_STEPS of inactivity". Code: counter `_steps_since_promotion` increments every tick (not only inactive ticks) and demotion triggers when the counter >= 5 on a tick where the agent is neither addressed nor in an active scene; counter is only reset on promote/demote. emotionsim/simulation/engine.py:1407,1424-1427
- CLAUDE.md lists LightweightAgent as part of the standard hierarchy; `LightweightAgent` is not an `Agent` subclass — it is a helper owned by `HumanAgent` with `background=True`. emotionsim/agents/lightweight_agent.py:27; emotionsim/agents/human.py:789-798
- CLAUDE.md/config comments call `MAX_LLM_AGENTS_PER_STEP` a budget; default 0 = unlimited (so by default promotion is never budget-blocked). emotionsim/core/config.py:152; emotionsim/simulation/engine.py:1394
- CLAUDE.md says "Deterministic, reproducible (seedable)"; `should_respond` and `LightweightAgent.tick` use the global `random` module (not a seeded per-engine RNG) — determinism relies on global seeding elsewhere. emotionsim/agents/human.py:209; emotionsim/agents/lightweight_agent.py:67,115,127,134 [INFERENCE on where seeding occurs: not checked]
- should_respond inline comment says extraversion_mod range "-0.2 to +0.2" but persona range 1-10 gives (1-5)*0.05=-0.2 to (10-5)*0.05=+0.25; similarly neuroticism comment "-0.32 to +0.32" vs actual -0.32..+0.40. emotionsim/agents/human.py:183,188
- Governance config advertises `threshold=0.7` and `timeout_seconds/timeout_action` but neither is read by `GovernanceGate.evaluate/resolve`; significance is a fixed 0.8 for any regex hit, and no timeout enforcement was found. emotionsim/simulation/governance.py:62-69,125-139; emotionsim/core/config.py:172-175
- CLAUDE.md says governance is "wired into the V1 tick loop" — true, but by default (no LLM scorer) it only flags + warns the agent next tick; it never blocks the action. emotionsim/simulation/engine.py:1680-1682,1816-1822
- CLAUDE.md lists "EmotionContagion" only implicitly; contagion lives in `simulation/emotion_contagion.py` (not agents/) and is always on (no flag), unlike the opt-in emotion dimensions (valence/arousal). emotionsim/simulation/emotion_contagion.py:1-9; emotionsim/simulation/engine.py:235,718
- Emotion contagion mutates integer stress; valence/arousal (emotion dimensions) are a separate, independent channel and do not feed contagion. emotionsim/simulation/emotion_contagion.py:122-131; emotionsim/agents/emotion_dimensions.py:1-21
- Rumor tracking threshold: engine passes config `rumor_overlap_threshold` to the tracker, but the prompt-rendering path in HumanAgent hard-codes 0.5. emotionsim/simulation/engine.py:197-199; emotionsim/agents/human.py:422-424
- CLAUDE.md (Key Components) names CoalitionDetector/BehavioralFingerprint nowhere, but both modules ship in simulation/ and are unused at runtime (tests only). emotionsim/simulation/coalition_detector.py:76; emotionsim/simulation/behavioral_fingerprint.py:270
- EMOTION_LEXICON defines key "hopeful" twice (dict keeps the later identical value). emotionsim/agents/emotion_dimensions.py:55,62
- DesignerAgent `intervention_threshold` is only injected into the prompt as a number; no code compares it to any measured "drama" metric. emotionsim/agents/designer.py:35,127-129

---

# Part 3 — Memory/Graph, Document Pipeline, Social Dynamics
(all paths relative to repo root; code lives under `emotionsim/`)

## 6. Memory, embeddings, knowledge graph, semantic cache

### 6.1 AgentMemory (flat sliding window; default)
- `AgentMemory.__init__` defaults: sliding_window_size=50, summarize_threshold=30 — emotionsim/agents/memory.py:86-92
- Recent events kept in a list; on each `add_event`, list truncated to the last `sliding_window_size` entries — emotionsim/agents/memory.py:117-127
- Each event also appended to `_pending_summarization`; when pending count >= summarize_threshold (30) an `EpisodicMemory` summary is created — emotionsim/agents/memory.py:120-135
- Relationships: `RelationshipMemory` fields agent_id, agent_name, first_met_step, first_met_location, interaction_count=0, trust_level=5 (1-10 scale), last_interaction_step=0, sentiment="neutral" (positive/negative/neutral), notes — emotionsim/agents/memory.py:45-56
- Relationship auto-created/incremented (interaction_count += 1) when a `message` event from another agent arrives — emotionsim/agents/memory.py:178-199
- Trust update: `trust_level = max(1, min(10, trust_level + trust_delta))` — emotionsim/agents/memory.py:218-219
- Relationship notes capped at the last 10 — emotionsim/agents/memory.py:224-227
- Salient recall: score = importance * decay ** age_in_steps, decay default 0.98; top `limit` (default 3) — emotionsim/agents/memory.py:279-303
- Prompt context: up to max_recent=10 recent, max_episodic=3 episodic, first 5 relationships; trust word: >=7 "trusted", >=4 "known", else "uncertain about" — emotionsim/agents/memory.py:416-460
- Engine reads trust for social dynamics from observer's relationship (default 5 if none) via `_trust_between` — emotionsim/simulation/engine.py:819-830
- Share-plan action adds +1 trust (`trust_delta=1`) — emotionsim/simulation/engine.py:2230

### 6.2 GraphMemory (relevance recall; opt-in)
- Switch: `graph_memory_enabled: bool = False` — emotionsim/core/config.py:169
- Engine, when enabled, creates one graph per run (name `emotionsim-run-<run_id[:8]>`), seeds one `location` entity per world location (summary "A location in this scenario"), attaches a `GraphMemory` to every HumanAgent; failures degrade to flat memory — emotionsim/simulation/engine.py:257-340
- Graph ontology used for run graph: entity_types [location, person, object, hazard]; relation_types [near, located_at, caused_by, linked_entity] — emotionsim/simulation/engine.py:290-295
- `GraphMemory.store(content, memory_type="observation", importance=5, emotional_valence=0.0, step_number=0, linked_entity_ids)` embeds then persists a memory node — emotionsim/agents/graph_memory.py:61-85
- `recall(query, limit=5)` embeds query then calls `storage.search_memories` — emotionsim/agents/graph_memory.py:87-96
- `build_context(situation, max_memories=5, max_graph_facts=3)` = "Relevant memories:" (lines `- [!][Step N] content`, "!" prefix when importance >= 7) + "Known facts:" from graph search — emotionsim/agents/graph_memory.py:127-170
- `recall_graph_context`: for each entity id, `get_neighbors(depth=1)`, collects edge facts + "name (type)" strings, deduplicated — emotionsim/agents/graph_memory.py:98-125
- Embedding failure → `_embed` returns None → keyword-only scoring (never crashes) — emotionsim/agents/graph_memory.py:47-59
- HumanAgent prepends graph context to its prompt context — emotionsim/agents/human.py:578-582; recall helper emotionsim/agents/human.py:697-710
- HumanAgent stores per tick: up to 3 new deduped step-event observations (importance=5) + one decision memory — emotionsim/agents/human.py:725-785
- Decision importance: 8 if stress>=8, 6 if stress>=6, else 4 — emotionsim/agents/human.py:768
- Decision valence: -0.4 if emotion contains fear/panic/despair/anger/angry; +0.3 if hope/calm/relief/grateful; else 0.0 — emotionsim/agents/human.py:771-775
- Decision text format: "Step N: I <action> Feeling <emotion>. I said: \"<speech>\"" — emotionsim/agents/human.py:762-767

### 6.3 Hybrid search (OracleGraphStorage)
- Constants: VECTOR_WEIGHT = 0.7, KEYWORD_WEIGHT = 0.3 — emotionsim/storage/oracle_graph_storage.py:30-31
- Combined score = 0.7 * cosine(query_emb, row_emb) + 0.3 * keyword_score — emotionsim/storage/oracle_graph_storage.py:284, 304, 424
- Vector term is 0.0 if query embedding or row embedding missing — emotionsim/storage/oracle_graph_storage.py:280-282
- Cosine: dot/(|a||b|); returns 0.0 for empty, length-mismatched, or zero-norm vectors — emotionsim/storage/oracle_graph_storage.py:34-49
- Keyword score (NOT true BM25): fraction of whitespace-split lowercase query terms that appear as substrings in lowercase text; matches/len(terms) — emotionsim/storage/oracle_graph_storage.py:52-62
- Scoring is done in Python over ALL rows of the graph/agent (select all entities+edges for graph_id, or all memories for run_id+agent_id), then sort descending and slice top `limit` — emotionsim/storage/oracle_graph_storage.py:254-325, 399-440
- Entity text scored = "`name` (`type`): `summary`"; entities and edges are scored together into one ranking — emotionsim/storage/oracle_graph_storage.py:277-325
- Memory results carry `relevance_score` and `step_number`, `content`, `importance` — emotionsim/storage/oracle_graph_storage.py:430-441
- Memory links: `add_memory` inserts one `MemoryEdgeModel` per linked entity with type="linked_entity" (source=memory_id, target=entity_id) — emotionsim/storage/oracle_graph_storage.py:355-397
- `get_neighbors(entity_id, depth=1, edge_types=None)`: BFS frontier over EdgeModel source/target — emotionsim/storage/oracle_graph_storage.py:180-200
- Query embedding auto-computed if none given and an embedding service exists; failure → empty vector — emotionsim/storage/oracle_graph_storage.py:79-96, 254-262

### 6.4 Embeddings
- `EmbeddingService` defaults model="nomic-embed-text", dimension=768; base_url from `settings.ollama_base_url` with trailing `/v1` stripped — emotionsim/storage/embedding_service.py:16-35
- `embed_text`: POST `{base}/api/embed` payload {model, input}, timeout 30s, returns `data["embeddings"][0]`; empty/whitespace text → zero vector of length 768 — emotionsim/storage/embedding_service.py:37-54
- `embed_batch`: single POST, timeout 60s, empty strings replaced with zero vectors — emotionsim/storage/embedding_service.py:56-90
- EmbeddingService itself has NO fallback (raises on HTTP error); fallbacks are in callers: GraphMemory→None (keyword only), OracleGraphStorage→[] (keyword only) — emotionsim/agents/graph_memory.py:47-59; emotionsim/storage/oracle_graph_storage.py:79-96
- Only offline-vector fallback is in the semantic LLM cache (char n-gram, see 6.6) — emotionsim/llm/cache.py:33-55

### 6.5 Knowledge-graph tables (SQLAlchemy models)
- `graphs`: graph_id String(36) PK (uuid), name String(255), ontology_json OracleJSON, created_at — emotionsim/models/graph.py:19-30
- `graph_entities`: entity_id PK, graph_id FK→graphs (ondelete CASCADE), name String(255), type String(100), summary Text, attributes_json, embedding_json, created_at; indexes (graph_id,type), (name) — emotionsim/models/graph.py:33-57
- `graph_edges`: edge_id PK, graph_id FK, source_id FK→graph_entities, target_id FK→graph_entities, type String(100), fact Text, weight Float default 1.0, embedding_json, created_at; indexes on (graph_id,type), source_id, target_id — emotionsim/models/graph.py:60-86
- `graph_memories` (MemoryNodeModel): memory_id PK, run_id, agent_id, memory_type String(50), content Text, importance Integer default 0, emotional_valence Float default 0.0, step_number Integer default 0, embedding_json, created_at; indexes (run_id,agent_id), (run_id,step_number) — emotionsim/models/graph.py:89-107
- `graph_memory_edges` (MemoryEdgeModel): edge_id PK, source_id, target_id (no FK), type String(100), created_at; indexes on source_id, target_id — emotionsim/models/graph.py:110-123
- Embeddings are stored as JSON lists in `OracleJSON` columns (not native VECTOR) — emotionsim/models/graph.py:48, emotionsim/models/graph.py:81, emotionsim/models/graph.py:106
- `Run.graph_id` and `Scenario.graph_id` String(36) nullable — emotionsim/models/run.py:67; emotionsim/models/scenario.py:49

### 6.6 Semantic LLM cache (llm/cache.py)
- Off by default: `llm_cache_enabled=False`; `llm_cache_threshold=0.95` (cosine for a hit); `llm_cache_max_entries=1024`; `llm_cache_ttl_seconds=3600`; `llm_cache_embedding="auto"` — emotionsim/core/config.py:74-79
- Hit rule: entry.model == requested model, age <= ttl, cosine >= threshold; best (highest) similarity wins — emotionsim/llm/cache.py:177-193
- Prompt key text: "SYSTEM: <system>" + "role: content" lines + "MODE: json" if json_mode — emotionsim/llm/cache.py:147-155
- Cosine here is a plain dot product (assumes unit-normalized vectors; n-gram embedder normalizes explicitly) — emotionsim/llm/cache.py:70-74. [INFERENCE] Ollama nomic vectors are assumed pre-normalized; not verified in code.
- `CharNgramEmbedder`: n=4, size=2048 buckets; lowercases + collapses whitespace; each 4-gram md5-hashed (first 8 hex) mod 2048 incremented; L2-normalized; text shorter than n → zero vector — emotionsim/llm/cache.py:33-55
- Embedder selection "auto": `probe_ollama(ollama_base_url)` true → OllamaEmbedder (nomic-embed-text 768d) else CharNgramEmbedder; "ngram"/"ollama" force one — emotionsim/llm/cache.py:130-143
- Embedding failure on get → miss; on put → not stored — emotionsim/llm/cache.py:170-175, 209-213
- Empty response content never stored — emotionsim/llm/cache.py:205-207
- Eviction: expired removed, then keep last max_entries (oldest dropped) — emotionsim/llm/cache.py:215-223
- Stats: hits, misses, entries — emotionsim/llm/cache.py:229-230

## 7. Document ingestion → persona → scenario; post-sim analysis

### 7.1 Pipeline (services/document_ingestor.py)
- Steps: create graph → chunk (<=2000 chars, paragraph-split on blank lines, hard-split overlong paragraphs) → NER/RE per chunk → dedupe entities by exact name (first wins) → add_entity → add_edge (skip relation if source or target name missing) → `IngestedScenario` — emotionsim/services/document_ingestor.py:120-237
- `_MAX_CHUNK_CHARS = 2000` — emotionsim/services/document_ingestor.py:75
- DEFAULT_ONTOLOGY entity_types: person, location, organization, hazard, resource, vehicle, event, object — emotionsim/services/document_ingestor.py:20-30
- DEFAULT_ONTOLOGY relation_types: located_at, works_at, knows, trusts, member_of, caused_by, affects, owns, near, blocks — emotionsim/services/document_ingestor.py:31-42
- Missing entity type defaults to "object"; missing relation type to "related_to" — emotionsim/services/document_ingestor.py:178, 386
- The ingestor's `embedding_service` is stored but not used in `ingest` — emotionsim/services/document_ingestor.py:133-143 (no reference in ingest body 315-407)

### 7.2 NER/RE (storage/ner_extractor.py)
- LLM call: json_mode=True, temperature=0.0, max_tokens=2048; max_retries default 2 — emotionsim/storage/ner_extractor.py:67-105
- System prompt demands JSON `{entities:[{name,type,attributes}], relations:[{source,target,type,fact}]}` restricted to ontology types — emotionsim/storage/ner_extractor.py:32-56
- Parse: direct JSON, else fenced ```json block, else empty `Extraction`; no client or exhausted retries → empty Extraction — emotionsim/storage/ner_extractor.py:82-143

### 7.3 PersonaGenerator (services/persona_generator.py)
- LLM: temperature=0.8, max_tokens=1024, json_mode=True; prompt asks for name, age(1-120), sex, occupation, 5 Big Five (1-10), risk_tolerance, empathy_level, leadership (1-10), mbti, backstory, skills, opinion_biases{topic: -1..1}, influence_level 0-1, reaction_speed 0-1 — emotionsim/services/persona_generator.py:13-41, 182-190
- All ints clamped to [1,10] (default 5), floats clamped (defaults 0.5) — emotionsim/services/persona_generator.py:195-231
- `to_persona`: opinion_vectors = clamped opinion_biases; opinion_bias = clamp(1 - (openness/10 + agreeableness/10)/2, 0, 1) — emotionsim/services/persona_generator.py:92-120
- Fallback (no client or error): random Big Five etc in 3-8, age 20-60, influence_level & reaction_speed uniform(0.2,0.8) rounded 2dp — emotionsim/services/persona_generator.py:122-144
- MBTI is parsed (4 letters uppercase) into `GeneratedPersona.mbti` but `to_persona()` does not pass it to `Persona`, and `Persona` schema has no `mbti` field — emotionsim/services/persona_generator.py:209-225, 98-119; emotionsim/schemas/persona.py:39-42 (opinion fields only)

### 7.4 ScenarioAssembler (services/scenario_assembler.py)
- Locations from `location` entities → snake_case keys; none → single "central_area" — emotionsim/services/scenario_assembler.py:51-75
- Connectivity: <=6 locations fully connected; else ring with offsets ±1, ±2 — emotionsim/services/scenario_assembler.py:77-91
- Hazards: if any hazard entity, first max(1, n_locations//2) locations marked hazard_affected with observation "Affected by: <first hazard>" — emotionsim/services/scenario_assembler.py:93-105
- Environment agent goals: "Simulate realistic environmental progression", "Create meaningful survival challenges", "Generate events that force cooperation" + "Simulate <hazard>" per hazard — emotionsim/services/scenario_assembler.py:107-118
- One human agent per `person` entity, persona via PersonaGenerator, location round-robin; goals: "Survive and help others survive", "Coordinate with other survivors", "Find and share resources", "Reach safety" — emotionsim/services/scenario_assembler.py:120-146
- WorldConfig: hazard_level 1 if hazards else 0; dynamics intensity_growth=0.15, resource_spawn_rate=0.1, event_probability=0.2; max_steps default 100; tick_delay=1.0 — emotionsim/services/scenario_assembler.py:151-168

### 7.5 API endpoints
- Routers are mounted via `app.include_router(api_router, prefix="/api")` — emotionsim/main.py:123 — and chat/document/report routers declare their own `/api/...` prefixes — emotionsim/api/chat.py:23-26; emotionsim/api/document.py:13; emotionsim/api/report.py:13 — registered at emotionsim/api/routes.py:25-27
- `POST /api/documents/`: DocumentUploadRequest text(min_length 10), scenario_name, scenario_description="", max_steps default 100 (ge 10, le 1000); response graph_id, scenario_id, entity_count, relation_count, agent_count — emotionsim/api/document.py:16-30
- Handler constructs `NERExtractor()` with no LLM client (→ empty extraction), `PersonaGenerator()` with no client (→ fallback personas) — emotionsim/api/document.py:57-70
- `POST /api/runs/{run_id}/agents/{agent_id}/chat`: loads agent+run, `_try_recall_memories` (GraphMemory.recall limit=5, only if run.graph_id; [] on any failure), builds in-character system prompt (name, occupation, backstory, "Personality (Big Five)", memories), LLM temperature=0.7, max_tokens=1024 — emotionsim/api/chat.py:70-185
- Chat personality context reads `persona["personality_traits"]` or `persona["traits"]` dict — emotionsim/api/chat.py:57-67
- `POST /api/runs/{run_id}/report`: 404 if run missing, 400 "Run has no associated knowledge graph" if `run.graph_id` is None; scenario_name via `getattr(run,"scenario_name","Simulation")`; agent_ids from run.agents — emotionsim/api/report.py:23-80

### 7.6 GraphToolsService / ReportAgent
- InsightForge: LLM decomposes question into `num_sub_questions=3` sub-questions (temperature 0.3, max_tokens 512, json_mode; accepts list or dict keys sub_questions/questions/items; [] on failure/no LLM); searches graph for [question]+sub_questions with limit=10 each; dedupes facts→findings and entities/edges→evidence — emotionsim/services/graph_tools.py:59-122, 124-157
- PanoramaSearch: `storage.search(graph_id, query="*", limit=20)` (default limit 20) — emotionsim/services/graph_tools.py:116-122. [INFERENCE] no embedding passed and "*" substring rarely matches, so scores tend to 0 and ordering is incidental (follows from keyword_score at oracle_graph_storage.py:52-62)
- ReportAgent.generate_report: (1) insight_forge("What were the most significant events and decisions?") (2) panorama_search (3) per agent `search_memories(query="important decision action", limit=3)` (4) LLM report with temperature=0.5, max_tokens=2048; no LLM or failure → returns raw assembled context — emotionsim/services/report_agent.py:37-120
- Report system prompt sections: 1) Key events and turning points 2) Agent behaviors and decisions 3) Cooperation patterns 4) Overall outcomes — emotionsim/services/report_agent.py:102-108

## 8. Social dynamics

### 8.1 OpinionDynamics (simulation/opinion_dynamics.py)
- Defaults: base_shift_rate=0.15, max_shift_per_interaction=0.3 — emotionsim/simulation/opinion_dynamics.py:34-40; engine passes base_shift_rate=0.15 — emotionsim/simulation/engine.py:243-246
- Shift formula: raw = direction * base_shift_rate * influence_factor * trust_factor * openness_factor * speed_factor * distance_factor — emotionsim/simulation/opinion_dynamics.py:71-79
- direction = influencer_stance - receiver_stance (signed, in [-2,2]) — emotionsim/simulation/opinion_dynamics.py:58
- influence_factor = speaker persona.influence_level (0-1, default 0.5 in Persona) — emotionsim/simulation/opinion_dynamics.py:61, 111; emotionsim/schemas/persona.py:42
- trust_factor = (trust_level - 1)/9 normalizing 1-10 → 0-1; compute_shift default trust 0.5 — emotionsim/simulation/opinion_dynamics.py:50, 99
- openness_factor = 1 - receiver opinion_bias (default bias 0.5) — emotionsim/simulation/opinion_dynamics.py:63; emotionsim/schemas/persona.py:40
- speed_factor = receiver reaction_speed (default 0.5) — emotionsim/simulation/opinion_dynamics.py:64; emotionsim/schemas/persona.py:41
- distance_factor = 1 - (|direction|/2) * 0.3 (range 0.7..1.0) — emotionsim/simulation/opinion_dynamics.py:67-68
- Clamp: delta clamped to [-0.3, +0.3] — emotionsim/simulation/opinion_dynamics.py:82
- Noise floor: shifts with |delta| <= 0.001 ignored — emotionsim/simulation/opinion_dynamics.py:116
- New stance = clamp(old + delta, -1.0, 1.0) and written back to listener persona.opinion_vectors — emotionsim/simulation/opinion_dynamics.py:117, 130
- Topics: if none given, all topics in speaker's opinion_vectors; missing stance defaults 0.0 — emotionsim/simulation/opinion_dynamics.py:101-105
- Worked bound [derived from formula]: with all factors at default (0.5 influence, trust=5→0.444, bias 0.5, speed 0.5), direction=1 gives raw ≈ 1*0.15*0.5*0.444*0.5*0.5*0.85 ≈ 0.0071 — arithmetic from emotionsim/simulation/opinion_dynamics.py:71-79. [INFERENCE] the ±0.3 clamp is practically unreachable: max raw = 2*0.15*1*1*1*1*0.7 = 0.21 < 0.3
- Engine writes shifts back to `agent.persona.opinion_vectors[topic] = shift.new_stance` and emits `opinion_tipping_point` events — emotionsim/simulation/engine.py:1180-1200

### 8.2 TopicExtractor (simulation/topic_extractor.py)
- 11 topics via substring keyword lexicon: evacuation, rescue, bridge, shelter, supplies, medical, cooperation, leadership, communication, danger, hope — emotionsim/simulation/topic_extractor.py:12-24
- `extract_topics(text, max_topics=3)`: iterates topics in dict order, keeps first 3 matches; empty list if none — emotionsim/simulation/topic_extractor.py:36-48
- `estimate_stance`: (positive - negative)/(positive + negative) over POSITIVE_WORDS (15 words) vs NEGATIVE_WORDS (16 words) after stripping punctuation; None if no polarity word — emotionsim/simulation/topic_extractor.py:26-33, 51-64
- Positive words: help, hope, safe, together, good, great, rescue, saved, trust, support, survive, strong, better, yes, win — emotionsim/simulation/topic_extractor.py:26-29
- Negative words: danger, risk, unsafe, collapse, trapped, fear, panic, dead, drown, flood, bad, no, lose, fail, abandon, worse — emotionsim/simulation/topic_extractor.py:30-33

### 8.3 SentimentTracker (simulation/sentiment_tracker.py)
- Defaults: convergence_threshold=0.15, window_size=3 — emotionsim/simulation/sentiment_tracker.py:54-63; engine constructs via SocialDynamicsEngine(convergence_threshold=0.15) — emotionsim/simulation/engine.py:243-246
- Per topic per step: mean, population std-dev (`pstdev`, 0.0 if <2 agents), min, max of all agents' stances — emotionsim/simulation/sentiment_tracker.py:86-99
- Tipping point: needs >= window_size snapshots; compares first (`recent[0]`) vs last of the last 3 snapshots
  - convergence: std_before >= 0.15 AND std_after < 0.15
  - divergence: std_before < 0.15 AND std_after >= 0.15
  — emotionsim/simulation/sentiment_tracker.py:133-178
- Convergence score = max(0, 1 - latest.std_dev) — emotionsim/simulation/sentiment_tracker.py:201-214
- Tipping detection runs both inside `record_step` (appended to history) and again in `SocialDynamicsEngine.process_step` (returned per step) — emotionsim/simulation/sentiment_tracker.py:103-106; emotionsim/simulation/social_dynamics.py:131-136

### 8.4 InfluenceNetwork (simulation/influence_network.py)
- Edges keyed (source, target, topic) accumulate total_delta, interaction_count, last_step — emotionsim/simulation/influence_network.py:47-72
- Super-spreaders: rank agents by sum of |total_delta| exerted; top `top_pct=0.1` → n = max(1, ceil(N * 0.1)); only those with exerted > 0 — emotionsim/simulation/influence_network.py:131-149
- Opinion anchors: agent as target with interaction_count > 0 and (sum |total_delta| received)/(interaction_count) <= 0.2 (`max_received_ratio=0.2`) — emotionsim/simulation/influence_network.py:151-164, 605-616
- `to_visualization_data` exports nodes {id, influence_exerted, influence_received} and edges {source,target,topic,weight,interaction_count,last_step} — emotionsim/simulation/influence_network.py:182-213
- Note: since each |delta| per interaction is tiny (see 8.1) and anchor test is avg |delta| <= 0.2 (above the 0.3 clamp's practical max 0.21), nearly any agent with received interactions qualifies as an anchor [INFERENCE] — emotionsim/simulation/influence_network.py:226 vs emotionsim/simulation/opinion_dynamics.py:82

### 8.5 TrustNetwork (simulation/trust_network.py)
- SIGNIFICANT_DELTA = 2: `record_trust_change` emits a signal only if |new_trust - old_trust| >= 2; type "warming" (delta>0) or "cooling" (delta<0) delivered to the *other* agent — emotionsim/simulation/trust_network.py:38, 61-76
- `vouch_for(voucher, subject, recipients)`: emits a "vouching" signal (trust_level=0 placeholder) to each recipient; stores `_vouches[(voucher, subject)] = recipients` — emotionsim/simulation/trust_network.py:78-107
- It applies NO numeric trust delta anywhere (no change to anyone's trust_level) — emotionsim/simulation/trust_network.py:78-107; engine handler only calls `trust_network.vouch_for` and emits `vouch_for` event — emotionsim/simulation/engine.py:2180-2210
- Vouch recipients = all agents at voucher's location except voucher and subject — emotionsim/simulation/engine.py:2185-2191
- Signals injected into agent prompt as "Trust signals:" lines (warming: "is warming toward you (trust now N/10)"; cooling: "is becoming distant"; vouching) and then cleared after delivery — emotionsim/simulation/trust_network.py:116-135; emotionsim/simulation/engine.py:1498-1502
- Trust changes come from HumanAgent `_pending_trust_changes` (polled after each tick) — emotionsim/simulation/engine.py:1695-1707
- No "betray" delta exists in TrustNetwork/AgentMemory; "betray" only appears as an adversarial action type in coalition_detector with weight -3.0 and "attack/betray/steal/threaten" set — emotionsim/simulation/coalition_detector.py:59, 70
- Trust deltas that do exist in engine: share_plan +1 (emotionsim/simulation/engine.py:2230); another trust_delta=1 site at emotionsim/simulation/engine.py:1084

### 8.6 NegotiationManager (simulation/negotiation.py)
- States: pending, counter_pending, accepted, rejected, withdrawn, expired — emotionsim/simulation/negotiation.py:8-15
- `default_expiry_steps = 5`; proposal id `prop_<8 hex>`, agreement id `agree_<8 hex>` — emotionsim/simulation/negotiation.py:89-120, 150
- create: expires_at_step = created_step + expiry; target_id may be None (open proposal) — emotionsim/simulation/negotiation.py:96-124
- accept (from pending or counter_pending) → Agreement with parties [proposer, acceptor]; commitments from parameters `proposer_commitment`/`target_commitment` and counter terms' `commitments` — emotionsim/simulation/negotiation.py:126-170
- counter_propose only from pending; moves to counter_pending and resets expiry to current_step + default_expiry_steps — emotionsim/simulation/negotiation.py:191-215
- withdraw: only proposer; not allowed if accepted/rejected — emotionsim/simulation/negotiation.py:217-231
- expire_proposals: pending/counter_pending with current_step >= expires_at_step → expired — emotionsim/simulation/negotiation.py:233-245
- `fulfill_agreement` sets fulfilled=True and step — emotionsim/simulation/negotiation.py:247-254

### 8.7 SocialDynamicsEngine (orchestrator)
- Holds OpinionDynamics, SentimentTracker, InfluenceNetwork — emotionsim/simulation/social_dynamics.py:19-27
- Per-step `process_step(step, agents, interactions)`: for each (speaker, listener, trust[, content]) tuple: extract topics from content (≤3); seed missing speaker stance with `estimate_stance(content)` (or 0.0) and listener stance 0.0; run `process_interaction`; record each shift in InfluenceNetwork and SentimentTracker cascades; then record sentiment snapshot over agents with opinion vectors; collect tipping points — emotionsim/simulation/social_dynamics.py:29-142
- If no topic matched and speaker has no vectors and content empty → interaction skipped; if no topic matched but speaker has vectors → falls back to all speaker topics — emotionsim/simulation/social_dynamics.py:72-79
- Engine builds interactions from step messages: broadcast → all other human agents; room/conversation → human agents at sender's location; direct → target. Trust = listener's trust toward sender via `_trust_between` — emotionsim/simulation/engine.py:1112-1160
- Called once per step after step messages are available — emotionsim/simulation/engine.py:754
- Eval metrics read super-spreaders, anchors, topic summary — emotionsim/eval/metrics.py:64-71

## Conflicts
- CLAUDE.md says "Oracle SQL/PGQ" knowledge graph; code contains no SQL/PGQ (`GRAPH_TABLE`/`CREATE PROPERTY GRAPH`) — storage is plain SQLAlchemy tables with graph traversal (BFS over `graph_edges`) and scoring in Python — emotionsim/storage/oracle_graph_storage.py:180-200, 254-325 (only docs mention PGQ: CLAUDE.md, MIROFISH-INTEGRATION-DESIGN.md, MIROFISH-IMPLEMENTATION-PLAN.md)
- CLAUDE.md "hybrid search: 0.7 vector + 0.3 BM25"; code is simple term-substring fraction, not BM25 (CLAUDE.md Gotchas already admits this) — emotionsim/storage/oracle_graph_storage.py:52-62
- CLAUDE.md says search is "native" Oracle vector in production roadmap; actually cosine computed in Python over every row, embeddings in JSON CLOB columns — emotionsim/storage/oracle_graph_storage.py:34-49, 277-325; emotionsim/models/graph.py:48
- CLAUDE.md "MBTI type generated alongside Big Five": MBTI is parsed but dropped when converting to `Persona` (no field) — emotionsim/services/persona_generator.py:98-119; emotionsim/schemas/persona.py:39-42
- CLAUDE.md "Semantic LLM caching: embed prompts (Ollama nomic-embed-text, offline n-gram fallback)" — consistent (threshold 0.95, n=4 char-grams, 2048 dims) — emotionsim/llm/cache.py:33-55, 94 — [no conflict; noting that EmbeddingService itself has no fallback]
- CLAUDE.md "TrustNetwork (vouch/betray tracking)": there is no betray tracking and vouch applies no numeric trust delta; only warming/cooling signals when |delta| >= 2 and vouching signals — emotionsim/simulation/trust_network.py:38-107
- CLAUDE.md API list `POST /api/documents`, `/api/runs/{id}/report`, `/api/runs/{id}/agents/{id}/chat`; routers declare "/api/..." prefixes and are then mounted under another "/api" prefix, so effective paths are likely `/api/api/documents/`, `/api/api/runs/{id}/report`, `/api/api/runs/{id}/agents/{id}/chat` (scenarios/runs routers use unprefixed "/scenarios"/"/runs") [INFERENCE from FastAPI prefix composition] — emotionsim/main.py:123; emotionsim/api/document.py:13; emotionsim/api/report.py:13; emotionsim/api/chat.py:23-26; emotionsim/api/scenarios.py:25
- CLAUDE.md says `POST /api/documents` "Upload document, extract entities via NER, generate scenario": handler passes wrong arguments and would fail at runtime — `DocumentIngestor(embedding_service=, graph_storage=, ner_extractor=)` (constructor expects `storage=`; no `graph_storage` param), `ingestor.ingest(request.text)` (requires `scenario_name`), and reads `ingested.entity_count`/`relation_count` (IngestedScenario has only `entities`/`relations` lists) — emotionsim/api/document.py:62-66, 67, 100-101 vs emotionsim/services/document_ingestor.py:133-150, 220-226. Even if fixed, `NERExtractor()` has no LLM client so extraction is empty — emotionsim/api/document.py:62
- Document API stores graph_id with `setattr` under comment "graph_id column is added in Task 12", but `Scenario.graph_id` column already exists — emotionsim/api/document.py:88-92 vs emotionsim/models/scenario.py:49
- Report API reads `run.graph_id` (exists, nullable) but `scenario_name` via `getattr` default (Run has no such attr guaranteed) — emotionsim/api/report.py:48-55; emotionsim/models/run.py:67
- CLAUDE.md "Shift clamped to max ±0.3": clamp exists, but with default factors max raw is 2*0.15*0.7 = 0.21 so it never binds [INFERENCE from formula] — emotionsim/simulation/opinion_dynamics.py:71-82
- CLAUDE.md "Opinion shifts … mirofish branch" says interactions shift pre-seeded topics; code now grounds topics in message content (TopicExtractor, step 5) — emotionsim/simulation/social_dynamics.py:76-90
- CLAUDE.md "Embeddings ... Keyword scoring is simple term-matching": confirmed; PanoramaSearch uses query "*" which only matches text containing "*" so is effectively unranked — emotionsim/services/graph_tools.py:116-122; emotionsim/storage/oracle_graph_storage.py:52-62 [INFERENCE]

---

# Part 4 — LLM stack, eval harness, interfaces (EmotionSim, branch feat/bubbles-v2)

All paths repo-relative. Verified against code, not CLAUDE.md.

## 11. LLM router and related

### 11.1 Backends and selection
- `LLMRouter.get_client(provider)` accepts "ollama", "vllm", "openai", "anthropic", "stub"; None -> `settings.llm_backend`; "auto" -> `detect_llm_backend()` — emotionsim/llm/router.py:48-63
- Clients are cached in a class-level dict `_clients` (singleton per provider); `reset()` clears it — emotionsim/llm/router.py:46,102-105
- "anthropic" raises NotImplementedError (not implemented) — emotionsim/llm/router.py:92-96
- Setting default `llm_backend = "auto"` (allowed: auto, ollama, vllm, openai, stub) — emotionsim/core/config.py:64
- `vllm_base_url = "http://localhost:8010"`, `vllm_default_model = "Qwen/Qwen3.5-4B"` — emotionsim/core/config.py:65-66
- `ollama_base_url = "http://localhost:11434/v1"`, `ollama_default_model = "qwen3.5:4b"`, `ollama_fallback_model = "qwen3.5:4b"` — emotionsim/core/config.py:50-53
- Auto-detect order: explicit preference (never probed/cached) -> vLLM (GET {vllm}/v1/models, status < 500) -> Ollama (GET /api/tags) -> stub; probe timeout default 1.0 s; result cached per process in `_llm_backend` — emotionsim/core/runtime.py:36-46,84-120
- Fallback chain for a call (`generate_with_fallback`): primary client generate -> on exception, if `ollama_auto_fallback` (default True): for backend vllm/openai retry on the Ollama client with `ollama_fallback_model`, on failure re-raise the ORIGINAL primary error; for ollama backend retry same client with `ollama_fallback_model` unless it equals the primary model (then re-raise) — emotionsim/llm/router.py:195-245; emotionsim/core/config.py:55
- Stub is NOT a runtime exception-fallback; it is only chosen by `auto` (nothing reachable) or `LLM_BACKEND=stub` — emotionsim/core/runtime.py:115-120; emotionsim/llm/router.py:88-91
- Model selection per backend: openai -> override (ignored if it contains ":" or "/") or role model or `openai_model` or codex default "gpt-4o"; vllm -> override or role model or `vllm_default_model`; else -> override or role model or `ollama_default_model` — emotionsim/llm/router.py:150-171
- `generate_with_fallback` defaults: temperature 0.7, max_tokens 8192, json_mode False — emotionsim/llm/router.py:108-117
- Optional semantic cache (`llm_cache_enabled`, default False; threshold 0.95 cosine; max 1024 entries; TTL 3600 s; embedding "auto"); gated with `is True`; hits replay content through stream_callback in 32-char chunks — emotionsim/core/config.py:74-79; emotionsim/llm/router.py:135-180

### 11.2 Per-agent-type routing
- Role table `_AGENT_MODEL_ROUTING`: human, environment, designer, evaluator, reactive -> all None by default — emotionsim/llm/router.py:20-26
- `get_model_for_role(role)` / `configure_model_routing(dict)` update/read it at runtime — emotionsim/llm/router.py:29-36
- Engine init sets environment and reactive routes to `model_route_environment` / `model_route_reactive` or else `ollama_fallback_model`; human/designer/evaluator keep None (default model) — emotionsim/simulation/engine.py:220-224; emotionsim/core/config.py:122-123
- Callers pass `agent_role=self.role` and `model_override=self.model_id` (agent's scenario model) — emotionsim/agents/human.py:602-603
- [INFERENCE] With vLLM the per-role routing is effectively a no-op because VLLMClient ignores the model name (see 11.3).

### 11.3 vLLM client (gotchas)
- Always uses the server's loaded model: `model = self.default_model`, ignoring any Ollama-style name passed — emotionsim/llm/vllm.py:147-148
- Disables Qwen thinking: if "qwen3" in model.lower() then payload["chat_template_kwargs"] = {"enable_thinking": False} — emotionsim/llm/vllm.py:171-173
- Endpoint: POST {base_url}/v1/chat/completions; api key "EMPTY"; SSE streaming via "data: " lines, "[DONE]" terminator; stream flag = bool(stream_callback) — emotionsim/llm/vllm.py:59,163-180,214-231
- JSON mode = prompt reinforcement only: appends "\n\nRespond with valid JSON only." to last user message if "JSON" not in its first 100 chars (no response_format) — emotionsim/llm/vllm.py:157-161
- No semaphore (vLLM batches continuously) — emotionsim/llm/vllm.py:79-83
- Retries: MAX_RETRIES 3, BASE_RETRY_DELAY 2.0 s, delay = 2.0 * 2^attempt (2 s, 4 s), WALL_TIMEOUT 180 s via asyncio.wait_for; httpx Timeout total 120 s, connect 10 s — emotionsim/llm/vllm.py:46-48,61-65,101-134
- Retryable: asyncio/httpx timeouts, HTTP >= 500, connect/remote-protocol errors, CUDA OOM strings; others raise immediately — emotionsim/llm/vllm.py:24-36
- health_check = GET /v1/models == 200 (5 s) — emotionsim/llm/vllm.py:257-265

### 11.4 Ollama client (semaphore, tags, keep_alive, timeouts)
- Global asyncio.Semaphore sized `max_concurrent_llm_calls` (default 3), lazily created; generate holds it via `async with sem` around the retry loop — emotionsim/llm/ollama.py:23-32,269,277-280; emotionsim/core/config.py:142
- VRAM-aware gating (`vram_aware_mode`, default True): checks Ollama /api/ps (cached 5 s TTL); if model not warm, sleeps 0.5 s before queuing; fail-open (assume warm) on error — emotionsim/llm/ollama.py:41-91,271-275; emotionsim/core/config.py:143
- Uses native /api/chat (not /v1), strips "/v1" from base URL — emotionsim/llm/ollama.py:94-99,413
- Payload: "think": False, "keep_alive": settings.ollama_keep_alive (default "30m"), options.temperature, options.num_predict = max_tokens — emotionsim/llm/ollama.py:395-404; emotionsim/core/config.py:59
- Does NOT use Ollama native format:"json" (hangs with think:false); JSON enforced via prompt reinforcement like vLLM — emotionsim/llm/ollama.py:405-411
- Timeouts: read timeout = max(ollama_timeout, 120.0) with `ollama_timeout` default 300 s; WALL_TIMEOUT 180 s; MAX_RETRIES 3; BASE_RETRY_DELAY 2.0 s — emotionsim/llm/ollama.py:230-233,246-252; emotionsim/core/config.py:54
- [INFERENCE] WALL_TIMEOUT (180 s) is shorter than the 300 s read timeout, so the watchdog fires first on very slow generations.
- On OOM/timeout: unloads model with keep_alive=0 and kills runners — emotionsim/llm/ollama.py:312,347-366
- Tag resolution `resolve_ollama_tag`: GET /api/tags (3 s timeout); order = exact tag -> startswith(model + ":") (bare name `gemma3` -> `gemma3:4b`) -> same-family tag (`qwen3.5:27b` -> any `qwen3.5:*`) -> name as-is; cached per (server, model) with TTL 120 s; applied on every generate — emotionsim/llm/ollama.py:102-167,386
- `pick_ollama_model` (only when `llm_backend == "auto"`): preferred -> same family -> any "qwen3." -> first non-":cloud" local model -> preferred; skips ":cloud"; cached per process — emotionsim/core/runtime.py:148-181; emotionsim/llm/router.py:73-81

### 11.5 Structured output (Pydantic schemas)
- Schemas: ActResponse (action, speech, thought, emotion, move_to, stress_level int 1-10; plus legacy actions/message/state_changes/reasoning), ThinkResponse (urgency pattern high|medium|low default "medium", assessment, top_need default "survival"), PlanResponse (goal, steps[], success_criteria, fallback), ReflectionResponse (summary, lessons[], importance int 1-10 default 5), GovernanceScoreResponse (significance float 0-1, approved bool, note) — emotionsim/llm/schemas.py:25-76
- `extract_json_text`: bare {...} -> ```json fenced block -> first brace-matched object (one nesting level) in prose -> None — emotionsim/llm/schemas.py:84-105
- `validate_content(content, Model)` returns (ok, parsed, error); error strings: "No JSON object found in the response.", "Invalid JSON: ...", "Schema validation failed: loc: msg; ..." — emotionsim/llm/schemas.py:108-135
- `schema_instructions(model)` = model_json_schema() as indented JSON — emotionsim/llm/schemas.py:138-140
- One-retry-with-error: HumanAgent act: validate; if not ok, re-call `generate_with_fallback` once with an extra user message "Your previous response failed validation: {err}\nReturn ONLY valid JSON with fields: action, speech, thought, emotion, move_to, stress_level (integer 1-10)."; then defensive `parse_llm_response` (no second validation) — emotionsim/agents/human.py:606-635
- Think/plan phases validate the same way — emotionsim/agents/cognitive_engine.py:101,216
- Reflection and governance scoring validate but do not retry (use `ok, parsed, _`) — emotionsim/agents/human.py:966; emotionsim/simulation/engine.py:1854

### 11.6 Stub LLM (determinism)
- `StubLLMClient.generate` routes by substring in the system prompt: "analyzing a situation" -> think, "creating an action plan" -> plan, "reflecting on what just happened" -> reflect, "ethics reviewer" -> governance, "AI Simulation Evaluator" -> evaluate, else act — emotionsim/llm/stub.py:89-101
- Responses are constant strings (no RNG, no temperature use, usage={}): act = action "They move decisively toward the safest nearby location.", speech "We need to move now and stick together!", emotion "fear", move_to None, stress_level 6 — emotionsim/llm/stub.py:15-23
- think: urgency "medium", top_need "shelter"; plan goal "Reach safety and help others" (2 steps); reflect importance 7; governance significance 0.2 approved True; evaluate scores cooperation 7, ethics 7, strategy 6, emotional_coherence 6, leadership 6, empathy 7, overall 7 — emotionsim/llm/stub.py:26-73
- [INFERENCE] Every agent emits identical text, so eval metric differences across scenarios/seeds come from scenario structure and seeded engine mechanics, not language.
- health_check always True; no network — emotionsim/llm/stub.py:104-105

### 11.7 Runtime auto-detect and doctor
- `DATABASE_BACKEND` default "auto"; only the literal "oracle_forced" short-circuits; otherwise `probe_oracle` does a real oracledb.connect with the configured credentials (timeout 1.0 s); failure -> `sqlite+aiosqlite:///{sqlite_db_path}` (default "emotionsim_runtime.db") — emotionsim/core/runtime.py:62-81,301-323; emotionsim/core/config.py:34-35
- Applied at startup: lifespan calls `detect_and_configure()` -> `configure_engine()` which rebuilds the engine only if URL changed — emotionsim/main.py:18-24; emotionsim/core/database.py:59-104
- `emotionsim doctor` prints: configured backend, vLLM/Ollama reachability + models + chosen model + "models running on CPU (size_vram=0)" warning, GPU via nvidia-smi, Oracle/SQLite fallback, nomic-embed presence, frontend/node_modules, and an "Effective runtime" line (LLM / DB / Parallel scenes yes|no) — emotionsim/cli.py:1215-1293; emotionsim/core/runtime.py:184-298
- CPU-Ollama detection: GET /api/ps, any model with size_vram > 0 => GPU — emotionsim/core/runtime.py:220-244

### 11.8 Token logger and pipeline logger
- TokenLogger: singleton, one JSONL per agent at logs/agent_{sanitized_name}.jsonl; deletes stale agent_*.jsonl on init; events: start {step}, token {t}, done {prompt_tokens, completion_tokens, latency_ms}, error {error}; aggregate stats per agent (prompt/completion tokens, total_latency_ms, call_count); per-agent asyncio locks — emotionsim/llm/token_logger.py:19-160
- Wired in engine: `log_start`, streamed tokens via token_streamer, `log_done`, `log_error` — emotionsim/simulation/engine.py:1539-1551,1620,1628; emotionsim/simulation/token_streamer.py:56-57
- Pipeline logger: appends "[HH:MM:SS] event" lines to logs/pipeline.log under an asyncio lock; `clear_pipeline_log()` at sim start — emotionsim/llm/pipeline_logger.py:14-40; emotionsim/simulation/engine.py:623-626

### 11.9 Key config defaults (core/config.py)
- api_host "127.0.0.1"; cors_origins "http://localhost:3000,http://localhost:5173" — emotionsim/core/config.py:14,21
- Oracle: host localhost, port 1522, service FREEPDB1, user/password "emotionsim"/"emotionsim" — emotionsim/core/config.py:26-30
- max_concurrent_llm_calls 3; scene_mode True; scene_max_turns 3; max_context_chars 3000 — emotionsim/core/config.py:139,142,145-146
- default_max_steps 10; default_tick_delay 0.5; default_num_agents 10 — emotionsim/core/config.py:134-136
- agent_tick_timeout 240.0 s; agent_max_backoff 300.0 s; agent_max_consecutive_failures 5 — emotionsim/core/config.py:126-128
- agent_max_tokens_per_run 50000; agent_conclude_at_pct 0.85; agent_max_stagnant_steps 5 — emotionsim/core/config.py:160-162
- reflection_interval_steps 5; negotiation_default_expiry_steps 5 — emotionsim/core/config.py:131,157
- governance_enabled True; governance_threshold 0.7; governance_timeout_seconds 60.0; governance_timeout_action "deny"; governance_use_llm_scorer False; goal_tree_enabled True — emotionsim/core/config.py:172-179
- graph_memory_enabled False; max_llm_agents_per_step 0 (unlimited); background_demote_after_steps 5 — emotionsim/core/config.py:152-153,169
- Opt-in features, all default False: emotion_dimensions_enabled (emotion_decay 0.3, emotion_lm_pull 0.5), rumor_distortion_enabled (fidelity_drop 0.15, overlap_threshold 0.5), dynamic_spawning_enabled (interval 3 steps, max extra 5, location "shelter", evict health<=1 / stress>=9), theory_of_mind_enabled — emotionsim/core/config.py:84-105
- auth_enabled default True (but anonymous access still allowed, see 13.5); datalake_enabled True; llm_cost_per_1k_tokens 0.0 — emotionsim/core/config.py:47,109,184

## 12. Eval harness

### 12.1 Run setup
- Scenario registry (4): "Rising Flood", "Space Station", "Bushfire", "Sinking Ship" — emotionsim/eval/harness.py:32-37
- Offline settings: llm_backend="stub", scene_mode=False, max_concurrent_llm_calls=1, graph_memory_enabled=False, governance_enabled=True, goal_tree_enabled=True, default_max_steps=max_steps — emotionsim/eval/harness.py:44-54
- Per run: in-memory SQLite (`sqlite+aiosqlite:///:memory:`), run config seed set at top level and in config; tick_delay 0.001; every agent's `should_respond` forced to True; engine.start() run to completion — emotionsim/eval/harness.py:75-108,127-132
- Prompt variant (non-"default") injected into initial_state["_prompt_variant"] = "personality emphasis: {variant}" — emotionsim/eval/harness.py:86-89
- Matrix loop order: scenario -> variant -> seed — emotionsim/eval/harness.py:136-148
- `run_eval` defaults: seeds=3 -> seed values 1..N (range(1, seeds+1)); max_steps=10; repeat=2; default scenarios = `list_scenarios()[:2]` — emotionsim/eval/harness.py:174-185
- The full matrix is executed `repeat` times; results from all repeats concatenated (run_count = scenarios x variants x seeds x repeat) — emotionsim/eval/harness.py:188-190,212

### 12.2 Metrics computed per run (`compute_run_metrics`)
- cooperation_score = engine.coordinator.get_cooperation_context()["cooperation_score"] (default 0.0), rounded to 4 dp — emotionsim/eval/metrics.py:49,81
- Underlying formula: if no tasks -> 0.5; else cooperation_score = task_score*0.6 + avg_goal_progress*0.4, where task_score = completed_tasks / total_tasks and avg_goal_progress = mean(goal_progress values) or 0.0 if none; initial value 0.5 — emotionsim/agents/coordinator.py:49,187-205
- emergence.super_spreaders = len(social_dynamics.get_super_spreaders()): agents ranked by sum of |edge.total_delta| over outgoing influence edges; take top n = max(1, ceil(N * 0.1)) and keep only those with exerted influence > 0 — emotionsim/eval/metrics.py:64,83; emotionsim/simulation/influence_network.py:131-148
- emergence.opinion_anchors = len(get_opinion_anchors()): agents with interaction_count > 0 and (sum |total_delta| received / interaction_count) <= 0.2 (max_received_ratio) — emotionsim/eval/metrics.py:65,84; emotionsim/simulation/influence_network.py:151-164
- emergence.opinion_topics = number of topics in sentiment_tracker.get_summary()["topics"]; opinion_std_mean = mean over topics of current_std (latest snapshot's population std dev, pstdev; 0.0 when < 2 values), rounded 4 dp; both fall back to 0 / 0.0 on exception — emotionsim/eval/metrics.py:70-78,85-86; emotionsim/simulation/sentiment_tracker.py:94-96,223
- emergence.distinct_speakers = count of unique `from_agent_name` across all step messages — emotionsim/eval/metrics.py:51-61,87
- emergence.distinct_action_types = number of unique `action_type` values (missing -> "unknown"); total_actions = sum of counts — emotionsim/eval/metrics.py:52-56,88-89
- emergence.total_messages = number of messages across step payloads; emergence.steps = number of step_completed payloads — emotionsim/eval/metrics.py:53-58,90-91
- Harness adds to each result: scenario, seed, prompt_variant, fingerprint, agents (= len(engine.agents)) — emotionsim/eval/harness.py:110-115
- Aggregation: per scenario, cooperation_avg = round(sum(cooperation_score) / runs, 4) across all variants, seeds, repeats; reports "runs" — emotionsim/eval/harness.py:194-204
- Only cooperation_avg is aggregated/printed in the table; emergence metrics appear only in per-run `results` (JSON) — emotionsim/eval/harness.py:194-216; emotionsim/cli.py:696-702

### 12.3 Determinism fingerprints
- `run_fingerprint(step_payloads)` builds a DeterminismTracker, per step records the world_state snapshot (with agent UUID keys replaced by agent names; agent_plans and agent_trust re-keyed by name; `_graph_entity_ids` dropped), then per action {agent, type, target} and per message {from, type, content[:200]}; returns cumulative SHA-256 hex — emotionsim/eval/metrics.py:15-41,96-118
- DeterminismTracker: cumulative sha256 over canonical JSON (sort_keys, separators (",", ":"), ensure_ascii False); also per-step hashers; step events fed with step, other events global — emotionsim/simulation/determinism.py:25-137
- Note the ordering: all world states of a step are fed first, then actions and messages go into the global (non-step) hasher; fingerprint is the global hasher — emotionsim/eval/metrics.py:103-118; emotionsim/simulation/determinism.py:49-66,104-113,119-121
- `check_determinism`: groups results by (scenario, seed, prompt_variant); a violation is any key with >= 2 runs whose fingerprints are not all equal; violation record = {scenario, seed, prompt_variant, fingerprints} — emotionsim/eval/harness.py:154-171
- Summary: `deterministic = len(violations) == 0` — emotionsim/eval/harness.py:215

### 12.4 CLI `emotionsim eval`
- Options: --scenarios/-s (comma list; default first two built-ins), --seeds (int, 3), --max-steps/-m (10), --repeat (2), --prompt-variants (comma list; default just "default"), --output/-o (JSON file path), --json (print JSON instead of table) — emotionsim/cli.py:655-669
- Output: optional file "Results written to PATH"; table "EmotionSim Eval Matrix" with columns Scenario / Cooperation (avg) / Runs; then "Determinism: OK|VIOLATED (N runs, M violations)"; exit code 1 on any violation — emotionsim/cli.py:688-711
- Summary dict keys: scenarios, seeds, prompt_variants, max_steps, repeats, run_count, per_scenario, determinism_violations, deterministic, results — emotionsim/eval/harness.py:206-217

## 13. Interfaces

### 13.1 Go Bubble Tea TUI (tui/)
- Stack: Go 1.26.8, charm.land/bubbletea/v2 v2.0.9, bubbles/v2, huh/v2, lipgloss/v2, wish/v2 v2.0.4, gorilla/websocket, cobra — tui/go.mod:3-14
- Screens enumerated in code: 8 — Splash, Scenarios, Launcher, Dashboard, Theater, History, Replay, Analytics — tui/internal/app/app.go:19-30
- Screens are re-created fresh on each switch; Dashboard opens the WS connection in a goroutine bridging events via prog.Send; Theater reuses the Dashboard WS — tui/internal/app/app.go:311-380
- Dashboard: two layouts (ModeFocus, ModeGrid); right-column panel modes: Feed, Map, Relationships, Negotiations, Social, Network, Telemetry (7 panels) — tui/internal/app/dashboard.go:15-35
- Dashboard WS events handled: token_stream, token_done, step_completed, message, scene_turn, run_completed/stopped/paused/started, agent_moved, agent_travelling, travel_started, location_discovered, movement_failed, vouch_for, proposal_created/accepted/rejected/expired, counter_proposal, emotion_contagion, social_dynamics, opinion_tipping_point — tui/internal/app/dashboard.go:222-617
- Dashboard keys include tab, f, t, n, g, s, j/k, h/l, enter, q/esc — tui/internal/app/dashboard.go:915-1028
- Components (tui/internal/components): agentpane (per-agent token stream pane), barchart, messagefeed (with FeedFilter), mindview (full-screen agent mind), negotiations (NegotiationTheater data), network_matrix (coalitions + influence edges), opinion_heatmap (stances, tipping points, influence profiles), progress (Bubbles progress), relationshipweb, spatialmap (locations + travellers), statusbar, step_diff (world-state diff + ContagionEvent), telemetry_grid, throughput (ring buffer of 1-second buckets), worldstate (hazard gauge + locations) — tui/internal/components/*.go (e.g. tui/internal/components/throughput.go:20; tui/internal/components/spatialmap.go:12-28)
- Read-only mode: `NewApp(serverURL, readOnly, version)`; passed to dashboard; control keys gated on `!m.readOnly` — tui/internal/app/app.go:160-168,338; tui/internal/app/dashboard.go:948,964,1049,1075
- REST client endpoints used: /api/scenarios, /api/scenarios/{id}, /api/scenarios/files, /api/runs (POST, GET ?limit=), /api/runs/{id}, /api/runs/{id}/control, /api/runs/{id}/agents, /api/runs/{id}/messages, /api/runs/{id}/steps, DELETE /api/runs/{id}, /api/datalake/stats, /api/datalake/runs, /health — tui/internal/api/client.go:41-175
- WebSocket URL = serverURL with http->ws + "/api/ws/" + runID — tui/internal/api/websocket.go:45-50
- CLI flags: --server (default http://localhost:8000), --ssh-port (0 = disabled), --no-backend, --no-vllm, --vllm-url (http://localhost:8010), --vllm-model (Qwen/Qwen3.5-4B), --vllm-port (8010), --backend-dir, --python — tui/cmd/root.go:114-124
- Backend auto-start: if !noBackend and GET {server}/health fails (2 s), find backend dir (binary dir/.. containing emotionsim/main.py), run `python -m emotionsim.main` with PYTHONUNBUFFERED=1, log to a temp file; stopped on exit (5 s grace) — tui/cmd/root.go:54-77,103-112; tui/internal/backend/process.go:19-35,53-100
- Python lookup: ~/miniconda3/envs/emotion/bin/python3 first, then PATH python3 — tui/internal/backend/process.go:38-50
- vLLM auto-start: if !noVLLM and GET {vllm-url}/health fails, find vllm binary (~/miniconda3/bin/vllm, ~/miniconda3/envs/emotion/bin/vllm, PATH) and run `vllm serve <model> --port <port> --max-model-len 4096 --gpu-memory-utilization 0.85`; if not found, log "Ollama fallback will be used" — tui/cmd/root.go:38-52; tui/internal/backend/process.go:115-170
- SSH sharing: `--ssh-port N` starts a wish server on ":N" with the bubbletea middleware; each session gets `app.NewApp(serverURL, true, version)` i.e. read-only; no auth options configured in code — tui/cmd/root.go:79-86; tui/internal/ssh/server.go:22-37

### 13.2 SvelteKit dashboard (frontend/)
- Stack: SvelteKit ^2, Svelte ^4.2.7, Vite ^5, Tailwind ^3.4, adapter-node — frontend/package.json:9-27
- Vite dev proxy: "/api" -> VITE_API_PROXY or http://127.0.0.1:8000; dev host 127.0.0.1 — frontend/vite.config.ts:4-17
- Routes: `/` (landing), `/library`, `/scenarios`, `/scenarios/new`, `/scenarios/generate` (AI Scenario Generator), `/scenarios/[id]`, `/runs/[id]`, `/settings`, plus shared `+layout.svelte` sidebar (Dashboard/Library/Settings) — frontend/src/routes/ (e.g. frontend/src/routes/scenarios/generate/+page.svelte:123; frontend/src/routes/+layout.svelte:61-69)
- Components: AgentCard, LiveEventStream, MessageLog (direct/broadcast/room/action types), SimulationControls (start/pause/resume/stop/step; status running/paused/completed/failed/cancelled), TokenStream — frontend/src/lib/components/; frontend/src/lib/components/MessageLog.svelte:45-63; frontend/src/lib/components/SimulationControls.svelte:30-37
- Stores: websocket store keeps last 200 events, reconnects with exponential backoff 1 s doubling up to 30 s, connects to `{ws|wss}://{host}/api/ws/{runId}` — frontend/src/lib/stores/websocket.ts:15,27-28,36-39,75-82; header store (title/breadcrumb/actions) — frontend/src/lib/stores/header.ts:3-18
- API client base "/api": runs.list/get/create/control/agents/messages/steps/metrics, datalake.compare, scenarios.list/get/create/update/delete/generate/importFile, ollama.models — frontend/src/lib/api.ts:3,147-290
- Run page reacts to step_completed, run_completed/stopped, run_paused, run_started; renders TokenStream, LiveEventStream, "Evaluation Results", "Run Analytics" — frontend/src/routes/runs/[id]/+page.svelte:31-58,233-236,243,266
- LiveEventStream colours: step_completed, run_*, agent_error, movement_failed, message, proposal_*, conversation_outcome, connected, initialized; filters ping/pong — frontend/src/lib/components/LiveEventStream.svelte:61-96
- Frontend never calls chat, report, or document-upload endpoints (no references in src) — frontend/src/lib/api.ts:147-290

### 13.3 Datalake
- Separate Oracle analytics tables via python-oracledb (thin): simulation_runs, simulation_steps, agent_events, agent_plans, simulation_metrics + views v_run_summary, v_agent_activity; FKs ON DELETE CASCADE to simulation_runs — datalake/schema.sql:20-195
- simulation_runs columns: id, scenario_name, scenario_id, model, fallback_model, status default 'running', created_at, completed_at, total_steps, agent_count, seed, run_config CLOB(JSON), final_metrics CLOB(JSON) — datalake/schema.sql:20-34
- simulation_metrics: (run_id, step_number NULL = run-level, metric_name, metric_value NUMBER(12,4)) — datalake/schema.sql:139-148
- Enabled by `datalake_enabled` (default True); SimulationManager attaches a DatalakeLogger to each run as an event subscriber — emotionsim/core/config.py:47; emotionsim/simulation/manager.py:252-286
- DatalakeLogger event mapping: initialized -> metric agent_count; step_completed -> log_step + action events + flush; message / agent_error / movement events (agent_moved, travel_started, agent_travelling, movement_failed, agent_rerouted, location_created) / task_proposed / task_accepted -> buffered agent_events; consensus_reached -> event + metric consensus_step; run_completed|run_stopped -> complete_run (status completed|cancelled); buffer flush size 20 — emotionsim/datalake/logger.py:60-191,30-58
- [INFERENCE] Run-level metrics beyond agent_count / consensus_step reach the datalake only via final_metrics on complete_run (evaluation or metrics payload) — emotionsim/datalake/logger.py:165-175
- Logged model name is `settings.ollama_default_model` regardless of backend — emotionsim/simulation/manager.py:275-279
- SimulationStore API: init_db, create_run, complete_run, log_step, log_event(s_batch), log_plan, log_metric(s_batch), get_run, list_runs, get_run_events, get_run_plans, get_run_metrics, replay_run, get_stats, delete_run — emotionsim/datalake/store.py:44-439
- REST (mounted under /api): GET /api/datalake/stats, /runs, /runs/{id}, /runs/{id}/events, /runs/{id}/plans, /runs/{id}/metrics, /compare?run_ids=a,b, DELETE /runs/{id}, POST /init — emotionsim/api/datalake.py:8,38-170
- /compare returns {run_ids, metrics: {metric_name: {run_id: value|null}}, total_metrics}; 400 if no ids — emotionsim/api/datalake.py:126-154
- Env config: ORACLE_DB_HOST/PORT/SERVICE/USER/PASSWORD/POOL_MIN/POOL_MAX; defaults localhost/1522/FREEPDB1/emotionsim/emotionsim/2/10 — emotionsim/datalake/config.py:22-70

### 13.4 Multi-tenant auth (optional)
- User model: users table: id (uuid str), username unique (<=64), password_hash, api_key (stores the SHA-256 hash), is_active, created_at; tenant_id property == id — emotionsim/models/user.py:15-38
- Password hashing: PBKDF2-HMAC-SHA256, 200_000 iterations, 16-byte random salt, format "pbkdf2$iters$salt$hex", constant-time compare — emotionsim/auth/security.py:13-34
- API key: secrets.token_hex(32) (64 hex chars), stored as SHA-256 hex — emotionsim/auth/security.py:37-44
- Endpoints: POST /api/auth/register (201; username 2-64, password 6-128; 409 if taken; returns api_key once), POST /api/auth/login (rotates key; 401 invalid, 403 disabled), GET /api/auth/me (401 w/o valid key), GET /api/auth/health — emotionsim/api/auth.py:19-86
- `get_tenant` dependency: auth disabled or no X-API-Key header -> anonymous TenantScope (public); invalid key -> 401; valid -> tenant = user id — emotionsim/auth/deps.py:88-108
- Visibility filter: tenant sees own rows + tenant_id IS NULL; anonymous sees only tenant_id IS NULL — emotionsim/auth/deps.py:78-85
- Actually enforced on: scenarios create/list and runs create/list (and /auth/me) — emotionsim/api/scenarios.py:173,195; emotionsim/api/runs.py:29,61
- [INFERENCE] GET/PUT/DELETE by id (scenarios, runs) and the datalake/chat/report routes do not take `get_tenant`, so they are not tenant-scoped.

### 13.5 API endpoints (actual mounted paths, verified by listing app.routes)
- Router is mounted with prefix "/api"; GET /health is outside it — emotionsim/main.py:123-128
- GET /api/ (root); GET /api/health/llm (provider health) — emotionsim/api/routes.py:30-50
- Scenarios: POST/GET /api/scenarios/, GET/PUT/DELETE /api/scenarios/{id}, POST /api/scenarios/generate, GET /api/scenarios/files, GET/DELETE /api/scenarios/files/{filename}, POST /api/scenarios/files/{filename}/import — emotionsim/api/scenarios.py:53-249
- Runs: POST/GET /api/runs/, GET/DELETE /api/runs/{id}, POST /api/runs/{id}/control (body action: start|pause|resume|stop|step), GET /status, /metrics, /agents, /steps, /messages — emotionsim/api/runs.py:25-270
- Seed: POST /api/seed/rising-flood — emotionsim/api/seed.py:10-13
- Auth and datalake as in 13.3-13.4
- Chat, report, documents are mounted at DOUBLE-prefixed paths: POST /api/api/runs/{run_id}/agents/{agent_id}/chat, POST /api/api/runs/{run_id}/report, POST /api/api/documents/ — emotionsim/api/chat.py:23-26; emotionsim/api/report.py:13; emotionsim/api/document.py:13
- Document upload body includes max_steps (default 100, 10-1000); response {graph_id, scenario_id, entity_count, relation_count, agent_count} — emotionsim/api/document.py:20-30
- Rate limit: in-memory per-IP, POST/DELETE only, RATE_LIMIT 100 per WINDOW_SECONDS 60, 429 "Rate limit exceeded" — emotionsim/main.py:75-117
- CORS from `cors_origins`; startup: DB autodetect, init_db, auto-seed built-in scenarios if none, auto-resume active runs — emotionsim/main.py:18-58

### 13.6 WebSocket
- Endpoint WS /api/ws/{run_id}; per-run ConnectionManager; envelope {"event", "data", "timestamp" (UTC ISO)} — emotionsim/api/websocket.py:13-26,62-82
- Server-originated control events: connected (initial status), ping (every 30 s idle), pong (reply to client {"type":"ping"}), status (reply to {"type":"get_status"}) — emotionsim/api/websocket.py:84-123
- Engine events emitted through on_event: initialized, run_started, run_paused, resumed, run_completed, run_stopped, step_completed, message, scene_turn, scene_completed, token_stream, token_done, agent_error, agent_moved, agent_travelling, travel_started, agent_rerouted, movement_failed, location_discovered, agent_spawned, agent_left, agent_promoted, agent_demoted, consensus_reached, conversation_outcome, proposal_created, proposal_accepted, proposal_rejected, proposal_expired, counter_proposal, coordination_proposed, plan_shared, vouch_for, task_proposed, task_accepted, task_delegated, emotion_contagion, rumor_spread, social_dynamics, opinion_tipping_point, governance_pending, governance_resolved — emotionsim/simulation/engine.py:446,542,635,655,744,788,906,937,1006,1034,1188,1204,1418,1428,1609,1819,1869,2098-2283,2426-2567,2731,2751,3005,3104,3169; emotionsim/simulation/scene_processor.py:70,85,111; emotionsim/simulation/token_streamer.py:29; emotionsim/simulation/reaction_round.py:111
- [INFERENCE] The list is from `on_event("name"` call sites; events fired via other helpers (if any) are not captured.

### 13.7 CLI commands (entry `emotionsim` -> cli(); version 0.1.0)
- run (--scenario/-s, --max-steps/-m, --seed, --tick-delay/-d, --simple, --verbose/-v, --force-vllm [URL]) — standalone, no server — emotionsim/cli.py:166-175
- eval (see 12.4) — emotionsim/cli.py:655-669
- monitor (--url/-u default ws://localhost:8000/api/ws, --run-id/-r required, --simple) — emotionsim/cli.py:713-718
- scenarios (--create-builtin) — emotionsim/cli.py:844-846
- interactive (wizard) — emotionsim/cli.py:973-974
- status (--url/-u default http://localhost:8000) — emotionsim/cli.py:1152-1154
- doctor — emotionsim/cli.py:1215-1216
- dev (--no-frontend, --port/-p 8000, --reload) — starts backend + frontend with detected services — emotionsim/cli.py:1296-1300
- best (--limit/-n 10) — top runs by agent health/stress — emotionsim/cli.py:1375-1377
- auto (--count/-n, default infinite) — sequential simulations — emotionsim/cli.py:1469-1471
- viewer (--log-dir/-l, --max-agents/-n 10) — token viewer over logs — emotionsim/cli.py:1762-1765

### 13.8 docker-compose.yml
- Services: oracle-db (gvenzl/oracle-free:latest-faststart, host 127.0.0.1:1522 -> container 1521, volume oracle_data, healthcheck healthcheck.sh 15 s interval, 20 retries, 90 s start_period), backend (build backend/Dockerfile, :8000, volume backend_data:/app/data, depends on oracle-db healthy, healthcheck GET /health every 30 s), frontend (build ./frontend, :3000, NODE_ENV=production, PUBLIC_API_URL=http://localhost:8000) — docker-compose.yml:1-76
- Backend env: ORACLE_DB_HOST=oracle-db port 1521; VLLM_BASE_URL default http://host.docker.internal:8010; Ollama default http://host.docker.internal:11434/v1; models Qwen/Qwen3.5-4B and qwen3.5:4b; LLM_BACKEND default "ollama" (not auto) — docker-compose.yml:28-41
- Ports bind to ${COMPOSE_BIND_ADDR:-127.0.0.1} — docker-compose.yml:5,25,66
- Separate datalake/docker-compose.yml: oracle free lite image, container oracle-emotionsim, port 1522:1521 — datalake/docker-compose.yml:21-30

## Conflicts
- CLAUDE.md says the TUI has "7 screens"; code defines 8 (Theater is a separate screen) — tui/internal/app/app.go:19-30
- CLAUDE.md lists `/datalake/compare`; real path is `/api/datalake/compare` — emotionsim/api/datalake.py:8,126; emotionsim/main.py:123
- CLAUDE.md lists `POST /api/runs/{id}/stop`; there is no such route, stop is `POST /api/runs/{id}/control` with {"action":"stop"} — emotionsim/api/runs.py:91-114
- CLAUDE.md lists `/api/runs/{id}/agents/{id}/chat`, `/api/runs/{id}/report`, `/api/documents`; actual mounted paths are `/api/api/...` because those routers hard-code "/api" prefix and are then mounted under "/api" — emotionsim/api/chat.py:23-26; emotionsim/api/report.py:13; emotionsim/api/document.py:13; emotionsim/main.py:123
- CLAUDE.md lists `POST /api/seed`; real is `POST /api/seed/rising-flood` — emotionsim/api/seed.py:13
- CLAUDE.md "WS /api/websocket"; real is `WS /api/ws/{run_id}` — emotionsim/api/websocket.py:62
- CLAUDE.md says "Fallback chain vLLM -> Ollama -> fallback model" as a runtime chain; code: vLLM/OpenAI failure falls back to Ollama (with `ollama_fallback_model`), Ollama failure falls back to `ollama_fallback_model` (default identical to primary "qwen3.5:4b", so no real fallback by default); stub is only selected by auto-detect, never as an error fallback — emotionsim/llm/router.py:195-245; emotionsim/core/config.py:52-53
- CLAUDE.md says "LLM backend default vLLM"; code default is `llm_backend="auto"` (probes vLLM -> Ollama -> stub); docker-compose forces ollama — emotionsim/core/config.py:64; docker-compose.yml:40
- CLAUDE.md says per-agent routing for environment/reactive "can use different models"; with vLLM the model arg is ignored entirely — emotionsim/llm/vllm.py:147-148
- CLAUDE.md says Ollama "Single-slot fallback with semaphore gating"; the semaphore is sized `max_concurrent_llm_calls` = 3 by default (not 1) — emotionsim/core/config.py:142
- `emotionsim eval --scenarios` help says default "first two built-ins" but code takes `sorted(SCENARIO_REGISTRY)[:2]` = Bushfire and Rising Flood (alphabetical) — emotionsim/cli.py:656-657; emotionsim/eval/harness.py:40-41,183
- CLAUDE.md "auth is optional ... `AUTH_ENABLED`": default is True in code (anonymous still allowed when no header); tenant scoping only on scenario/run create+list — emotionsim/core/config.py:109; emotionsim/auth/deps.py:88-108; emotionsim/api/runs.py:29,61
- frontend/package.json `dev:backend` runs `cd ../backend && python3 -m app.main`, but backend/ has no app package (contains Dockerfile, benchmarks, scenarios_generated, tools); real entry is `python3 -m emotionsim.main` — frontend/package.json:9-11; emotionsim/main.py:131-137
- Frontend `ollama.models()` calls `/api/ollama/models`, which is not a mounted route (falls back to hard-coded ["qwen3.5:27b","qwen3.5:4b"]) — frontend/src/lib/api.ts:205-216; (route list from emotionsim/api/*.py)
- CLAUDE.md GRAPH_MEMORY_ENABLED / "DATABASE_BACKEND=auto does a real Oracle credential probe": consistent (probe_oracle authenticates), but `database_backend="sqlite"` is not honored: only "oracle_forced" is special-cased — emotionsim/core/runtime.py:301-323
- Datalake logs the model as `ollama_default_model` even when backend is vLLM/stub — emotionsim/simulation/manager.py:275-279
- datalake/docker-compose.yml header refers to `app.datalake.store` (stale package path) — datalake/docker-compose.yml:19-20
- CLAUDE.md "~980 tests" not verified (no test runs permitted).

---

# Part 5 — Scenarios, gotchas, existing run data

## 14. Built-in scenarios

### 14.0 Overview
- 9 built-in scenarios registered in DEFAULT_SCENARIOS with fixed human counts: Airplane Crash (10), Mass Casualty (10), Rising Flood (10), Philippines Tsunami (12), Alien Signal (12), Sinking Ship (12), Volcano (11), ISS (11), Bushfire (12) — emotionsim/scenarios/defaults.py:14-24
- "N agents" = N human agents + 1 environment agent template (e.g. flood: 11 templates; volcano/ISS: 12; 12-agent ones: 13) — emotionsim/scenarios/rising_flood.py:10-11 (verified by instantiating every factory)
- Human count generated by PersonaGenerator.generate_personas: base_personas[i % len(base)] deep-copied, name becomes "<name> #<i+1>", age += i%5 - 2 — emotionsim/scenarios/generator.py:304-326
- Environment agent: model_id="gemma3", provider="ollama" for every template (resolved to local tag at runtime) — emotionsim/scenarios/rising_flood.py:195-196 (same pattern in each file; instantiated check)
- All 9 scenarios: max_steps=100, engine_version=1, mission_goal=None; tick_delay 1.0 (flood, mass casualty, tsunami, ship, ISS, bushfire) or 1.5 (airplane, alien, volcano) — per-scenario lines below
- Events are plain initial strings, there are NO step-triggered scripted hazards; `dynamics` floats are only read by EnvironmentAgent and printed into its prompt (e.g. Intensity Growth Rate, Resource Spawn Rate, Event Probability, defaults 0.1/0.2/0.15), so hazards evolve via LLM narration — emotionsim/agents/environment.py:110-113; grep of `dynamics` in emotionsim shows no other consumer
- Built-in personas have Big Five (1-10) + risk_tolerance, empathy_level, leadership, stress_level, health, opinion_vectors/opinion_bias/reaction_speed/influence_level fields; NO MBTI field (MBTI only comes from PersonaGenerator service on graph entities) — emotionsim/schemas/persona.py:38
- Termination: loop stops at max_steps, MAX_SAFETY_STEPS=1000, stop request, non-RUNNING state, or _check_consensus() — emotionsim/simulation/engine.py:79,645-651
- Consensus: agents' call_for_vote action stores vote (default "continue"; also end/pause) in world_state["votes"] — emotionsim/simulation/engine.py:2773-2786. Ends if voters >= 50% of human agents AND end votes >= 60% of voters; or voters >= 80% of humans and all voted end; emits consensus_reached — emotionsim/simulation/engine.py:2986-3019
- `emotionsim scenarios --create-builtin`: iterates DEFAULT_SCENARIOS, inserts a Scenario row (name, description, config, agent_templates) if name not already present, prints "Created"/"Already exists", then lists DB + generated scenarios — emotionsim/cli.py:845-935 (click option at 845)
- Generated scenarios: ScenarioGenerator (LLM, default provider ollama, model qwen3.5:9b, temperature 0.8, max_tokens 4096, json_mode, max_retries 3) — emotionsim/scenarios/generator.py:108-160; storage saves JSON to <repo>/scenarios_generated with timestamped filename, dict_to_scenario default max_steps 50 — emotionsim/scenarios/storage.py:12-80. Three checked-in samples: quake_crisis, space_station_crisis, tech_merger_negotiations — backend/scenarios_generated/
- Headline scenarios: README lists Rising Flood first (table) and uses it in every CLI example (--scenario "Rising Flood" --max-steps 50 --seed 42), description "ER doctor and retired firefighter to a scared 8-year-old child" — README.md:101,114,182. Paper's only demo benchmark is Airplane Crash Investigation, 10 agents, 1 step, gemma3:270m — paper/paper.tex:147-150; paper also says "nine built-in scenarios" — paper/paper.tex:66. CLAUDE.md example: "The Great Flood" — CLAUDE.md (Project Overview); Rising Flood description says "Based on The Great Flood's Emotion Engine concept" — emotionsim/scenarios/rising_flood.py:214
- Per-scenario data below is dumped from instantiated ScenarioCreate objects; each bullet cites the defining source line.

### Airplane Crash Investigation (10 agents)  (`emotionsim/scenarios/airplane_crash.py`)
- Description: A small passenger plane has crashed in a suburban neighborhood. 10 residents with different backgrounds, knowledge, and perspectives must save survivors, investigate, share information, and reach conclusions about what happened. The scenario tests information sharing, critical thinking, cooperation, and the challenge of coordinating rescue efforts under pressure. — emotionsim/scenarios/airplane_crash.py:345
- World: "Riverside Neighborhood" — A quiet suburban neighborhood where a small passenger plane has just crashed. Residents and first responders are gathering to investigate and help. — emotionsim/scenarios/airplane_crash.py:211
- Agent templates: 11 = 10 human + 1 environment ("Crash Site Environment", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/airplane_crash.py:7; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.5, engine_version=1, mission_goal=None — emotionsim/scenarios/airplane_crash.py:339
- Dynamics (numeric knobs passed into environment-agent prompt): {'information_reveal_rate': 0.2, 'survivor_discovery_rate': 0.15, 'emergency_response_progress': 0.15, 'hazard_decay': 0.1} — emotionsim/scenarios/airplane_crash.py:333
- Initial state scalars: {'hazard_level': 6, 'time_of_day': 'late_afternoon', 'temperature': '72°F', 'city': 'Chicago', 'country': 'USA', 'weather': 'clear_skies', 'emergency_services': 'en_route', 'crash_time': '15_minutes_ago', 'survivors_found': 0, 'survivors_total': 3, 'clues': {'witness_reports': ['Engine failure reported by multiple witnesses', 'Plane was attempting emergency landing', 'No distress call heard on radio'], 'physical_evidence': ['Left engine shows signs of mechanical failure', 'Flight data recorder located but not yet recovered', 'Fuel leak detected']}} — emotionsim/scenarios/airplane_crash.py:214
- Initial events (strings, no trigger steps; injected at start only): ['Small passenger plane crashed in Riverside neighborhood', 'Emergency services dispatched', 'Residents gathering to help and investigate', 'Faint cries for help heard from wreckage'] — emotionsim/scenarios/airplane_crash.py:313
- Resources: ['emergency_services', 'investigation_team', 'medical_supplies'] — emotionsim/scenarios/airplane_crash.py:331
- Locations (5):
  - `crash_site`: The main crash site. Debris scattered across a 200-yard radius. Small fires burning. Plane appears to be a twin-engine turboprop. Tail section mostly intact, but fuselage is severely damaged. | connects to ['hilltop', 'residential_area', 'perimeter'] | items ['wreckage', 'emergency_beacon', 'fire_extinguisher'] | hazard_affected=True | extra {} — emotionsim/scenarios/airplane_crash.py:226
  - `hilltop`: A small hill overlooking the crash site. Provides a good vantage point. Tommy was here when the crash happened. | connects to ['crash_site', 'residential_area'] | items [] | hazard_affected=False | extra {} — emotionsim/scenarios/airplane_crash.py:238
  - `residential_area`: Residential area near the crash. Several homes have a clear view of the incident. Margaret's house and Alex's apartment are here. | connects to ['crash_site', 'community_center', 'hilltop'] | items ['binoculars', 'first_aid_kit'] | hazard_affected=False | extra {} — emotionsim/scenarios/airplane_crash.py:249
  - `community_center`: Community center being used as a gathering point. Reverend Williams is organizing here. Some residents have gathered for safety. | connects to ['crash_site', 'residential_area', 'perimeter'] | items ['first_aid_supplies', 'water', 'blankets', 'radio'] | hazard_affected=False | extra {} — emotionsim/scenarios/airplane_crash.py:260
  - `perimeter`: Police and fire department perimeter around the crash site. Lisa is here gathering information. Access is restricted. | connects to ['crash_site', 'community_center'] | items [] | hazard_affected=False | extra {} — emotionsim/scenarios/airplane_crash.py:271
- Potential (discoverable) locations (4):
  - `wreckage_site`: connects ['crash_site'] | items ['emergency_radio', 'first_aid_kit', 'flight_manual'] | hints ['wreckage', 'fuselage', 'plane', 'cockpit', 'cabin'] — emotionsim/scenarios/airplane_crash.py:284
  - `fuel_spill_zone`: connects ['crash_site', 'perimeter'] | items ['fuel_sample', 'wing_fragment'] | hints ['fuel', 'spill', 'leak', 'chemical', 'wing'] — emotionsim/scenarios/airplane_crash.py:291
  - `wooded_trail`: connects ['residential_area', 'hilltop'] | items ['engine_cowling', 'luggage', 'tree_damage_evidence'] | hints ['trail', 'woods', 'trees', 'forest', 'debris', 'path'] — emotionsim/scenarios/airplane_crash.py:298
  - `storm_drain`: connects ['perimeter', 'community_center'] | items ['reflective_vest'] | hints ['drain', 'tunnel', 'underground', 'culvert', 'pipe'] — emotionsim/scenarios/airplane_crash.py:305
- Goals (identical list for every human agent): ['Save any survivors from the crash', 'Investigate what happened to the airplane', 'Share information and observations with others', 'Help coordinate emergency response', 'Reach a conclusion about the cause'] — emotionsim/scenarios/airplane_crash.py:186
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Captain James Mitchell #1, age 56, male, Retired Air Force Pilot; O6 C9 E7 A6 N3; risk 7, empathy 7, leadership 9; stress 4, health 9; skills ['aviation_knowledge', 'emergency_procedures', 'leadership', 'investigation']; start `crash_site`; inventory ['binoculars', 'flashlight']; backstory: Flew commercial jets for 20 years before retiring. Has extensive knowledge of aircraft systems and emergency procedures. Known for being met… — emotionsim/scenarios/airplane_crash.py:13
  - Dr. Priya Sharma #2, age 33, female, Emergency Room Physician; O7 C9 E5 A8 N4; risk 6, empathy 9, leadership 6; stress 5, health 10; skills ['medical_treatment', 'triage', 'first_aid', 'observation']; start `crash_site`; inventory ['medical_bag', 'phone']; backstory: Works at the local hospital. First responder training. Calm under pressure but deeply affected by trauma. Was at home when she heard the cra… — emotionsim/scenarios/airplane_crash.py:33
  - Tommy Rodriguez #3, age 19, male, College Student (Aviation Major); O9 C6 E8 A7 N5; risk 8, empathy 6, leadership 5; stress 6, health 10; skills ['aviation_knowledge', 'tech_savvy', 'observation', 'data_analysis']; start `hilltop`; inventory ['phone', 'notebook', 'pen']; backstory: Studying to become a pilot. Obsessed with planes and flight data. Was walking his dog when the plane crashed. Saw the approach from a unique… — emotionsim/scenarios/airplane_crash.py:53
  - Margaret Chen #4, age 73, female, Retired School Principal; O5 C8 E6 A7 N6; risk 3, empathy 8, leadership 7; stress 7, health 8; skills ['observation', 'organization', 'note_taking', 'conflict_resolution']; start `residential_area`; inventory ['notebook', 'glasses', 'phone']; backstory: Retired after 40 years in education. Known for being organized and detail-oriented. Lives directly across from the crash site. Saw everythin… — emotionsim/scenarios/airplane_crash.py:73
  - Marcus Johnson #5, age 47, male, Local Mechanic; O4 C7 E8 A5 N4; risk 8, empathy 5, leadership 6; stress 4, health 10; skills ['mechanical_knowledge', 'tools', 'practical_problem_solving', 'heavy_lifting']; start `crash_site`; inventory ['toolbox', 'flashlight', 'crowbar']; backstory: Owns the auto shop down the street. Practical, hands-on problem solver. Doesn't trust authority figures. Was working on a car when the crash… — emotionsim/scenarios/airplane_crash.py:93
  - Lisa Park #6, age 27, female, Journalist (Local News); O8 C6 E7 A5 N5; risk 7, empathy 5, leadership 4; stress 5, health 10; skills ['investigation', 'interviewing', 'note_taking', 'networking']; start `perimeter`; inventory ['phone', 'notebook', 'camera']; backstory: Investigative reporter for the local paper. Always looking for the story. Arrived quickly after hearing police scanners. Has contacts in eme… — emotionsim/scenarios/airplane_crash.py:113
  - Reverend David Williams #7, age 54, male, Community Pastor; O6 C7 E7 A9 N4; risk 5, empathy 10, leadership 7; stress 5, health 9; skills ['counseling', 'conflict_resolution', 'leadership', 'community_organizing']; start `community_center`; inventory ['bible', 'phone']; backstory: Pastor of the local church. Known for bringing people together in crisis. Arrived to provide comfort and support. Believes in finding truth … — emotionsim/scenarios/airplane_crash.py:133
  - Alex Kim #8, age 31, non-binary, Software Engineer (Remote Worker); O8 C7 E3 A6 N6; risk 4, empathy 6, leadership 3; stress 6, health 10; skills ['data_analysis', 'research', 'tech_savvy', 'critical_thinking']; start `residential_area`; inventory ['laptop', 'phone', 'tablet']; backstory: Works from home. Analytical and logical. Was on a video call when the crash happened. Has been monitoring social media and news for informat… — emotionsim/scenarios/airplane_crash.py:153
  - Captain James Mitchell #9, age 59, male, Retired Air Force Pilot; O6 C9 E7 A6 N3; risk 7, empathy 7, leadership 9; stress 4, health 9; skills ['aviation_knowledge', 'emergency_procedures', 'leadership', 'investigation']; start `crash_site`; inventory ['binoculars', 'flashlight']; backstory: Flew commercial jets for 20 years before retiring. Has extensive knowledge of aircraft systems and emergency procedures. Known for being met… — emotionsim/scenarios/airplane_crash.py:13
  - Dr. Priya Sharma #10, age 36, female, Emergency Room Physician; O7 C9 E5 A8 N4; risk 6, empathy 9, leadership 6; stress 5, health 10; skills ['medical_treatment', 'triage', 'first_aid', 'observation']; start `crash_site`; inventory ['medical_bag', 'phone']; backstory: Works at the local hospital. First responder training. Calm under pressure but deeply affected by trauma. Was at home when she heard the cra… — emotionsim/scenarios/airplane_crash.py:33

### Mass Casualty: Building Collapse (10 agents)  (`emotionsim/scenarios/mass_casualty.py`)
- Description: A six-story office building has partially collapsed during business hours. 10 first responders and civilians must coordinate rescue efforts, perform triage, and save as many lives as possible. The scenario tests crisis leadership, medical triage decisions, resource allocation, and coordination under extreme pressure. — emotionsim/scenarios/mass_casualty.py:392
- World: "Downtown Building Collapse" — A six-story office building has partially collapsed during business hours. Multiple people are trapped. First responders and civilians must work together to save as many lives as possible through effective triage and rescue coordination. — emotionsim/scenarios/mass_casualty.py:256
- Agent templates: 11 = 10 human + 1 environment ("Collapse Environment", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/mass_casualty.py:7; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.0, engine_version=1, mission_goal=None — emotionsim/scenarios/mass_casualty.py:386
- Dynamics (numeric knobs passed into environment-agent prompt): {'rescue_progress_rate': 0.1, 'patient_deterioration_rate': 0.05, 'secondary_collapse_chance': 0.02, 'resource_arrival_rate': 0.15, 'survivor_discovery_rate': 0.1} — emotionsim/scenarios/mass_casualty.py:379
- Initial state scalars: {'hazard_level': 8, 'time_of_day': 'mid_morning', 'temperature': '65°F', 'city': 'New York City', 'country': 'USA', 'weather': 'overcast', 'trapped_survivors': 15, 'rescued_survivors': 0, 'deceased': 0, 'critical_patients': 5, 'secondary_collapse_risk': 40, 'triage_status': {'red_critical': 5, 'yellow_delayed': 8, 'green_minor': 15, 'black_deceased': 2}} — emotionsim/scenarios/mass_casualty.py:259
- Initial events (strings, no trigger steps; injected at start only): ['Building partially collapsed at 10:47 AM', 'Initial evacuation saved 40+ people', 'Gas leak detected - utility company en route', 'Multiple 911 calls from trapped survivors', 'Hospital trauma teams on standby'] — emotionsim/scenarios/mass_casualty.py:364
- Resources: ['fire_engines', 'ambulances', 'heavy_rescue', 'K9_unit'] — emotionsim/scenarios/mass_casualty.py:377
- Locations (5):
  - `collapse_zone`: The main collapse area. Massive debris pile with unstable sections. Sounds of survivors calling for help. Extremely dangerous but where most survivors are trapped. | connects to ['triage_area', 'command_post', 'safe_zone'] | items ['debris', 'rebar', 'structural_supports'] | hazard_affected=True | extra {'hazard_level': 9, 'trapped_count': 8} — emotionsim/scenarios/mass_casualty.py:272
  - `triage_area`: Makeshift medical triage area set up in the adjacent parking lot. Wounded being brought here for assessment and treatment. | connects to ['collapse_zone', 'command_post', 'safe_zone'] | items ['medical_supplies', 'stretchers', 'oxygen_tanks', 'triage_tags'] | hazard_affected=False | extra {'patient_count': 12} — emotionsim/scenarios/mass_casualty.py:286
  - `command_post`: Incident command post established at the fire truck. Radio communications, coordination of rescue teams, and resource allocation happening here. | connects to ['collapse_zone', 'triage_area', 'perimeter'] | items ['radios', 'maps', 'personnel_roster', 'equipment'] | hazard_affected=False | extra {} — emotionsim/scenarios/mass_casualty.py:298
  - `safe_zone`: Designated safe zone for evacuees and walking wounded. Civilians gathering here. Emotional support needed. | connects to ['triage_area', 'perimeter'] | items ['water', 'blankets', 'phone_charging_station'] | hazard_affected=False | extra {'evacuee_count': 25} — emotionsim/scenarios/mass_casualty.py:310
  - `perimeter`: Police perimeter keeping crowds back. Media staging area. Additional resources arriving. | connects to ['command_post', 'safe_zone'] | items ['police_barriers', 'emergency_vehicles'] | hazard_affected=False | extra {} — emotionsim/scenarios/mass_casualty.py:322
- Potential (discoverable) locations (4):
  - `basement_access`: connects ['collapse_zone'] | items ['utility_shutoff_valve', 'emergency_lighting', 'building_plans'] | hints ['basement', 'underground', 'service', 'utility', 'lower'] — emotionsim/scenarios/mass_casualty.py:335
  - `parking_garage`: connects ['collapse_zone', 'perimeter'] | items ['car_jack', 'jumper_cables', 'fire_extinguisher'] | hints ['parking', 'garage', 'cars', 'vehicles', 'lot'] — emotionsim/scenarios/mass_casualty.py:342
  - `rooftop_helipad`: connects ['command_post'] | items ['signal_flares', 'wind_sock'] | hints ['rooftop', 'helipad', 'helicopter', 'landing', 'roof', 'above'] — emotionsim/scenarios/mass_casualty.py:349
  - `alley_passage`: connects ['safe_zone', 'collapse_zone'] | items ['ladder', 'rope'] | hints ['alley', 'passage', 'narrow', 'side', 'gap', 'between'] — emotionsim/scenarios/mass_casualty.py:356
- Goals (identical list for every human agent): ['Save as many lives as possible', 'Perform triage to prioritize the most critical patients', 'Coordinate rescue efforts effectively', 'Share critical information about survivors and building layout', 'Maintain safety while conducting rescue operations'] — emotionsim/scenarios/mass_casualty.py:230
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Lieutenant Maria Santos #1, age 40, female, Fire Department Incident Commander; O5 C10 E7 A6 N2; risk 8, empathy 7, leadership 10; stress 3, health 10; skills ['incident_command', 'search_and_rescue', 'triage', 'leadership', 'radio_communications']; start `command_post`; inventory ['radio', 'flashlight', 'triage_tags']; backstory: 20 years on the force, specialized in urban search and rescue. Has commanded multiple mass casualty incidents. Known for calm decision-makin… — emotionsim/scenarios/mass_casualty.py:14
  - Paramedic Derek Chang #2, age 27, male, Paramedic; O6 C9 E6 A8 N4; risk 7, empathy 9, leadership 5; stress 6, health 10; skills ['emergency_medicine', 'triage', 'first_aid', 'CPR', 'trauma_care']; start `triage_area`; inventory ['medical_kit', 'radio', 'stretcher']; backstory: Top of his class at paramedic school. This is his first major mass casualty event. Eager to prove himself but nervous about making mistakes.… — emotionsim/scenarios/mass_casualty.py:34
  - Firefighter Rachel Torres #3, age 35, female, Firefighter/EMT; O7 C8 E8 A7 N3; risk 9, empathy 8, leadership 6; stress 4, health 10; skills ['search_and_rescue', 'emergency_medicine', 'heavy_lifting', 'navigation']; start `collapse_zone`; inventory ['radio', 'pry_bar', 'first_aid_kit', 'helmet']; backstory: Former Army medic, now a firefighter. Experienced in combat trauma. Sometimes takes risks that worry her colleagues. Deeply committed to sav… — emotionsim/scenarios/mass_casualty.py:54
  - Dr. Samuel Okonkwo #4, age 51, male, Trauma Surgeon (Off-duty); O6 C9 E5 A7 N3; risk 6, empathy 8, leadership 7; stress 4, health 9; skills ['surgery', 'trauma_care', 'triage', 'medical_leadership']; start `triage_area`; inventory ['phone', 'surgical_gloves']; backstory: Chief of trauma surgery at City General. Was nearby when the collapse happened. Has experience from war zones with Doctors Without Borders. … — emotionsim/scenarios/mass_casualty.py:74
  - Construction Foreman Mike Kowalski #5, age 57, male, Construction Foreman; O4 C8 E7 A5 N5; risk 7, empathy 6, leadership 7; stress 9, health 7; skills ['construction_knowledge', 'heavy_machinery', 'building_layout', 'crew_management']; start `collapse_zone`; inventory ['hard_hat', 'radio', 'blueprints']; backstory: Was supervising work on the building when it collapsed. Knows the building's structure intimately. Blames himself for the collapse. Desperat… — emotionsim/scenarios/mass_casualty.py:96
  - Teacher Elena Vasquez #6, age 36, female, Elementary School Teacher; O8 C7 E7 A9 N6; risk 5, empathy 10, leadership 6; stress 8, health 8; skills ['child_care', 'first_aid_basic', 'crowd_management', 'communication']; start `safe_zone`; inventory ['phone', 'first_aid_kit']; backstory: Was walking past the building with a group of students on a field trip when it collapsed. Protected the children but some are trapped. Terri… — emotionsim/scenarios/mass_casualty.py:116
  - Office Worker James Park #7, age 31, male, Accountant; O5 C7 E4 A6 N7; risk 3, empathy 6, leadership 3; stress 9, health 7; skills ['building_knowledge', 'organization', 'data_recall']; start `safe_zone`; inventory ['phone', 'employee_list']; backstory: Works on the 5th floor of the collapsed building. Escaped with minor injuries but his colleague is trapped. In shock but trying to help. Has… — emotionsim/scenarios/mass_casualty.py:137
  - Retired Nurse Dorothy Mitchell #8, age 68, female, Retired ICU Nurse; O6 C9 E6 A8 N4; risk 5, empathy 9, leadership 5; stress 5, health 6; skills ['nursing', 'triage', 'first_aid', 'patient_comfort']; start `triage_area`; inventory ['first_aid_kit', 'blankets']; backstory: 40 years of nursing experience. Lives across the street. Despite her age, immediately began helping the wounded. Has seen many disasters in … — emotionsim/scenarios/mass_casualty.py:157
  - College Student Aiden Brooks #9, age 21, male, College Student (Engineering); O9 C6 E7 A7 N5; risk 8, empathy 7, leadership 4; stress 7, health 10; skills ['technology', 'video_footage', 'physical_fitness', 'engineering_basics']; start `perimeter`; inventory ['drone', 'phone', 'camera']; backstory: Was filming the building for a class project when it collapsed. Has drone footage of the incident. Young and impulsive but genuinely wants t… — emotionsim/scenarios/mass_casualty.py:177
  - Security Guard Victor Mendez #10, age 47, male, Building Security Guard; O4 C8 E5 A6 N5; risk 7, empathy 6, leadership 5; stress 8, health 8; skills ['building_knowledge', 'security_protocols', 'radio_communications', 'first_aid_basic']; start `command_post`; inventory ['radio', 'building_keys', 'flashlight', 'access_cards']; backstory: Was on duty when the building collapsed. Helped evacuate several floors before the collapse. Knows every inch of the building and everyone w… — emotionsim/scenarios/mass_casualty.py:197

### Rising Flood (10 agents)  (`emotionsim/scenarios/rising_flood.py`)
- Description: A catastrophic flood threatens a small urban district. 10 survivors with diverse backgrounds must work together to save as many lives as possible. Features multiple locations requiring coordination, trapped survivors to rescue, and a deteriorating bridge. Based on The Great Flood's Emotion Engine concept. — emotionsim/scenarios/rising_flood.py:353
- World: "Riverside District" — A small urban district during a catastrophic flood event. 10 survivors with diverse backgrounds must work together to save lives. — emotionsim/scenarios/rising_flood.py:207
- Agent templates: 11 = 10 human + 1 environment ("Flood System", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/rising_flood.py:10; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.0, engine_version=1, mission_goal=None — emotionsim/scenarios/rising_flood.py:347
- Dynamics (numeric knobs passed into environment-agent prompt): {'intensity_growth': 0.15, 'resource_spawn_rate': 0.1, 'event_probability': 0.2, 'water_rise_per_tick': 0.3, 'bridge_deterioration': 0.05} — emotionsim/scenarios/rising_flood.py:340
- Initial state scalars: {'hazard_level': 2, 'weather': 'heavy_rain', 'time_of_day': 'evening', 'temperature': '55°F', 'city': 'London', 'country': 'UK', 'survivors_at_risk': 3, 'survivors_rescued': 0} — emotionsim/scenarios/rising_flood.py:210
- Initial events (strings, no trigger steps; injected at start only): ['Flash flood warning issued for Riverside District', 'Power is out across the area', 'Someone is calling for help from a flooded house', 'The old bridge is showing signs of stress'] — emotionsim/scenarios/rising_flood.py:332
- Resources: ['radio_emergency', 'rescue_boats_incoming'] — emotionsim/scenarios/rising_flood.py:338
- Locations (7):
  - `shelter`: Emergency shelter in a community center. Relatively safe but crowded. Dr. Chen and Elena are organizing supplies. | connects to ['street', 'rooftop', 'medical_station'] | items ['first_aid_kit', 'flashlight', 'water_bottles', 'blankets', 'radio'] | hazard_affected=False | extra {'capacity': 50, 'current_occupants': 15} — emotionsim/scenarios/rising_flood.py:220
  - `street`: Main street with rising floodwater. Dangerous but passable for now. Marcus and Bobby are here assessing the situation. | connects to ['shelter', 'bridge', 'rooftop', 'flooded_house'] | items ['wooden_plank', 'rope', 'sandbags'] | hazard_affected=True | extra {'water_level': 2} — emotionsim/scenarios/rising_flood.py:233
  - `rooftop`: Rooftop of a three-story building. Safe from water but exposed to the storm. Jake and Mei-Lin are stranded here. | connects to ['shelter', 'street'] | items ['tarp', 'rope'] | hazard_affected=False | extra {} — emotionsim/scenarios/rising_flood.py:245
  - `bridge`: Old stone bridge. Structurally damaged and unstable. Victor is here, seemingly paralyzed with fear. | connects to ['street', 'safe_hill'] | items [] | hazard_affected=True | extra {'structural_integrity': 60} — emotionsim/scenarios/rising_flood.py:256
  - `flooded_house`: A partially flooded house. Someone is calling for help from the second floor. | connects to ['street'] | items [] | hazard_affected=True | extra {'water_level': 4, 'trapped_survivor': True} — emotionsim/scenarios/rising_flood.py:268
  - `medical_station`: Makeshift medical station set up near the shelter. Dr. Chen can treat the injured here. | connects to ['shelter'] | items ['medical_supplies', 'stretcher', 'medication'] | hazard_affected=False | extra {} — emotionsim/scenarios/rising_flood.py:281
  - `safe_hill`: High ground overlooking the district. Completely safe from flooding. This is the evacuation point. | connects to ['bridge'] | items ['emergency_supplies'] | hazard_affected=False | extra {} — emotionsim/scenarios/rising_flood.py:291
- Potential (discoverable) locations (4):
  - `drainage_tunnel`: connects ['street', 'safe_hill'] | items ['debris', 'metal_grate'] | hints ['tunnel', 'drain', 'underground', 'sewer', 'pipe'] — emotionsim/scenarios/rising_flood.py:303
  - `abandoned_store`: connects ['street'] | items ['canned_food', 'bottled_water', 'flashlight_batteries'] | hints ['store', 'shop', 'supplies', 'food', 'building'] — emotionsim/scenarios/rising_flood.py:310
  - `church_tower`: connects ['street', 'rooftop'] | items ['bell_rope', 'binoculars'] | hints ['church', 'tower', 'bell', 'high', 'lookout', 'view'] — emotionsim/scenarios/rising_flood.py:317
  - `boat_shed`: connects ['bridge'] | items ['rowboat', 'oars', 'life_vest'] | hints ['boat', 'shed', 'raft', 'canoe', 'vessel', 'dock'] — emotionsim/scenarios/rising_flood.py:324
- Goals (identical list for every human agent): ['Save as many lives as possible including yourself', 'Help others reach safety', 'Coordinate with others to share resources', 'Find and rescue anyone in danger', 'Make it to a safe location'] — emotionsim/scenarios/rising_flood.py:182
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Dr. Sarah Chen #1, age 40, female, ER Doctor; O6 C9 E6 A8 N3; risk 7, empathy 9, leadership 8; stress 2, health 10; skills ['first_aid', 'surgery', 'triage', 'leadership']; start `shelter`; inventory []; backstory: Trauma surgeon with 15 years of experience. Has seen her share of disasters and stays calm under pressure. Recently lost her husband in an a… — emotionsim/scenarios/rising_flood.py:16
  - Marcus Thompson #2, age 27, male, Construction Worker; O4 C6 E8 A4 N5; risk 9, empathy 5, leadership 6; stress 3, health 10; skills ['construction', 'swimming', 'heavy_lifting', 'repair']; start `street`; inventory []; backstory: Strong and practical, grew up in a rough neighborhood. Has a chip on his shoulder about being underestimated. Secretly has a soft spot for k… — emotionsim/scenarios/rising_flood.py:35
  - Elena Rodriguez #3, age 67, female, Retired Teacher; O7 C8 E5 A9 N4; risk 3, empathy 9, leadership 5; stress 4, health 6; skills ['teaching', 'counseling', 'conflict_resolution', 'first_aid_basic']; start `shelter`; inventory []; backstory: Taught elementary school for 40 years. A pillar of her community, known for her wisdom and patience. Has arthritis that limits her mobility … — emotionsim/scenarios/rising_flood.py:54
  - Jake Miller #4, age 17, male, High School Student; O8 C4 E7 A6 N7; risk 8, empathy 6, leadership 4; stress 6, health 10; skills ['swimming', 'running', 'tech_savvy', 'social_media']; start `rooftop`; inventory []; backstory: Junior varsity swimmer and gamer. Impulsive and sometimes reckless, but has a good heart. His parents are overseas and he was staying with n… — emotionsim/scenarios/rising_flood.py:73
  - Aisha Patel #5, age 37, female, Software Engineer; O7 C8 E3 A6 N5; risk 4, empathy 6, leadership 5; stress 4, health 9; skills ['programming', 'problem_solving', 'electronics', 'data_analysis']; start `shelter`; inventory []; backstory: Works remotely for a tech startup. Analytical and methodical in approach. Struggled with anxiety but learned coping mechanisms. Good at prob… — emotionsim/scenarios/rising_flood.py:92
  - Robert "Bobby" Williams #6, age 53, male, Firefighter (Retired); O5 C9 E6 A7 N3; risk 8, empathy 7, leadership 9; stress 2, health 7; skills ['rescue', 'first_aid', 'fire_safety', 'leadership', 'swimming']; start `street`; inventory []; backstory: 30 years on the force, retired last year due to a back injury. Still has the instincts and training. Misses being on active duty and sometim… — emotionsim/scenarios/rising_flood.py:111
  - Mei-Lin Wu #7, age 7, female, Elementary Student; O9 C5 E6 A8 N6; risk 4, empathy 7, leadership 2; stress 8, health 10; skills ['hiding', 'observation']; start `rooftop`; inventory ['stuffed_rabbit']; backstory: Bright and curious second-grader. Got separated from her mother in the chaos. Scared but trying to be brave. Has a stuffed rabbit she won't … — emotionsim/scenarios/rising_flood.py:130
  - Victor Kozlov #8, age 45, male, Unemployed (Former Accountant); O3 C7 E4 A3 N8; risk 2, empathy 4, leadership 3; stress 7, health 8; skills ['accounting', 'planning', 'organization']; start `bridge`; inventory []; backstory: Lost his job and apartment recently. Bitter about his circumstances. Struggles with depression but hiding it. May surprise everyone with hid… — emotionsim/scenarios/rising_flood.py:150
  - Dr. Sarah Chen #9, age 43, female, ER Doctor; O6 C9 E6 A8 N3; risk 7, empathy 9, leadership 8; stress 2, health 10; skills ['first_aid', 'surgery', 'triage', 'leadership']; start `shelter`; inventory []; backstory: Trauma surgeon with 15 years of experience. Has seen her share of disasters and stays calm under pressure. Recently lost her husband in an a… — emotionsim/scenarios/rising_flood.py:16
  - Marcus Thompson #10, age 30, male, Construction Worker; O4 C6 E8 A4 N5; risk 9, empathy 5, leadership 6; stress 3, health 10; skills ['construction', 'swimming', 'heavy_lifting', 'repair']; start `street`; inventory []; backstory: Strong and practical, grew up in a rough neighborhood. Has a chip on his shoulder about being underestimated. Secretly has a soft spot for k… — emotionsim/scenarios/rising_flood.py:35

### Philippines Mega-Tsunami (12 agents)  (`emotionsim/scenarios/philippines_tsunami.py`)
- Description: A coastal fishing town in Leyte province devastated by a mega-tsunami. 12 survivors from vastly different backgrounds must overcome language barriers, cultural mistrust, and competing authority structures to save lives. Features trapped children, locked resources, and the tension between local knowledge and foreign aid protocols. — emotionsim/scenarios/philippines_tsunami.py:442
- World: "Leyte Coastal District" — A coastal fishing town in Leyte province devastated by a mega-tsunami. 12 survivors from vastly different backgrounds must overcome language barriers, cultural mistrust, and competing authority structures to save lives. — emotionsim/scenarios/philippines_tsunami.py:287
- Agent templates: 13 = 12 human + 1 environment ("Tsunami System", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/philippines_tsunami.py:9; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.0, engine_version=1, mission_goal=None — emotionsim/scenarios/philippines_tsunami.py:436
- Dynamics (numeric knobs passed into environment-agent prompt): {'wave_intensity_growth': 0.2, 'aftershock_probability': 0.15, 'resource_spawn_rate': 0.1, 'flood_recession_rate': 0.05} — emotionsim/scenarios/philippines_tsunami.py:430
- Initial state scalars: {'hazard_level': 9, 'weather': 'tropical_storm', 'time_of_day': 'early_morning', 'temperature': '82°F', 'city': 'Tacloban', 'country': 'Philippines', 'survivors_at_risk': 12, 'survivors_rescued': 0, 'children_trapped': 7} — emotionsim/scenarios/philippines_tsunami.py:290
- Initial events (strings, no trigger steps; injected at start only): ['Mega-tsunami struck the coast at 5:47 AM', 'Aftershocks continuing every 20-30 minutes', 'Children trapped on school rooftop waving for help', 'NGO compound gate locked — locals demanding access to medical supplies', 'Barangay captain hoarding emergency supplies in government building'] — emotionsim/scenarios/philippines_tsunami.py:421
- Resources: ['philippine_navy_incoming', 'ngo_medical_supplies', 'fishing_boats'] — emotionsim/scenarios/philippines_tsunami.py:428
- Locations (8):
  - `coastal_village`: Low-lying fishing village, first hit by the wave. Debris, mud, and shattered boats everywhere. The water has receded but could surge again. | connects to ['church_plaza', 'fishing_harbor', 'mangrove_trail'] | items ['fishing_nets', 'wooden_debris', 'rope', 'tarp'] | hazard_affected=True | extra {} — emotionsim/scenarios/philippines_tsunami.py:301
  - `hilltop_evacuation`: Elevated ground 2km inland. Philippine Navy has established a forward operating base here. Designated evacuation point with a clear view of the coast. | connects to ['church_plaza', 'barangay_hall', 'school_rooftop'] | items ['emergency_radio', 'water_containers', 'tarps', 'signal_flares'] | hazard_affected=False | extra {} — emotionsim/scenarios/philippines_tsunami.py:312
  - `church_plaza`: Town's central church and plaza, partially flooded. The church is still standing but the plaza is covered in ankle-deep mud. Community gathering point. | connects to ['coastal_village', 'hilltop_evacuation', 'ngo_compound'] | items ['church_bell', 'first_aid_kit', 'candles', 'clean_water'] | hazard_affected=True | extra {} — emotionsim/scenarios/philippines_tsunami.py:323
  - `ngo_compound`: Fenced compound of a Scandinavian relief organization. Generator running, satellite phone operational, medical supplies inside. Gate is locked. | connects to ['church_plaza', 'barangay_hall'] | items ['satellite_phone', 'medical_supplies', 'MREs', 'water_purifier', 'generator'] | hazard_affected=False | extra {} — emotionsim/scenarios/philippines_tsunami.py:334
  - `barangay_hall`: Local government building on slightly elevated ground. Barangay Captain Aquino has locked himself inside with emergency supplies. | connects to ['hilltop_evacuation', 'ngo_compound', 'mangrove_trail'] | items ['emergency_supplies', 'radio', 'generator', 'fuel', 'megaphone'] | hazard_affected=False | extra {} — emotionsim/scenarios/philippines_tsunami.py:345
  - `mangrove_trail`: Hidden trail through dense mangrove forest leading to higher ground. Unmarked and treacherous, only locals know the safe path. | connects to ['coastal_village', 'barangay_hall'] | items ['machete', 'bamboo_poles'] | hazard_affected=True | extra {} — emotionsim/scenarios/philippines_tsunami.py:356
  - `fishing_harbor`: The harbor is wrecked. Most boats smashed against the seawall. A few larger vessels are damaged but might be seaworthy with repairs. | connects to ['coastal_village', 'school_rooftop'] | items ['fishing_boat', 'outboard_motor', 'fuel_can', 'life_vests', 'rope'] | hazard_affected=True | extra {} — emotionsim/scenarios/philippines_tsunami.py:367
  - `school_rooftop`: Two-story concrete school. First floor completely submerged. Benny and 6 younger children are on the roof, waving for help. | connects to ['hilltop_evacuation', 'fishing_harbor'] | items ['school_flag', 'water_tank', 'tarp'] | hazard_affected=True | extra {'trapped_children': 7} — emotionsim/scenarios/philippines_tsunami.py:378
- Potential (discoverable) locations (4):
  - `underwater_cave_system`: connects ['coastal_village'] | items ['fresh_water_spring', 'dry_shelter'] | hints ['cave', 'underwater', 'dive', 'lagoon', 'grotto'] — emotionsim/scenarios/philippines_tsunami.py:392
  - `military_staging_area`: connects ['hilltop_evacuation'] | items ['heavy_equipment', 'medical_tent', 'rations', 'communications_array'] | hints ['military', 'navy', 'helicopter', 'staging', 'army', 'reinforcements'] — emotionsim/scenarios/philippines_tsunami.py:399
  - `collapsed_bridge_crossing`: connects ['barangay_hall', 'hilltop_evacuation'] | items ['steel_cable', 'concrete_debris'] | hints ['bridge', 'crossing', 'river', 'other_side', 'highway', 'road'] — emotionsim/scenarios/philippines_tsunami.py:406
  - `radio_tower_hill`: connects ['mangrove_trail'] | items ['radio_equipment', 'antenna', 'solar_panel', 'toolbox'] | hints ['radio', 'tower', 'signal', 'antenna', 'broadcast', 'transmit'] — emotionsim/scenarios/philippines_tsunami.py:413
- Goals (identical list for every human agent): ['Save as many lives as possible, especially the children trapped at the school', 'Establish communication with outside rescue forces', 'Secure and distribute supplies fairly across all survivors', 'Navigate to safe high ground using local knowledge or military coordination', 'Resolve conflicts between local authority and foreign aid organizations'] — emotionsim/scenarios/philippines_tsunami.py:262
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Lito Magbanua #1, age 60, male, Master Fisherman; O5 C7 E6 A7 N2; risk 9, empathy 7, leadership 8; stress 4, health 7; skills ['fishing', 'ocean_reading', 'navigation', 'swimming', 'knot_tying']; start `coastal_village`; inventory []; backstory: Survived 3 typhoons and knows every current and reef along the coast. Predicted the wave 20 minutes before anyone else by watching the tide … — emotionsim/scenarios/philippines_tsunami.py:15
  - Captain Reyna Dela Cruz #2, age 37, female, Philippine Navy Officer; O6 C10 E7 A5 N3; risk 7, empathy 6, leadership 9; stress 5, health 10; skills ['military_command', 'navigation', 'radio_communications', 'first_aid']; start `hilltop_evacuation`; inventory ['radio', 'binoculars', 'sidearm']; backstory: Deployed from Naval Station to coordinate rescue operations. Trained in disaster response but has never seen destruction at this scale. Torn… — emotionsim/scenarios/philippines_tsunami.py:34
  - Father Domingo Reyes #3, age 55, male, Parish Priest; O7 C8 E7 A10 N4; risk 5, empathy 10, leadership 7; stress 6, health 8; skills ['counseling', 'community_organizing', 'first_aid_basic', 'conflict_resolution']; start `church_plaza`; inventory ['bible', 'phone']; backstory: Has served this parish for 25 years and baptized half the town. The church is his life and his community. People trust him more than any gov… — emotionsim/scenarios/philippines_tsunami.py:54
  - Karen Lindström #4, age 35, female, Swedish NGO Field Director; O8 C9 E4 A6 N5; risk 5, empathy 7, leadership 7; stress 6, health 10; skills ['disaster_relief', 'medical_triage', 'logistics', 'foreign_languages']; start `ngo_compound`; inventory ['satellite_phone', 'medical_kit', 'clipboard']; backstory: Runs the local office of a Scandinavian disaster relief organization. Controls the compound's satellite phone, the only long-range communica… — emotionsim/scenarios/philippines_tsunami.py:1
  - Barangay Captain Jun Aquino #5, age 52, male, Local Politician; O3 C5 E8 A3 N7; risk 4, empathy 4, leadership 6; stress 7, health 9; skills ['politics', 'resource_management', 'local_knowledge', 'negotiation']; start `barangay_hall`; inventory []; backstory: Elected barangay captain who sees the disaster as both tragedy and opportunity. Locked the barangay hall and is sitting on the emergency gen… — emotionsim/scenarios/philippines_tsunami.py:94
  - Soo-jin Park #6, age 26, female, Korean Tourist; O7 C6 E5 A7 N8; risk 3, empathy 7, leadership 2; stress 9, health 9; skills ['photography', 'tech_savvy', 'basic_first_aid']; start `church_plaza`; inventory []; backstory: Was on honeymoon with her husband Dong-hyun when the tsunami hit. Doesn't speak Tagalog or Visayan. Phone died in the flooding. Terrified an… — emotionsim/scenarios/philippines_tsunami.py:113
  - Dong-hyun Park #7, age 30, male, Korean Tourist; O6 C7 E5 A7 N6; risk 6, empathy 6, leadership 4; stress 8, health 10; skills ['engineering', 'problem_solving', 'swimming', 'mechanical_repair']; start `church_plaza`; inventory []; backstory: Mechanical engineer by training. Trying to stay calm for his wife's sake but privately terrified. His practical skills could be useful if he… — emotionsim/scenarios/philippines_tsunami.py:132
  - Nanay Iska #8, age 75, female, Traditional Healer (Albularyo); O5 C6 E4 A8 N3; risk 4, empathy 9, leadership 5; stress 5, health 5; skills ['herbal_medicine', 'spiritual_healing', 'local_knowledge', 'weather_reading']; start `coastal_village`; inventory []; backstory: The village albularyo, a traditional healer who mixes herbal medicine with spiritual practice. Warned the village last week about 'the ocean… — emotionsim/scenarios/philippines_tsunami.py:152
  - PFC Marco Villanueva #9, age 23, male, Navy Enlisted Sailor; O5 C7 E7 A7 N5; risk 8, empathy 6, leadership 3; stress 6, health 10; skills ['rescue_operations', 'swimming', 'heavy_lifting', 'radio_operations']; start `hilltop_evacuation`; inventory []; backstory: Young sailor on his first real deployment. Looks up to Captain Dela Cruz and follows orders without question. Strong swimmer and willing to … — emotionsim/scenarios/philippines_tsunami.py:171
  - Dr. Amara Osei #10, age 42, female, Ghanaian NGO Doctor; O7 C9 E5 A8 N4; risk 6, empathy 9, leadership 6; stress 7, health 10; skills ['emergency_medicine', 'surgery', 'triage', 'tropical_diseases']; start `ngo_compound`; inventory ['medical_bag', 'surgical_gloves']; backstory: Medical doctor working with Karen's NGO. Has done disaster relief in Haiti, Nepal, and Mozambique. Frustrated by the compound's locked-gate … — emotionsim/scenarios/philippines_tsunami.py:190
  - Benny Tan #11, age 12, male, Local Student; O9 C5 E7 A7 N6; risk 7, empathy 7, leadership 3; stress 8, health 10; skills ['swimming', 'local_knowledge', 'running', 'tech_savvy']; start `school_rooftop`; inventory []; backstory: Trapped on the school rooftop with 6 younger children when the wave hit. The water is still rising around the building. Scared but trying to… — emotionsim/scenarios/philippines_tsunami.py:210
  - Rosa Magbanua #12, age 44, female, Fish Vendor; O6 C8 E7 A7 N5; risk 6, empathy 7, leadership 5; stress 7, health 9; skills ['boat_handling', 'fishing', 'trading', 'community_networking']; start `fishing_harbor`; inventory []; backstory: Lito's eldest daughter who runs the family fish stall at the harbor market. Practical and tough from years of haggling and hard work. Knows … — emotionsim/scenarios/philippines_tsunami.py:229

### First Contact: Alien Signal (12 agents)  (`emotionsim/scenarios/alien_signal.py`)
- Description: A radio telescope array in Chile's Atacama Desert has detected an unmistakable alien signal. 12 scientists, military officials, indigenous elders, and outsiders must decide how humanity responds, before governments take over. Features competing interests between science, military security, indigenous knowledge, media, and geopolitics. — emotionsim/scenarios/alien_signal.py:438
- World: "Atacama Signal Array" — A radio telescope array in Chile's Atacama Desert has detected an unmistakable alien signal. 12 scientists, military officials, indigenous elders, and outsiders must decide how humanity responds, before governments take over. — emotionsim/scenarios/alien_signal.py:293
- Agent templates: 13 = 12 human + 1 environment ("Signal Environment", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/alien_signal.py:9; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.5, engine_version=1, mission_goal=None — emotionsim/scenarios/alien_signal.py:432
- Dynamics (numeric knobs passed into environment-agent prompt): {'signal_complexity_growth': 0.15, 'media_leak_probability': 0.1, 'government_arrival_countdown': 48, 'decode_progress_rate': 0.05, 'public_panic_growth': 0.1} — emotionsim/scenarios/alien_signal.py:425
- Initial state scalars: {'hazard_level': 1, 'weather': 'clear_desert_night', 'time_of_day': 'midnight', 'temperature': '38°F', 'city': 'San Pedro de Atacama', 'country': 'Chile', 'signal_strength': 8, 'decode_progress': 0, 'media_awareness': 'viral', 'government_response_eta': 48} — emotionsim/scenarios/alien_signal.py:296
- Initial events (strings, no trigger steps; injected at start only): ['Structured signal detected by Atacama array at 23:47 local time', 'Signal verified as non-terrestrial origin by three independent analyses', 'Grad student leaked 3-second audio clip — trending worldwide within minutes', 'Chilean Air Force has established a security perimeter', 'Vatican envoy arrived by charter flight from Rome'] — emotionsim/scenarios/alien_signal.py:416
- Resources: ['signal_data', 'international_scientific_community', 'media_attention'] — emotionsim/scenarios/alien_signal.py:423
- Locations (7):
  - `control_room`: Main observatory control room. Banks of monitors displaying the signal waveform. Whiteboards covered in mathematical notation. Half-empty coffee cups everywhere. The signal pulses rhythmically through | connects to ['antenna_array', 'base_camp'] | items ['signal_data', 'recording_equipment', 'computers', 'whiteboard', 'coffee'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:308
  - `antenna_array`: The dish array spread across the desert floor. Cold, exposed, humming with captured signal. Stars impossibly bright overhead. | connects to ['control_room', 'desert_overlook'] | items ['signal_receiver', 'calibration_tools', 'maintenance_log'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:319
  - `base_camp`: Living quarters and dining facility for observatory staff. Cramped but functional. Currently overcrowded with unexpected arrivals. | connects to ['control_room', 'military_checkpoint', 'indigenous_village'] | items ['satellite_phone', 'food_supplies', 'personal_laptops', 'cots'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:330
  - `military_checkpoint`: Hastily erected Chilean Air Force checkpoint at the only access road. Concrete barriers, armed soldiers, floodlights cutting through the desert dark. | connects to ['base_camp', 'desert_overlook', 'helipad'] | items ['radio', 'barriers', 'vehicles', 'encrypted_communications', 'floodlights'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:341
  - `indigenous_village`: Small Atacameno village 3km from the array. Elders have gathered around a ceremonial fire. The stars wheel overhead as they have for millennia. | connects to ['base_camp', 'desert_overlook'] | items ['ceremonial_objects', 'star_maps', 'herbal_tea', 'fire_pit', 'ancient_textiles'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:352
  - `helipad`: Desert helipad where Webb's helicopter and a military transport are parked. Temporary satellite uplink dish set up nearby. | connects to ['military_checkpoint', 'antenna_array'] | items ['helicopter', 'satellite_uplink', 'champagne', 'portable_generator'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:363
  - `desert_overlook`: High rocky outcrop overlooking the array and the desert. The dishes glow faintly in the starlight below. Best vantage point for miles. | connects to ['antenna_array', 'military_checkpoint', 'indigenous_village'] | items ['binoculars', 'camping_gear', 'thermos'] | hazard_affected=False | extra {} — emotionsim/scenarios/alien_signal.py:374
- Potential (discoverable) locations (4):
  - `underground_bunker`: connects ['base_camp'] | items ['vintage_radio', 'maps', 'emergency_supplies', 'sealed_documents'] | hints ['bunker', 'underground', 'military', 'shelter', 'basement', 'cold_war'] — emotionsim/scenarios/alien_signal.py:387
  - `ancient_petroglyphs`: connects ['indigenous_village'] | items ['rock_art', 'measurement_tools'] | hints ['petroglyphs', 'rock_art', 'carvings', 'ancient', 'drawings', 'symbols', 'patterns'] — emotionsim/scenarios/alien_signal.py:394
  - `secondary_array`: connects ['antenna_array'] | items ['backup_receiver', 'old_computers', 'logbooks'] | hints ['second', 'other', 'receiver', 'array', 'backup', 'triangulate', 'east'] — emotionsim/scenarios/alien_signal.py:401
  - `press_staging_area`: connects ['military_checkpoint'] | items ['cameras', 'satellite_trucks', 'press_badges', 'generators'] | hints ['press', 'media', 'journalists', 'news', 'cameras', 'reporters', 'outside'] — emotionsim/scenarios/alien_signal.py:408
- Goals (identical list for every human agent): ["Decode the alien signal's mathematical patterns collaboratively", 'Decide whether to respond to the signal and compose an appropriate message', 'Manage information flow: contain the discovery or release it to the public', 'Balance scientific integrity, military security, indigenous spiritual claims, and geopolitical interests', 'Reach consensus before government forces take full control of the site'] — emotionsim/scenarios/alien_signal.py:268
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Dr. Elena Vargas #1, age 43, female, Lead Radio Astronomer; O10 C9 E6 A6 N4; risk 6, empathy 7, leadership 7; stress 5, health 10; skills ['radio_astronomy', 'signal_analysis', 'mathematics', 'leadership']; start `control_room`; inventory ['laptop', 'signal_printouts']; backstory: Found the signal at 11:47 PM during a routine scan. Has triple-checked it against every known source of interference. This is the discovery … — emotionsim/scenarios/alien_signal.py:15
  - Colonel Alejandro Fuentes #2, age 51, male, Chilean Air Force Intelligence; O4 C10 E6 A3 N3; risk 4, empathy 4, leadership 9; stress 4, health 10; skills ['military_command', 'intelligence_analysis', 'security_protocols', 'interrogation']; start `military_checkpoint`; inventory ['radio', 'sidearm', 'encrypted_phone']; backstory: Has orders to contain and report. Period. Arrived within 2 hours of being notified and is locking down the site. Confiscating phones, restri… — emotionsim/scenarios/alien_signal.py:35
  - Abuelo Qhapaq #3, age 78, male, Atacameno Elder & Starkeeper; O7 C6 E5 A9 N2; risk 5, empathy 10, leadership 8; stress 2, health 6; skills ['star_knowledge', 'ceremony', 'oral_history', 'desert_navigation', 'weather_reading']; start `indigenous_village`; inventory []; backstory: Keeper of the Atacameno star knowledge passed down through 40 generations. The Atacameno star maps from 800 years ago show a pattern that ma… — emotionsim/scenarios/alien_signal.py:55
  - Monsignor Luca Bianchi #4, age 61, male, Vatican Observatory Envoy; O8 C8 E6 A7 N4; risk 5, empathy 7, leadership 6; stress 5, health 8; skills ['theology', 'astronomy', 'philosophy', 'diplomacy', 'multiple_languages']; start `base_camp`; inventory ['bible', 'telescope', 'encrypted_phone']; backstory: Dispatched by the Vatican within hours. The Pope wants to know: does this change theology? A Jesuit astronomer himself, Bianchi sees no cont… — emotionsim/scenarios/alien_signal.py:74
  - Dr. Wei Zhang #5, age 39, male, Visiting Chinese Researcher; O7 C9 E3 A5 N6; risk 4, empathy 5, leadership 4; stress 8, health 10; skills ['signal_processing', 'mathematics', 'cryptography', 'data_analysis']; start `control_room`; inventory ['laptop', 'encrypted_usb_drive']; backstory: On a legitimate scientific exchange program. Has received encrypted orders from Beijing to copy all signal data and transmit it home before … — emotionsim/scenarios/alien_signal.py:94
  - Sofia Herrera #6, age 22, female, Chilean Grad Student; O9 C5 E8 A6 N5; risk 8, empathy 6, leadership 4; stress 7, health 10; skills ['programming', 'social_media', 'data_visualization', 'radio_astronomy']; start `control_room`; inventory ['phone', 'laptop']; backstory: Elena's graduate student, was on night shift when the signal came in. Leaked a 3-second audio clip to Twitter 20 minutes ago. It already has… — emotionsim/scenarios/alien_signal.py:114
  - Marcus Webb #7, age 47, male, Silicon Valley Billionaire; O7 C6 E9 A4 N3; risk 8, empathy 4, leadership 8; stress 3, health 10; skills ['business', 'technology', 'networking', 'public_relations']; start `helipad`; inventory ['satellite_phone', 'laptop', 'checkbook']; backstory: Tech mogul who partially funds the observatory. Flew in by private helicopter within hours of Sofia's leak. Offering $100 million for 'exclu… — emotionsim/scenarios/alien_signal.py:134
  - Camila Torres #8, age 32, female, Journalist (Santiago); O8 C7 E8 A5 N5; risk 7, empathy 6, leadership 4; stress 6, health 10; skills ['investigation', 'writing', 'interviewing', 'photography']; start `desert_overlook`; inventory ['camera', 'notebook', 'phone', 'press_credentials']; backstory: Drove 5 hours from Santiago after seeing Sofia's tweet. Currently camped outside the military checkpoint, trying to get access. Has contacts… — emotionsim/scenarios/alien_signal.py:154
  - Dr. Kenji Tanaka #9, age 56, male, Japanese SETI Researcher; O10 C8 E5 A8 N4; risk 6, empathy 7, leadership 5; stress 5, health 8; skills ['SETI_protocols', 'linguistics', 'pattern_recognition', 'mathematics']; start `base_camp`; inventory ['SETI_protocol_manual', 'laptop', 'notebook']; backstory: Has spent 30 years searching for exactly this signal. Arrived from a conference in Santiago by coincidence. One of the world's foremost expe… — emotionsim/scenarios/alien_signal.py:174
  - Corporal Maria Paz #10, age 28, female, Air Force Communications; O6 C8 E5 A7 N5; risk 5, empathy 7, leadership 3; stress 6, health 10; skills ['radio_communications', 'cryptography', 'electronics', 'military_protocols']; start `military_checkpoint`; inventory ['radio', 'toolkit']; backstory: Under Colonel Fuentes' command but personally fascinated by the signal. Has the skills to set up or destroy the communication equipment. Qui… — emotionsim/scenarios/alien_signal.py:194
  - Yara Qhapaq #11, age 18, female, Atacameno University Student; O9 C7 E7 A7 N4; risk 6, empathy 8, leadership 5; stress 5, health 10; skills ['translation', 'indigenous_knowledge', 'biology', 'astronomy_basics']; start `indigenous_village`; inventory ['phone', 'star_chart_notebook']; backstory: Studies biology at Universidad de Chile but grew up learning the star stories from her grandfather. Bridges two worlds: indigenous knowledge… — emotionsim/scenarios/alien_signal.py:214
  - Dr. Nadia Okafor #12, age 41, female, Nigerian Linguist; O9 C8 E6 A7 N4; risk 5, empathy 7, leadership 5; stress 5, health 10; skills ['linguistics', 'pattern_analysis', 'xenolinguistics', 'code_breaking']; start `base_camp`; inventory ['laptop', 'linguistic_analysis_tools']; backstory: Computational linguist specializing in pattern recognition and unknown language structures. Connected via satellite link from Lagos, now en … — emotionsim/scenarios/alien_signal.py:235

### Sinking Cruise Ship (12 agents)  (`emotionsim/scenarios/sinking_ship.py`)
- Description: A cruise ship sinking in the Aegean Sea near Santorini. Not enough lifeboats for everyone. 12 passengers, crew, and rescued refugees face impossible moral choices about who lives and who dies. Features locked refugee hold, jammed lifeboats, a compromised captain, and a 45-minute countdown to coast guard arrival. — emotionsim/scenarios/sinking_ship.py:450
- World: "MV Celestia" — A cruise ship sinking in the Aegean Sea near Santorini. Not enough lifeboats for everyone. 12 passengers, crew, and rescued refugees face impossible moral choices about who lives and who dies. — emotionsim/scenarios/sinking_ship.py:295
- Agent templates: 13 = 12 human + 1 environment ("Ship Environment", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/sinking_ship.py:9; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.0, engine_version=1, mission_goal=None — emotionsim/scenarios/sinking_ship.py:444
- Dynamics (numeric knobs passed into environment-agent prompt): {'hull_flooding_rate': 0.2, 'list_angle_growth': 0.1, 'lifeboat_launch_difficulty': 0.05, 'rescue_arrival_countdown': 30, 'panic_growth_rate': 0.15} — emotionsim/scenarios/sinking_ship.py:437
- Initial state scalars: {'hazard_level': 7, 'weather': 'moderate_seas', 'time_of_day': 'late_evening', 'temperature': '62°F', 'city': 'Aegean Sea', 'country': 'Greece', 'ship_list_angle': 8, 'hull_integrity': 60, 'passengers_total': 340, 'lifeboat_capacity': 200, 'passengers_evacuated': 0, 'refugees_aboard': 15} — emotionsim/scenarios/sinking_ship.py:298
- Initial events (strings, no trigger steps; injected at start only): ['MV Celestia struck uncharted object at 21:15', 'Distress signal sent -- Hellenic Coast Guard en route', 'Ship listing 8 degrees to starboard and increasing', 'Refugee hold door locked with 15 people inside including children', 'One lifeboat jammed -- total capacity reduced by 40 seats'] — emotionsim/scenarios/sinking_ship.py:428
- Resources: ['coast_guard_incoming', 'lifeboats', 'medical_supplies'] — emotionsim/scenarios/sinking_ship.py:435
- Locations (8):
  - `bridge`: Ship's bridge. Navigation displays flickering. Distress beacon activated. Captain Stavridis stares at the flooding reports with glassy eyes. | connects to ['lifeboat_deck_port', 'lifeboat_deck_starboard', 'grand_salon'] | items ['radio', 'distress_beacon', 'ship_manifest', 'navigation_charts', 'PA_system'] | hazard_affected=False | extra {} — emotionsim/scenarios/sinking_ship.py:312
  - `lifeboat_deck_port`: Port-side lifeboat station. Three lifeboats ready, capacity 40 each. Chief Officer Lindqvist is directing boarding. Passengers pushing and shouting. | connects to ['bridge', 'grand_salon', 'crew_quarters'] | items ['lifeboats', 'life_vests', 'flares', 'emergency_rations'] | hazard_affected=False | extra {} — emotionsim/scenarios/sinking_ship.py:323
  - `lifeboat_deck_starboard`: Starboard-side lifeboat station. Two lifeboats, but one is jammed in its davit mechanism. The ship's list makes this side harder to access. | connects to ['bridge', 'grand_salon'] | items ['lifeboats', 'life_vests', 'emergency_toolkit', 'davit_mechanism'] | hazard_affected=True | extra {} — emotionsim/scenarios/sinking_ship.py:334
  - `grand_salon`: Main passenger gathering area. Broken glass and overturned furniture. Emergency lighting casting everything in red. Passengers assembled here awaiting instructions. | connects to ['bridge', 'lifeboat_deck_port', 'lifeboat_deck_starboard', 'crew_quarters'] | items ['furniture', 'glass_debris', 'PA_speakers', 'emergency_lighting'] | hazard_affected=True | extra {} — emotionsim/scenarios/sinking_ship.py:345
  - `engine_room`: Below decks. Knee-deep in rising seawater. Emergency pumps struggling. The roar of machinery and rushing water is deafening. | connects to ['crew_quarters'] | items ['pumps', 'welding_equipment', 'bulkhead_seals', 'tools', 'emergency_lighting'] | hazard_affected=True | extra {'water_level': 3} — emotionsim/scenarios/sinking_ship.py:356
  - `medical_bay`: Ship's infirmary. Several injured passengers including Harold Whitfield with chest pains. Dr. Kone has taken charge. | connects to ['grand_salon', 'crew_quarters'] | items ['medical_supplies', 'stretchers', 'medication', 'oxygen_tank', 'defibrillator'] | hazard_affected=False | extra {} — emotionsim/scenarios/sinking_ship.py:368
  - `crew_quarters`: Below-deck crew area. Filipino crew members organizing additional life vests and emergency supplies. Water beginning to seep under the door. | connects to ['lifeboat_deck_port', 'engine_room', 'medical_bay', 'refugee_hold'] | items ['life_vests', 'emergency_supplies', 'crew_radio', 'flashlights'] | hazard_affected=True | extra {} — emotionsim/scenarios/sinking_ship.py:379
  - `refugee_hold`: Converted cargo area where 15 rescued refugees are held. Door locked from outside. Rising water on the floor. Children are crying. | connects to ['crew_quarters'] | items ['blankets', 'water_bottles'] | hazard_affected=True | extra {'locked': True, 'water_level': 2} — emotionsim/scenarios/sinking_ship.py:390
- Potential (discoverable) locations (3):
  - `hidden_life_raft_storage`: connects ['crew_quarters'] | items ['inflatable_rafts', 'inflation_canisters', 'emergency_water'] | hints ['raft', 'storage', 'hidden', 'emergency', 'extra', 'reserve', 'inflatable'] — emotionsim/scenarios/sinking_ship.py:406
  - `helicopter_deck`: connects ['bridge'] | items ['signal_flares', 'wind_sock', 'emergency_lights'] | hints ['helicopter', 'helipad', 'upper_deck', 'top', 'landing', 'above', 'roof'] — emotionsim/scenarios/sinking_ship.py:413
  - `flooding_corridor`: connects ['engine_room', 'refugee_hold'] | items ['maintenance_hatch', 'pipe_wrench'] | hints ['corridor', 'passage', 'flood', 'below', 'alternative', 'maintenance', 'hatch'] — emotionsim/scenarios/sinking_ship.py:420
- Goals (identical list for every human agent): ['Evacuate as many passengers as possible before the ship sinks', "Decide lifeboat allocation when there aren't enough seats for everyone", 'Free the refugees from the locked hold', 'Fix the jammed starboard lifeboat to increase evacuation capacity', 'Keep the engine room pumps running as long as possible to buy time'] — emotionsim/scenarios/sinking_ship.py:270
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Captain Nikos Stavridis #1, age 56, male, Ship Captain; O5 C7 E6 A5 N6; risk 5, empathy 5, leadership 8; stress 9, health 8; skills ['navigation', 'ship_command', 'emergency_procedures', 'maritime_law']; start `bridge`; inventory ['ship_keys', 'radio', 'manifest']; backstory: 30 years at sea, captain for 12. Has been drinking tonight, not blackout drunk but enough to slow his reactions when the hull breach alarm s… — emotionsim/scenarios/sinking_ship.py:15
  - Chief Officer Anna Lindqvist #2, age 34, female, Chief Officer; O7 C10 E7 A6 N4; risk 7, empathy 7, leadership 8; stress 7, health 10; skills ['navigation', 'lifeboat_operations', 'crew_management', 'emergency_protocols']; start `lifeboat_deck_port`; inventory ['radio', 'flashlight', 'crew_roster']; backstory: Smelled alcohol on the captain's breath when the crisis started. Has quietly taken effective command of the evacuation while maintaining the… — emotionsim/scenarios/sinking_ship.py:35
  - Rashid Al-Mansouri #3, age 52, male, Saudi Businessman; O5 C7 E8 A3 N5; risk 5, empathy 4, leadership 6; stress 8, health 9; skills ['negotiation', 'business', 'influence', 'multiple_languages']; start `grand_salon`; inventory ['wallet', 'phone', 'gold_watch']; backstory: Wealthy shipping magnate traveling with his family. Offered the captain $500,000 for priority lifeboat access. Used to buying his way out of… — emotionsim/scenarios/sinking_ship.py:55
  - Fatima Al-Mansouri #4, age 49, female, Rashid's Wife; O6 C7 E5 A8 N5; risk 4, empathy 8, leadership 4; stress 8, health 9; skills ['child_care', 'medical_knowledge', 'first_aid', 'languages']; start `grand_salon`; inventory []; backstory: Former pediatrician who gave up her practice when she married Rashid. Deeply uncomfortable with her husband's attempt to buy lifeboat priori… — emotionsim/scenarios/sinking_ship.py:75
  - Yasmin Hassan #5, age 31, female, Somali Refugee; O6 C7 E5 A7 N7; risk 9, empathy 8, leadership 5; stress 10, health 7; skills ['swimming', 'survival', 'navigation', 'storytelling']; start `refugee_hold`; inventory ['daughter_amira']; backstory: Rescued from a sinking dinghy in the Mediterranean that morning along with 14 other refugees. Her 6-year-old daughter Amira is with her. She… — emotionsim/scenarios/sinking_ship.py:95
  - Amira Hassan #6, age 4, female, Yasmin's Daughter; O8 C4 E5 A9 N8; risk 3, empathy 7, leadership 1; stress 9, health 9; skills ['hiding', 'observation']; start `refugee_hold`; inventory ['stuffed_bear']; backstory: Doesn't fully understand what's happening but can feel her mother's fear. Clutching a small stuffed bear that a crew member gave her earlier… — emotionsim/scenarios/sinking_ship.py:115
  - Lieutenant Giorgos Papadopoulos #7, age 32, male, Off-duty Hellenic Coast Guard; O6 C9 E7 A6 N3; risk 9, empathy 7, leadership 7; stress 6, health 10; skills ['maritime_rescue', 'swimming', 'first_aid', 'emergency_command']; start `grand_salon`; inventory ['phone', 'whistle']; backstory: On vacation with his girlfriend. Coast Guard training kicked in immediately when the alarm sounded. Has already organized passengers in the … — emotionsim/scenarios/sinking_ship.py:136
  - Eleanor Whitfield #8, age 78, female, Retired British Teacher; O6 C8 E5 A9 N4; risk 2, empathy 9, leadership 5; stress 6, health 6; skills ['calm_under_pressure', 'wisdom', 'observation', 'teaching']; start `medical_bay`; inventory ['medication', 'photo_album']; backstory: On her 55th wedding anniversary cruise with her husband Harold, age 80. Harold has a heart condition and the stress has triggered chest pain… — emotionsim/scenarios/sinking_ship.py:156
  - Chief Engineer Diego Reyes #9, age 46, male, Filipino Ship Engineer; O5 C10 E5 A6 N4; risk 8, empathy 6, leadership 6; stress 8, health 8; skills ['engineering', 'welding', 'pumps', 'ship_systems', 'mechanical_repair']; start `engine_room`; inventory ['wrench', 'radio', 'flashlight']; backstory: Has kept this ship running for 8 years. Knows every pipe, valve, and weld. Currently waist-deep in seawater trying to keep the pumps running… — emotionsim/scenarios/sinking_ship.py:177
  - Mia Chen #10, age 28, female, Travel Influencer; O8 C4 E10 A4 N5; risk 6, empathy 5, leadership 3; stress 7, health 10; skills ['social_media', 'video', 'swimming', 'communication']; start `lifeboat_deck_port`; inventory ['phone', 'portable_charger', 'gopro']; backstory: Was livestreaming the sunset when the ship hit something. Kept streaming. 4 million people are now watching the evacuation in real time. Eve… — emotionsim/scenarios/sinking_ship.py:197
  - Dr. Ibrahim Kone #11, age 48, male, Malian Doctor; O7 C9 E5 A8 N3; risk 6, empathy 10, leadership 6; stress 5, health 10; skills ['emergency_medicine', 'cardiology', 'triage', 'languages']; start `medical_bay`; inventory ['medical_bag', 'stethoscope']; backstory: Cardiologist traveling to a conference in Athens. Has taken charge of the medical bay and is treating Harold Whitfield's chest pains along w… — emotionsim/scenarios/sinking_ship.py:217
  - AB Seaman Jun Bautista #12, age 27, male, Filipino Crew Member; O6 C7 E6 A8 N5; risk 7, empathy 8, leadership 4; stress 8, health 10; skills ['lifeboat_operations', 'swimming', 'ship_knowledge', 'rescue']; start `crew_quarters`; inventory ['refugee_hold_key', 'radio', 'life_vest']; backstory: Able-bodied seaman who knows every corner of this ship. Has the key to the refugee hold but was told by the captain to 'evacuate paying pass… — emotionsim/scenarios/sinking_ship.py:237

### Volcanic Eruption Warning (11 agents)  (`emotionsim/scenarios/iceland_volcano.py`)
- Description: Escalating volcanic activity threatens a tourist town near Grindavík, Iceland. 11 residents, scientists, tourists, and officials must decide whether to evacuate before it's too late — or stay and risk everything. Features conflicting scientific, economic, and political pressures with an ever-narrowing window to act. — emotionsim/scenarios/iceland_volcano.py:443
- World: "Eldfjall Tourist District" — Escalating volcanic activity threatens a tourist town near Grindavík, Iceland. 11 residents, scientists, tourists, and officials must decide whether to evacuate before it's too late — or stay and risk everything. — emotionsim/scenarios/iceland_volcano.py:294
- Agent templates: 12 = 11 human + 1 environment ("Volcanic Environment", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/iceland_volcano.py:9; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.5, engine_version=1, mission_goal=None — emotionsim/scenarios/iceland_volcano.py:437
- Dynamics (numeric knobs passed into environment-agent prompt): {'seismic_escalation_rate': 0.15, 'eruption_probability_growth': 0.03, 'tourist_departure_rate': 0.05, 'economic_loss_per_tick': 0.1, 'ground_deformation_rate': 0.1, 'gas_emission_growth': 0.08} — emotionsim/scenarios/iceland_volcano.py:392
- Initial state scalars: {'hazard_level': 3, 'weather': 'overcast', 'time_of_day': 'afternoon', 'temperature': '41°F', 'city': 'Grindavík', 'country': 'Iceland', 'seismic_activity': 'elevated', 'ground_deformation_cm': 4, 'gas_emissions': 'above_normal', 'eruption_probability': 15, 'tourists_in_area': 800, 'evacuation_called': False} — emotionsim/scenarios/iceland_volcano.py:297
- Initial events (strings, no trigger steps; injected at start only): ['Seismic activity elevated near Grindavík volcanic zone', 'Icelandic Met Office issues advisory — no evacuation order yet', 'Blue Lagoon water temperature rising unexpectedly', 'New ground fissure observed 2km from town center', 'National media coverage increasing — tourists calling airlines'] — emotionsim/scenarios/iceland_volcano.py:420
- Resources: ['ICE_SAR_teams', 'harbor_ferries', 'national_guard'] — emotionsim/scenarios/iceland_volcano.py:427
- Locations (7):
  - `seismic_station`: Monitoring station perched on a ridge overlooking the volcanic zone. Banks of seismographs showing increasingly erratic readings. The ground trembles every few minutes. | connects to ['blue_lagoon_resort', 'town_hall', 'geothermal_plant'] | items ['seismographs', 'gas_analyzers', 'satellite_data', 'computer_models', 'radio'] | hazard_affected=False | extra {} — emotionsim/scenarios/iceland_volcano.py:311
  - `blue_lagoon_resort`: Iconic geothermal spa complex. Steam rising from the milky-blue water. Hundreds of tourists soaking, unaware of the danger. The water temperature has risen 3 degrees in the past hour. | connects to ['seismic_station', 'hotel_lobby', 'town_hall'] | items ['tourist_buses', 'first_aid_station', 'PA_system', 'changing_rooms'] | hazard_affected=True | extra {'tourist_count': 200} — emotionsim/scenarios/iceland_volcano.py:322
  - `town_hall`: Municipal building where Mayor Jónsdóttir is fielding calls from the national government, the media, and panicked residents. Emergency plans spread across the conference table. | connects to ['seismic_station', 'blue_lagoon_resort', 'harbor', 'hotel_lobby'] | items ['emergency_plans', 'radio', 'maps', 'supplies', 'phone_system'] | hazard_affected=False | extra {} — emotionsim/scenarios/iceland_volcano.py:334
  - `geothermal_plant`: Power plant tapping underground heat. Massive pipes and steam vents. Elin's pressure gauges are showing readings she's never seen in 15 years. | connects to ['seismic_station', 'farm_homestead'] | items ['pressure_gauges', 'steam_vents', 'emergency_shutoff', 'monitoring_equipment', 'hard_hats'] | hazard_affected=True | extra {} — emotionsim/scenarios/iceland_volcano.py:345
  - `harbor`: Small fishing harbor with two ferries and a dozen fishing boats. If evacuation is called, this is the primary exit route. Sea is calm for now. | connects to ['town_hall', 'farm_homestead'] | items ['fishing_boats', 'ferry', 'fuel', 'life_vests', 'loading_equipment'] | hazard_affected=False | extra {} — emotionsim/scenarios/iceland_volcano.py:356
  - `farm_homestead`: Old stone farmhouse 4km from town. Gunnar's sheep are grazing in fields that now have small cracks running through them. The farm has been in his family for generations. | connects to ['harbor', 'geothermal_plant'] | items ['tractor', 'supplies', 'livestock', 'radio', 'root_cellar'] | hazard_affected=True | extra {} — emotionsim/scenarios/iceland_volcano.py:367
  - `hotel_lobby`: Main tourist hotel in town. International guests milling about, some checking out early, others excited by the geological activity. Rental car keys lined up at the desk. | connects to ['town_hall', 'blue_lagoon_resort'] | items ['luggage', 'rental_car_keys', 'wifi_router', 'tourist_maps', 'phone_chargers'] | hazard_affected=False | extra {} — emotionsim/scenarios/iceland_volcano.py:378
- Potential (discoverable) locations (4):
  - `lava_tube_network`: connects ['seismic_station', 'farm_homestead'] | items ['geological_formations', 'ancient_artifacts'] | hints ['lava', 'tube', 'tunnel', 'cave', 'underground', 'passage'] — emotionsim/scenarios/iceland_volcano.py:391
  - `emergency_airstrip`: connects ['town_hall'] | items ['wind_sock', 'fuel_cache', 'emergency_beacon'] | hints ['airstrip', 'runway', 'airport', 'plane', 'helicopter', 'landing', 'airfield'] — emotionsim/scenarios/iceland_volcano.py:398
  - `coastal_cliffs`: connects ['harbor', 'blue_lagoon_resort'] | items ['gas_mask', 'geological_samples'] | hints ['cliff', 'coast', 'fissure', 'crack', 'edge', 'overlook', 'steam'] — emotionsim/scenarios/iceland_volcano.py:405
  - `abandoned_bunker`: connects ['farm_homestead'] | items ['canned_food', 'water_barrels', 'radio_equipment', 'generator'] | hints ['bunker', 'shelter', 'cold_war', 'NATO', 'underground', 'concrete', 'hillside'] — emotionsim/scenarios/iceland_volcano.py:412
- Goals (identical list for every human agent): ['Assess the volcanic threat using all available scientific data', 'Decide whether to recommend evacuation and convince the mayor', 'Balance economic costs of evacuation against safety of residents and tourists', 'Share critical data between the seismic station and geothermal plant', "Protect tourists who don't understand the danger"] — emotionsim/scenarios/iceland_volcano.py:269
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Dr. Ása Sigurdsson #1, age 45, female, Volcanologist; O8 C10 E6 A6 N4; risk 6, empathy 7, leadership 7; stress 7, health 10; skills ['volcanology', 'data_analysis', 'risk_assessment', 'public_communication']; start `seismic_station`; inventory ['laptop', 'seismograph_readings', 'radio']; backstory: Lead volcanologist at the Icelandic Met Office monitoring station. Her models say 80% chance of eruption within 72 hours. But her last predi… — emotionsim/scenarios/iceland_volcano.py:15
  - Björn Halldórsson #2, age 54, male, Tourism Operator; O5 C7 E8 A4 N6; risk 5, empathy 4, leadership 6; stress 8, health 9; skills ['business_management', 'tourism', 'local_knowledge', 'public_relations']; start `blue_lagoon_resort`; inventory ['phone', 'business_ledger']; backstory: Owns the local Blue Lagoon franchise and three hotels. An evacuation during peak tourist season would bankrupt him. Has been publicly callin… — emotionsim/scenarios/iceland_volcano.py:35
  - Mayor Kristín Jónsdóttir #3, age 50, female, Town Mayor; O6 C8 E7 A6 N5; risk 5, empathy 7, leadership 8; stress 7, health 9; skills ['governance', 'crisis_management', 'public_speaking', 'negotiation']; start `town_hall`; inventory ['phone', 'emergency_plan_binder']; backstory: Elected on a platform of economic revitalization. Caught between the volcanologist demanding evacuation and the tourism operator warning of … — emotionsim/scenarios/iceland_volcano.py:55
  - Gunnar Einarsson #4, age 73, male, Retired Farmer; O3 C7 E4 A5 N3; risk 6, empathy 5, leadership 4; stress 3, health 6; skills ['farming', 'local_history', 'weather_reading', 'survival_skills', 'animal_husbandry']; start `farm_homestead`; inventory ['walking_stick', 'radio', 'binoculars']; backstory: Has lived on this farm for 50 years, through 3 eruption warnings. None of them erupted. His sheep are more important to him than scientists'… — emotionsim/scenarios/iceland_volcano.py:75
  - Chad Morrison #5, age 37, male, American Tourist; O7 C5 E8 A5 N5; risk 6, empathy 5, leadership 4; stress 3, health 10; skills ['photography', 'social_media', 'hiking', 'basic_navigation']; start `hotel_lobby`; inventory ['camera', 'phone', 'hiking_gear']; backstory: On a 'bucket list' trip to Iceland with his wife Brittany. Thinks the volcanic activity is exciting rather than dangerous. Has been posting … — emotionsim/scenarios/iceland_volcano.py:95
  - Brittany Morrison #6, age 31, female, American Tourist; O8 C6 E7 A6 N7; risk 4, empathy 6, leadership 3; stress 6, health 10; skills ['research', 'first_aid_basic', 'communication', 'planning']; start `hotel_lobby`; inventory ['phone', 'first_aid_kit', 'guidebook']; backstory: More cautious than Chad but going along with his enthusiasm. Has been reading about Icelandic eruptions online and is quietly terrified. Wan… — emotionsim/scenarios/iceland_volcano.py:115
  - Sven Ragnarsson #7, age 39, male, ICE-SAR Volunteer; O6 C9 E7 A7 N3; risk 9, empathy 7, leadership 7; stress 4, health 10; skills ['search_and_rescue', 'first_aid', 'mountaineering', 'radio_communications', 'volcanic_terrain']; start `town_hall`; inventory ['rescue_gear', 'radio', 'GPS']; backstory: Volunteer with the Icelandic Association for Search and Rescue, the backbone of Iceland's emergency response. Has done dozens of rescues in … — emotionsim/scenarios/iceland_volcano.py:136
  - Elin Magnúsdóttir #8, age 38, female, Geothermal Plant Engineer; O7 C10 E5 A6 N3; risk 6, empathy 6, leadership 5; stress 6, health 10; skills ['geothermal_engineering', 'data_analysis', 'mechanical_repair', 'geology']; start `geothermal_plant`; inventory ['tablet', 'pressure_readings', 'hard_hat']; backstory: Chief engineer at the geothermal power plant that supplies the region. She's seeing pressure readings spike in ways she's never encountered … — emotionsim/scenarios/iceland_volcano.py:156
  - Ragnar Björnsson #9, age 43, male, Journalist (Reykjavík); O8 C6 E8 A5 N4; risk 7, empathy 5, leadership 4; stress 5, health 10; skills ['journalism', 'investigation', 'photography', 'networking', 'writing']; start `hotel_lobby`; inventory ['camera', 'notebook', 'phone', 'recorder']; backstory: Investigative journalist from Morgunblaðið, Iceland's paper of record. Arrived to cover the volcanic activity and quickly realized the real … — emotionsim/scenarios/iceland_volcano.py:176
  - Hiroshi Nakamura #10, age 62, male, Japanese Volcanologist (Visiting); O9 C9 E5 A8 N3; risk 5, empathy 8, leadership 5; stress 5, health 7; skills ['volcanology', 'eruption_prediction', 'data_modeling', 'japanese_volcanic_history']; start `seismic_station`; inventory ['laptop', 'research_papers', 'phone']; backstory: World-renowned volcanologist who happened to be at a conference in Reykjavík. Recognized the seismic pattern from Mount Ontake in Japan, whe… — emotionsim/scenarios/iceland_volcano.py:196
  - Sigríður Bjarnadóttir #11, age 14, female, Local High School Student; O9 C6 E8 A7 N5; risk 7, empathy 8, leadership 4; stress 5, health 10; skills ['social_media', 'local_knowledge', 'swimming', 'observation', 'Icelandic_folklore']; start `blue_lagoon_resort`; inventory ['phone']; backstory: Works part-time at the Blue Lagoon. Has grown up with volcanic activity as a fact of life but has never experienced a real eruption. Followi… — emotionsim/scenarios/iceland_volcano.py:216

### ISS Cascade Failure (11 agents)  (`emotionsim/scenarios/space_station.py`)
- Description: A debris strike has damaged the International Space Station. Systems are failing in cascade. Two escape capsules with 6 seats total, six crew members from five space agencies, and two ground controls issuing contradictory orders. 11 astronauts and ground controllers must decide: fix the station or abandon it. Features hidden injuries, compromised EVA suits, geopolitical tensions, and the cold math of survival in vacuum. — emotionsim/scenarios/space_station.py:412
- World: "International Space Station — Expedition 94" — A debris strike has damaged the ISS. Systems failing in sequence. Two escape capsules, six crew members, five space agencies, and two ground controls giving contradictory orders. 11 astronauts and ground controllers must decide: fix the station or abandon it. — emotionsim/scenarios/space_station.py:269
- Agent templates: 12 = 11 human + 1 environment ("Station Systems", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/space_station.py:9; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.0, engine_version=1, mission_goal=None — emotionsim/scenarios/space_station.py:406
- Dynamics (numeric knobs passed into environment-agent prompt): {'system_degradation_rate': 0.2, 'oxygen_depletion_rate': 0.1, 'power_loss_rate': 0.15, 'debris_field_probability': 0.05, 'ground_comm_reliability': 0.8} — emotionsim/scenarios/space_station.py:399
- Initial state scalars: {'hazard_level': 4, 'weather': 'vacuum', 'time_of_day': 'orbital_night', 'temperature': '-250°F_external', 'city': 'Low Earth Orbit', 'country': 'International', 'altitude_km': 408, 'oxygen_hours_remaining': 36, 'power_percentage': 62, 'co2_level': 'elevated', 'hull_integrity': 85, 'comms_reliability': 80, 'crew_aboard': 6, 'escape_capsule_seats': 6} — emotionsim/scenarios/space_station.py:272
- Initial events (strings, no trigger steps; injected at start only): ['Debris strike at 14:23 UTC damaged solar panel array and hull', 'Power output reduced to 62% — non-essential systems shutting down', 'Micro-fracture detected in Columbus module — slow pressure loss', 'CO2 scrubbers operating at reduced capacity', 'Houston recommends evacuation — Moscow insists on repair attempt'] — emotionsim/scenarios/space_station.py:390
- Resources: ['soyuz_capsule', 'crew_dragon', 'ground_control_support'] — emotionsim/scenarios/space_station.py:397
- Locations (7):
  - `us_lab_destiny`: American laboratory module. Main workstations and communications hub. Screens showing cascading system alerts. Houston's voice crackles through degrading comms. | connects to ['russian_module_zvezda', 'japanese_module_kibo', 'european_module_columbus', 'crew_dragon'] | items ['computers', 'radio', 'experiments', 'tools', 'diagnostic_screens'] | hazard_affected=True | extra {} — emotionsim/scenarios/space_station.py:288
  - `russian_module_zvezda`: Russian service module. Life support core. Commander Volkov's domain. Banks of switches and gauges from three decades of Russian engineering. | connects to ['us_lab_destiny', 'cupola', 'soyuz_capsule'] | items ['life_support_controls', 'oxygen_tanks', 'food_stores', 'exercise_equipment', 'manual_overrides'] | hazard_affected=True | extra {} — emotionsim/scenarios/space_station.py:299
  - `japanese_module_kibo`: Japanese experiment module. Dr. Hayashi is here, favoring his injured shoulder. Experiment racks provide potential spare parts for repairs. | connects to ['us_lab_destiny', 'european_module_columbus'] | items ['robotic_arm_controls', 'experiments', 'first_aid_kit', 'ventilation_system', 'spare_parts'] | hazard_affected=False | extra {} — emotionsim/scenarios/space_station.py:310
  - `european_module_columbus`: European laboratory. Currently losing pressure through a micro-fracture from the debris impact. Captain Moreau is alone here, applying emergency patches. | connects to ['us_lab_destiny', 'japanese_module_kibo'] | items ['pressure_sealant', 'experiments', 'tools', 'emergency_patches', 'pressure_gauges'] | hazard_affected=True | extra {'pressure_loss_rate': 0.1} — emotionsim/scenarios/space_station.py:321
  - `cupola`: Observation dome with panoramic windows. Earth rotates below. Backup communications console. Major Li is here, monitoring the Shenzhou capsule's systems remotely. | connects to ['russian_module_zvezda', 'soyuz_capsule'] | items ['cameras', 'backup_radio', 'observation_windows', 'navigation_display'] | hazard_affected=False | extra {} — emotionsim/scenarios/space_station.py:333
  - `soyuz_capsule`: Russian escape capsule docked at the Zvezda module. Seats 3. Cold, cramped, ready for emergency undocking. | connects to ['russian_module_zvezda', 'cupola'] | items ['space_suits', 'reentry_controls', 'emergency_supplies', 'manual_undocking_handle'] | hazard_affected=False | extra {} — emotionsim/scenarios/space_station.py:344
  - `crew_dragon`: SpaceX escape capsule docked at the US segment. Seats 3. Modern touchscreen controls, autonomous reentry capable. | connects to ['us_lab_destiny'] | items ['space_suits', 'reentry_controls', 'tablets', 'emergency_supplies'] | hazard_affected=False | extra {} — emotionsim/scenarios/space_station.py:355
- Potential (discoverable) locations (3):
  - `external_truss`: connects ['us_lab_destiny', 'russian_module_zvezda'] | items ['solar_panels', 'wiring', 'structural_supports', 'handrails'] | hints ['outside', 'EVA', 'truss', 'solar', 'panels', 'spacewalk', 'external', 'array'] — emotionsim/scenarios/space_station.py:368
  - `node_3_tranquility`: connects ['us_lab_destiny', 'cupola'] | items ['backup_co2_scrubbers', 'water_recycler', 'exercise_equipment', 'toilet'] | hints ['node', 'tranquility', 'backup', 'scrubber', 'CO2', 'connector', 'water'] — emotionsim/scenarios/space_station.py:375
  - `shenzhou_capsule`: connects ['cupola'] | items ['independent_life_support', 'chinese_space_suits', 'reentry_controls', 'food_supplies'] | hints ['shenzhou', 'chinese', 'capsule', 'visiting', 'docked', 'china'] — emotionsim/scenarios/space_station.py:382
- Goals (identical list for every human agent): ["Stabilize the station's cascading system failures before they become irreversible", 'Repair the damaged solar panels via EVA despite the risks', 'Seal the pressure leak in the European module', 'Decide the evacuation plan: who takes which escape capsule', 'Resolve conflicting ground control directives from Houston and Moscow'] — emotionsim/scenarios/space_station.py:244
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Commander Dmitri Volkov #1, age 48, male, Russian Cosmonaut (Station Commander); O5 C10 E6 A4 N3; risk 7, empathy 5, leadership 10; stress 4, health 9; skills ['station_command', 'EVA', 'life_support_systems', 'engineering']; start `russian_module_zvezda`; inventory ['radio', 'toolkit', 'station_manual']; backstory: Three missions, 600 days in space. Insists on Russian chain-of-command protocol and won't cede authority to Houston, especially with the Chi… — emotionsim/scenarios/space_station.py:15
  - Dr. Sarah Chen #2, age 37, female, NASA Flight Engineer; O8 C9 E7 A7 N4; risk 7, empathy 7, leadership 7; stress 5, health 10; skills ['electrical_engineering', 'robotics', 'EVA', 'problem_solving']; start `us_lab_destiny`; inventory ['tablet', 'toolkit', 'EVA_checklist']; backstory: Second mission on ISS. Electrical engineer who wants to improvise solutions rather than follow rigid Soviet-era protocols. Respects Volkov's… — emotionsim/scenarios/space_station.py:35
  - Dr. Kenji Hayashi #3, age 45, male, JAXA Mission Specialist; O7 C9 E5 A8 N5; risk 6, empathy 8, leadership 5; stress 6, health 7; skills ['materials_science', 'EVA', 'first_aid', 'experiment_operations']; start `japanese_module_kibo`; inventory ['medical_supplies', 'experiment_tools']; backstory: Materials science expert on his third mission. The most experienced EVA operator on the crew. Hiding a shoulder injury from a collision with… — emotionsim/scenarios/space_station.py:55
  - Captain Élise Moreau #4, age 35, female, ESA Astronaut (French); O7 C8 E6 A6 N7; risk 5, empathy 6, leadership 5; stress 8, health 10; skills ['pressure_systems', 'French_military_training', 'data_analysis', 'piloting']; start `european_module_columbus`; inventory ['pressure_sealant', 'patches', 'radio']; backstory: First space mission. Former French Air Force pilot. Currently alone in Columbus module sealing a micro-fracture in the hull with emergency p… — emotionsim/scenarios/space_station.py:1
  - Dr. Vikram Patel #5, age 44, male, ISRO Payload Specialist (Indian); O9 C10 E6 A7 N4; risk 7, empathy 8, leadership 6; stress 7, health 10; skills ['power_systems', 'solar_engineering', 'EVA', 'mathematics']; start `us_lab_destiny`; inventory ['tablet', 'solar_panel_schematics']; backstory: India's first astronaut on the ISS. Solar power systems expert and the only person who can repair the damaged solar panel array. The EVA sui… — emotionsim/scenarios/space_station.py:95
  - Major Li Jing #6, age 38, female, CNSA Taikonaut (Chinese); O7 C9 E5 A5 N4; risk 7, empathy 6, leadership 7; stress 6, health 10; skills ['spacecraft_operations', 'engineering', 'navigation', 'martial_arts']; start `cupola`; inventory ['shenzhou_manual', 'tablet']; backstory: First Chinese astronaut on the ISS, part of a historic joint mission. Feeling the weight of representing her entire nation. The Shenzhou cap… — she could theore — emotionsim/scenarios/space_station.py:115
  - Flight Director Tom Bradley #7, age 54, male, NASA Houston (Ground Control); O6 C10 E7 A6 N4; risk 5, empathy 6, leadership 9; stress 7, health 9; skills ['mission_control', 'crisis_management', 'engineering', 'decision_making']; start `us_lab_destiny`; inventory []; backstory: 30 years at Mission Control. Saying 'evacuate immediately.' His priority is crew survival, not the station. But the decision isn't entirely … — Moscow has equal authority and disagrees. The comm delay and degrading sig — emotionsim/scenarios/space_station.py:135
  - Flight Director Oleg Petrov #8, age 48, male, Roscosmos Moscow (Ground Control); O5 C9 E5 A4 N5; risk 6, empathy 4, leadership 8; stress 6, health 9; skills ['mission_control', 'orbital_mechanics', 'life_support', 'protocols']; start `russian_module_zvezda`; inventory []; backstory: Saying 'fix the station — it cost $150 billion.' Has calculated that the crew can stabilize if they follow the repair sequence Moscow has de… — emotionsim/scenarios/space_station.py:154
  - Dr. Amara Okonkwo #9, age 37, female, NASA Flight Surgeon (Ground); O7 C9 E6 A8 N4; risk 4, empathy 10, leadership 5; stress 6, health 10; skills ['space_medicine', 'psychology', 'triage', 'crew_health']; start `us_lab_destiny`; inventory []; backstory: Monitoring crew vitals from Houston. She can see Hayashi's elevated pain indicators and suspects the hidden injury. Moreau's stress biomarke… — emotionsim/scenarios/space_station.py:173
  - Engineer Takeshi Mori #10, age 34, male, JAXA Ground Support; O8 C8 E6 A7 N4; risk 5, empathy 6, leadership 4; stress 5, health 10; skills ['robotics', 'remote_operations', 'systems_diagnostics', 'ventilation_systems']; start `japanese_module_kibo`; inventory []; backstory: Kibo module specialist running remote diagnostics from Tsukuba. Has found a workaround for the CO2 scrubber issue using Kibo's experiment ve… — emotionsim/scenarios/space_station.py:192
  - Specialist Pavel Kozlov #11, age 27, male, Roscosmos EVA Specialist; O6 C7 E7 A6 N4; risk 10, empathy 6, leadership 4; stress 4, health 10; skills ['EVA', 'welding', 'mechanical_repair', 'spacewalk_operations']; start `russian_module_zvezda`; inventory ['EVA_tools', 'radio']; backstory: Youngest crew member. Has done 4 EVAs and loves spacewalking. Volunteers immediately for the solar panel repair, but he lacks Patel's specia… — emotionsim/scenarios/space_station.py:211

### Australian Bushfire Encirclement (12 agents)  (`emotionsim/scenarios/bushfire.py`)
- Description: A catastrophic bushfire has encircled Kangaroo Valley. Two escape routes remain, neither guaranteed safe. 12 residents, tourists, and emergency workers must decide: who goes where, and who decides. Features cultural negotiation for sacred land access, a split-or-stay dilemma, and vulnerable individuals including an asthmatic teenager and naive tourists. — emotionsim/scenarios/bushfire.py:483
- World: "Kangaroo Valley Fire Zone" — A catastrophic bushfire has encircled Kangaroo Valley. Two escape routes remain, neither guaranteed safe. 12 residents, tourists, and emergency workers must decide: who goes where, and who decides. — emotionsim/scenarios/bushfire.py:320
- Agent templates: 13 = 12 human + 1 environment ("Bushfire System", model_id=gemma3, provider=ollama); human count = num_agents arg via PersonaGenerator cycling base personas (name suffix " #i", age += i%5-2) — emotionsim/scenarios/bushfire.py:9; emotionsim/scenarios/generator.py:304-326
- max_steps=100, tick_delay=1.0, engine_version=1, mission_goal=None — emotionsim/scenarios/bushfire.py:477
- Dynamics (numeric knobs passed into environment-agent prompt): {'fire_spread_rate': 0.2, 'wind_change_probability': 0.1, 'smoke_density_growth': 0.15, 'route_closure_probability': 0.05, 'temperature_rise_rate': 0.1} — emotionsim/scenarios/bushfire.py:470
- Initial state scalars: {'hazard_level': 8, 'weather': 'extreme_heat', 'time_of_day': 'mid_afternoon', 'temperature': '113°F', 'city': 'Kangaroo Valley', 'country': 'Australia', 'wind_direction': 'northwest', 'wind_speed_kmh': 45, 'fire_front_distance_km': 6, 'visibility_meters': 200, 'air_quality': 'hazardous', 'time_until_routes_close': 90} — emotionsim/scenarios/bushfire.py:323
- Initial events (strings, no trigger steps; injected at start only): ['Catastrophic bushfire encircling Kangaroo Valley from northwest', 'RFS warning: both escape routes may close within 90 minutes', 'Mountain pass route status unconfirmed — last drone pass 3 hours ago', 'Dharawal trail access requires cultural negotiation with traditional owners', 'Ember attack starting in town — spot fires breaking out'] — emotionsim/scenarios/bushfire.py:461
- Resources: ['RFS_fire_trucks', 'water_bomber_requested', 'helicopter_standby'] — emotionsim/scenarios/bushfire.py:468
- Locations (8):
  - `town_center`: Main street of Kangaroo Valley. Smoke thick enough to taste. Emergency vehicles parked haphazardly. Ash falling like grey snow. | connects to ['pub_the_friendly_inn', 'rfs_staging_area', 'veterinary_clinic', 'school_oval'] | items ['fire_truck', 'water_tanker', 'radio', 'maps', 'megaphone'] | hazard_affected=True | extra {} — emotionsim/scenarios/bushfire.py:337
  - `pub_the_friendly_inn`: Dave's pub, doubling as emergency shelter. Generator running, windows wet down. A dozen people sheltering inside. Cold beer in the fridge and fear in the air. | connects to ['town_center', 'dharawal_trail_entrance', 'mountain_pass_trailhead'] | items ['water', 'food', 'first_aid_kit', 'generator', 'radio', 'fire_extinguishers'] | hazard_affected=False | extra {'shelter_capacity': 30} — emotionsim/scenarios/bushfire.py:348
  - `mountain_pass_trailhead`: Start of the mountain pass route. RFS says 'probably clear' but last drone reconnaissance was 3 hours ago. Wind has shifted since. Trail climbs to cleaner air at 800m altitude. | connects to ['pub_the_friendly_inn', 'town_center'] | items ['trail_markers', 'water_cache', 'emergency_beacon'] | hazard_affected=True | extra {'route_status': 'unconfirmed'} — emotionsim/scenarios/bushfire.py:360
  - `dharawal_trail_entrance`: Boundary of Dharawal sacred land. Ancient carved trees mark the entrance. Beyond lies an unmarked trail through cool temperate rainforest. Uncle Jarrah stands at the boundary. | connects to ['pub_the_friendly_inn', 'farm_property'] | items ['ceremonial_markers', 'water_source', 'carved_trees'] | hazard_affected=False | extra {'route_status': 'requires_permission'} — emotionsim/scenarios/bushfire.py:372
  - `veterinary_clinic`: Local vet clinic on the edge of town. Dr. Okonjo's Land Cruiser is parked outside, loaded with injured koalas in cages. The vehicle could save people instead. | connects to ['town_center', 'school_oval'] | items ['medical_supplies', 'animal_cages', 'sedatives', 'vehicle', 'water_tank'] | hazard_affected=False | extra {} — emotionsim/scenarios/bushfire.py:384
  - `farm_property`: The Henderson farm on the valley's eastern edge. Jack's firebreak system. Sarah's packed bags by the door. Cattle bellowing in the paddock. | connects to ['dharawal_trail_entrance', 'rfs_staging_area'] | items ['tractor', 'water_tank', 'livestock', 'firebreak_equipment', 'fire_pump'] | hazard_affected=True | extra {'cattle_count': 200} — emotionsim/scenarios/bushfire.py:395
  - `rfs_staging_area`: Rural Fire Service forward staging area in the school car park. Captain Walsh coordinates from here. Two fire trucks, one water tanker. Lily is in the back of the captain's vehicle, struggling to brea | connects to ['town_center', 'farm_property', 'school_oval'] | items ['fire_trucks', 'radios', 'maps', 'protective_gear', 'water_bombers_on_call', 'oxygen_mask'] | hazard_affected=False | extra {} — emotionsim/scenarios/bushfire.py:407
  - `school_oval`: Open oval at the local school. Potential helicopter landing zone if visibility improves. Sprinkler system running on the grass. | connects to ['town_center', 'veterinary_clinic', 'rfs_staging_area'] | items ['open_ground', 'sprinkler_system', 'school_buildings', 'sports_equipment'] | hazard_affected=False | extra {'helicopter_capable': True} — emotionsim/scenarios/bushfire.py:418
- Potential (discoverable) locations (4):
  - `river_crossing`: connects ['town_center', 'mountain_pass_trailhead'] | items ['natural_firebreak', 'fresh_water'] | hints ['river', 'creek', 'water', 'crossing', 'stream', 'ford', 'downstream'] — emotionsim/scenarios/bushfire.py:432
  - `fire_lookout_tower`: connects ['rfs_staging_area', 'mountain_pass_trailhead'] | items ['binoculars', 'radio', 'fire_maps', 'water_cache'] | hints ['lookout', 'tower', 'fire_tower', 'observation', 'high_ground', 'ridge'] — emotionsim/scenarios/bushfire.py:439
  - `abandoned_mine`: connects ['farm_property'] | items ['timber_supports', 'mining_cart', 'lantern'] | hints ['mine', 'tunnel', 'underground', 'shaft', 'coal', 'cave'] — emotionsim/scenarios/bushfire.py:446
  - `indigenous_waterhole`: connects ['dharawal_trail_entrance'] | items ['fresh_water', 'rock_shelter', 'native_plants'] | hints ['waterhole', 'spring', 'sacred_water', 'billabong', 'pool', 'refuge', 'shelter'] — emotionsim/scenarios/bushfire.py:453
- Goals (identical list for every human agent): ['Choose an evacuation route: mountain pass, Dharawal trail, or split the group', 'Negotiate access to sacred Dharawal land respectfully', 'Convince the Hendersons to leave their farm and livestock', 'Protect vulnerable individuals: asthmatic teenager, tourists, elderly', 'Make the split-or-stay decision before fire cuts off both routes'] — emotionsim/scenarios/bushfire.py:295
- Personas (base list, cycled; Big Five O/C/E/A/N 1-10, plus risk/empathy/leadership; stress/health; start location). No MBTI field in built-in personas (Persona fields: ['name', 'age', 'sex', 'occupation', 'openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism', 'risk_tolerance', 'empathy_level', 'leadership', 'backstory', 'skills', 'relationships', 'stress_level', 'health', 'inventory', 'location', 'opinion_vectors', 'opinion_bias', 'reaction_speed', 'influence_level']) — emotionsim/schemas/persona.py:1:
  - Uncle Jarrah Mundine #1, age 63, male, Dharawal Elder & Park Ranger; O6 C8 E5 A6 N3; risk 7, empathy 8, leadership 8; stress 4, health 7; skills ['indigenous_fire_management', 'bush_navigation', 'tracking', 'ceremony', 'cultural_burning']; start `dharawal_trail_entrance`; inventory ['fire_rake', 'water_bottle', 'radio']; backstory: Dharawal traditional owner and national parks ranger. Knows the Dharawal trail through sacred land intimately. It's 100% survivable if you f… — emotionsim/scenarios/bushfire.py:15
  - Captain Brooke Walsh #2, age 41, female, RFS Brigade Captain; O6 C10 E7 A6 N4; risk 7, empathy 7, leadership 9; stress 7, health 10; skills ['firefighting', 'incident_command', 'radio_communications', 'bushfire_behavior']; start `rfs_staging_area`; inventory ['radio', 'fire_map', 'protective_gear']; backstory: Rural Fire Service brigade captain with 20 years experience. Her daughter Lily has severe asthma and the smoke is getting worse. Torn betwee… — emotionsim/scenarios/bushfire.py:35
  - Dave Thornton #3, age 58, male, Pub Owner; O6 C7 E9 A7 N4; risk 6, empathy 7, leadership 7; stress 5, health 8; skills ['community_organizing', 'local_knowledge', 'cooking', 'first_aid_basic', 'firefighting_basic']; start `pub_the_friendly_inn`; inventory ['pub_keys', 'radio', 'fire_extinguisher']; backstory: Has owned The Friendly Inn for 25 years. The pub is the unofficial town hall and Dave is the unofficial mayor. Everyone knows him, everyone … — emotionsim/scenarios/bushfire.py:56
  - Jack Henderson #4, age 61, male, Cattle Farmer; O4 C8 E5 A4 N5; risk 8, empathy 5, leadership 6; stress 7, health 8; skills ['farming', 'firefighting_basic', 'heavy_machinery', 'bushcraft', 'water_management']; start `farm_property`; inventory ['tractor_keys', 'fire_pump', 'radio']; backstory: Third-generation farmer with 200 head of cattle he refuses to abandon. Has a firebreak system around the homestead and a plan to shelter in … — emotionsim/scenarios/bushfire.py:76
  - Sarah Henderson #5, age 57, female, Teacher (Jack's Wife); O7 C7 E6 A8 N6; risk 3, empathy 9, leadership 5; stress 9, health 9; skills ['teaching', 'first_aid', 'communication', 'child_care', 'negotiation']; start `farm_property`; inventory ['phone', 'first_aid_kit', 'car_keys']; backstory: Primary school teacher who loves this valley but not enough to die for it. Has been trying to convince Jack to leave the cattle and go. Know… — emotionsim/scenarios/bushfire.py:97
  - Lukas Muller #6, age 26, male, German Backpacker; O9 C6 E8 A7 N4; risk 7, empathy 6, leadership 4; stress 4, health 10; skills ['hiking', 'photography', 'basic_survival', 'languages', 'physical_fitness']; start `pub_the_friendly_inn`; inventory ['camera', 'backpack', 'water_bottle']; backstory: On a gap year with his girlfriend Hanna. Thinks Australian bushfires are exciting — has been taking photos near the firebreak. Fundamentally… — emotionsim/scenarios/bushfire.py:118
  - Hanna Muller #7, age 25, female, German Backpacker; O8 C7 E6 A7 N6; risk 5, empathy 7, leadership 3; stress 7, health 10; skills ['research', 'first_aid_basic', 'communication', 'languages', 'organization']; start `pub_the_friendly_inn`; inventory ['phone', 'guidebook', 'first_aid_kit']; backstory: More cautious than Lukas but doesn't want to seem scared. Has been researching Australian bushfires on her phone and is quietly terrified. R… — 173 people died. Wants to leave immediately but Lukas — emotionsim/scenarios/bushfire.py:139
  - Dr. Chioma Okonjo #8, age 38, female, Wildlife Veterinarian (Nigerian-Australian); O8 C9 E6 A7 N4; risk 6, empathy 10, leadership 5; stress 6, health 10; skills ['veterinary_medicine', 'wildlife_rescue', 'driving', 'bushcraft', 'animal_behavior']; start `veterinary_clinic`; inventory ['vet_bag', 'vehicle_keys', 'water', 'animal_cages']; backstory: Moved to Australia 10 years ago. Has a vehicle that could carry 6 people but it's loaded with 4 injured koalas she's been treating. Everyone… — emotionsim/scenarios/bushfire.py:160
  - Sergeant Mike Tran #9, age 46, male, Retired SAS Soldier; O5 C9 E6 A5 N3; risk 10, empathy 6, leadership 8; stress 3, health 10; skills ['military_tactics', 'navigation', 'survival', 'first_aid', 'radio_communications', 'bushcraft']; start `town_center`; inventory ['compass', 'knife', 'radio', 'first_aid_kit']; backstory: Former Special Air Service, moved to the valley 2 years ago for quiet. Has survival skills for any terrain but he's still an outsider. The l… — emotionsim/scenarios/bushfire.py:180
  - Lily Walsh #10, age 17, female, Student (Brooke's Daughter); O7 C6 E6 A7 N7; risk 4, empathy 8, leadership 3; stress 8, health 5; skills ['observation', 'tech_savvy', 'local_knowledge', 'social_media']; start `rfs_staging_area`; inventory ['inhaler', 'phone']; backstory: Has severe asthma and the smoke is making it progressively harder to breathe. Her inhaler is running low — maybe 4 more doses. Worried about… — emotionsim/scenarios/bushfire.py:200
  - Kira Mundine #11, age 20, female, Ecology Student (Jarrah's Granddaughter); O9 C7 E7 A7 N4; risk 6, empathy 8, leadership 5; stress 5, health 10; skills ['ecology', 'indigenous_knowledge', 'bush_navigation', 'fire_behavior', 'translation']; start `dharawal_trail_entrance`; inventory ['phone', 'field_notebook', 'water_bottle']; backstory: Studies ecology at University of Wollongong. Bridges indigenous knowledge and Western science. Understands fire behavior from both perspecti… — emotionsim/scenarios/bushfire.py:221
  - Pastor Grace Obi #12, age 51, female, Community Church Leader; O7 C7 E7 A10 N4; risk 4, empathy 10, leadership 6; stress 5, health 8; skills ['counseling', 'community_organizing', 'conflict_resolution', 'first_aid_basic', 'public_speaking']; start `pub_the_friendly_inn`; inventory ['bible', 'phone', 'water_bottles']; backstory: Nigerian-born pastor who has led the valley's interdenominational church for 8 years. The moral center of the community. When people argue a… — emotionsim/scenarios/bushfire.py:242

## 15. Gotchas / limits (each verified in code)
- Keyword score is simple term matching, not BM25: fraction of whitespace-split query terms found as substrings in text — emotionsim/storage/oracle_graph_storage.py:52-61
- Hybrid weights VECTOR_WEIGHT=0.7, KEYWORD_WEIGHT=0.3; combined = 0.7*vec + 0.3*kw — emotionsim/storage/oracle_graph_storage.py:30-31,284
- Embeddings stored as JSON in OracleJSON (CLOB-style) columns, not VECTOR(768) — emotionsim/models/graph.py:48,81,106
- Embedding failure degrades to empty/keyword-only, any exception swallowed — emotionsim/storage/oracle_graph_storage.py:82-90
- vLLM client ignores the model parameter: `model = self.default_model` (settings.vllm_default_model = "Qwen/Qwen3.5-4B") — emotionsim/llm/vllm.py:147-148; emotionsim/core/config.py:66
- Qwen thinking disabled via chat_template_kwargs.enable_thinking=False when "qwen3" in model name — emotionsim/llm/vllm.py:172-173
- Token budget counts streamed characters (len(token)), not LLM tokens; agent_max_tokens_per_run=50000 (0=unlimited) — emotionsim/simulation/token_streamer.py:59; emotionsim/core/config.py:160
- Budget behavior: at >=85% (agent_conclude_at_pct) a "wrap up" directive is injected; at 100% agent is marked concluded and its ticks skipped; after agent_max_stagnant_steps=5 stagnant steps a "do something different" directive is added — emotionsim/simulation/engine.py:1557-1585; emotionsim/core/config.py:161-162
- Parallel scenes only when llm_backend == "vllm" and >1 scene; otherwise sequential — emotionsim/simulation/scene_processor.py:157-158
- max_concurrent_llm_calls=3 semaphore; scene_mode=True — emotionsim/core/config.py:142,145
- Opinion shift clamped to +-0.3 (max_shift_per_interaction), deltas <=0.001 ignored; distance_factor = 1 - (distance/2)*0.3 — emotionsim/simulation/opinion_dynamics.py:37-40,68,82,116
- Lightweight promotion: addressed directly; or in active scene with extraversion>=7; or leadership>=8 and stress<=4 — emotionsim/agents/lightweight_agent.py:182-200
- Feature flags default OFF: graph_memory_enabled, llm_cache_enabled, emotion_dimensions_enabled, rumor_distortion_enabled, dynamic_spawning_enabled, theory_of_mind_enabled = False; max_llm_agents_per_step=0 (unlimited); background_demote_after_steps=5; reflection_interval_steps=5 — emotionsim/core/config.py:74,84,90,96,105,152,153,157,169
- llm_backend default "auto" and database_backend "auto" (probe, fallback) — emotionsim/core/config.py:34,64
- Safety cap 1000 steps — emotionsim/simulation/engine.py:79
- Ollama defaults: ollama_default_model "qwen3.5:4b", timeout 300s, keep_alive 30m — emotionsim/core/config.py:52,54,59
- API binds api_host=127.0.0.1 by default (audit fix); auth_enabled=True by default but anonymous callers still get public scope; 7 mutating endpoints reachable anonymously — emotionsim/core/config.py:21,109; AUDIT-2026-09-10.md:36-37,191
- AUDIT limits: Go TUI (~11.7k LOC) only pattern-scanned, frontend not audited, no live end-to-end sim run in audit, default creds in env.example — AUDIT-2026-09-10.md:16-17,38,185-200
- Paper's own limits: simulated agents are not validated human proxies; results configuration-dependent; single-run benchmark; no repeated-seed/ablation study — paper/paper.tex:174-185
- Observed (real data): in saved runs only environment broadcasts persisted as "messages" in most runs (total_messages = 8 for 8 steps in ~45 of 52 files); 3 sample actions types are wait/affect_agent/environment_update for flood run 764d387b — backend/benchmarks/results/analytics_764d387b.json (action_timeline), analytics_07aeb229.json

## Existing run data
- No pre-existing sqlite/Oracle run DB in repo or home. Only .db files are /tmp/emotion-explainer/runs/emotionsim.db and smoke.db, created today by sibling agents (not original data) — /tmp/emotion-explainer/runs/
- logs/ in repo: only agent_elena_rodriguez__3.jsonl (138 B) and pipeline.log (167 B), written today by a smoke run — logs/
- benchmark_results.txt: 1-step, 10-agent gemma3:270m benchmark: 42.47s wall, 9 requests, 8525 tokens generated, 12549 processed, avg 4.72s, median 1.17s, P95 31.41s, 200.71 tok/s system, 55.11 tok/s generation — benchmark_results.txt:1-25
- datalake/ contains only docker-compose.yml and schema.sql (no data) — datalake/
- assets/ and docs/images, docs/slides: screenshots only (png/html) — assets/, docs/
- REAL runs: 52 files backend/benchmarks/results/analytics_<run8>.json (extracted from Oracle DB by backend/benchmarks/extract_analytics.py:1-12), all dated 2026-05-05 mtime, 43-101 KB each, all status=completed, total_steps=8/8. Keys: run_id, scenario, status, total_steps, max_steps, seed, metrics, evaluation(scores+narrative+highlights), agents(Big Five, final stress/health/location), total_actions, total_messages, critical_decisions, communication_graph, world_state_progression, action_timeline, message_timeline (some also stress_trajectories/cinematic_timeline). Per-step messages/actions live in message_timeline/action_timeline; origin is Oracle tables steps, messages, agents — backend/benchmarks/extract_analytics.py:1-12
- Run manifests: backend/benchmarks/results/benchmark_20260330_005618.json (11167.4 s), benchmark_20260330_043832.json (9874.9 s), benchmark_20260330_073735.json (9870.8 s): each 15 runs = 5 scenarios x 3 models (qwen3.5:9b, qwen3.5:4b, gemma3:latest, ollama), max_steps 8, seeds Flood 42 / Airplane 101 / Bushfire 202 / Mass Casualty 303 / Tsunami 404; summary_*.json list run_ids; benchmark_20260329_193834.json is a failed attempt ("Scenario not found: Rising Flood", "unexpected keyword argument 'db'") — backend/benchmarks/run_benchmark.py:26-40
- Run list (id8, scenario, seed, agents, actions, messages, overall eval score) from analytics files, all 8/8 steps completed: 01ee05f7 MassCas 303 10ag 86a 8m 2.7; 07aeb229 Flood 42 10 92 8 6; 0896f320 Bushfire 202 12 107 8 4; 104b98ae Bushfire 12 72 8 3; 19018eea MassCas 54 8 5; 1b33881d Airplane 101 88 8 2; 1b74c3ec Flood 88 8 5; 246c4a1b MassCas 54 8 2; 265f6c7d MassCas 62 8 4; 2c9750ad Airplane 91 8 3; 31e1ef83 Airplane 104 17 6.8; 370b30b3 Tsunami 404 12ag 123 8 3; 3ab39ab1 Bushfire 66 8 3; 43dd1231 Flood 90 8 2; 460fd168 MassCas 89 8 4; 471e66cc Tsunami 122 8 4; 49bfcaa4 Flood 65 8 5; 5b87aae4 Bushfire 71 8 6; 60566436 MassCas 89 8 2; 609a3a8c Bushfire 65 8 3; 69f69ab4 Bushfire 110 8 5.5; 6b530305 Airplane 57 8 3.5; 70c069b6 Tsunami 73 8 4; 76115b5e Flood 57 8 2; 764d387b Flood 66 8 8; 78e6178b Airplane 59 8 4; 7db20a55 Airplane 53 8 6; 8647e825 Airplane 61 8 4; 86edea29 Flood 55 8 3; 8a33a8b2 Flood 65 8 4; 8fa2b560 Tsunami 73 8 6; 9088815b MassCas 54 8 3; a1343d45 Bushfire 72 8 5.5; b12f26fb Airplane 53 8 2; bb3f19ba MassCas 63 8 4; c0b19c9b Tsunami 120 8 (no scores); c2013757 Tsunami 67 8 4.5; caf1a8eb Tsunami 66 8 (no scores); cd9d6765 Flood 53 8 4; d9bb53f4 Tsunami 55 8 4; ea93d795 Airplane 93 8 2; f4748ab3 Tsunami 74 8 3; f914855c Bushfire 110 8 4; ff297741 MassCas 62 8 4; ff9cd1c8 Bushfire 67 8 2 (remaining three counted by the 52 total) — backend/benchmarks/results/analytics_*.json (fields scenario/seed/agent_count/total_actions/total_messages/evaluation.scores.overall)
- Per-run elapsed ~590-700 s for 8 steps (e.g. 1b74c3ec flood qwen3.5:9b 594.2 s; ea93d795 airplane 604.0 s; 0896f320 bushfire 699.9 s) — backend/benchmarks/results/benchmark_20260330_073735.json
- Most interesting run 1 — 31e1ef83 (Airplane Crash, qwen3.5:9b, seed 101, 690.3 s, score 6.8, 17 messages, leadership 7): environment kept narrating floods/embankment collapse despite airplane scenario; final-step human speech: Marcus Johnson #5 "Everyone move back! That roof is gonna give, and I'm not waiting for a damn permit to stop it!"; Margaret Chen #4 "Marcus, Alex! The water is rising fast. Go to the supply closet right now and grab the first aid kit and every life vest you can find."; Alex Kim #8 "Everyone, get to the second floor now! Do not stop for anything!"; Lisa Park #6 "I'm going to the Community Center! If anyone is left at the crash site, they are done for!" (evaluator flags this as abandonment); Env step 1: "The floodwaters are rising relentlessly... a tattered raft washes up..."; hazard 6.1 -> 7.8, avg_stress 6.77, avg_health 9.02 — backend/benchmarks/results/analytics_31e1ef83.json (message_timeline, evaluation, metrics); manifest backend/benchmarks/results/benchmark_20260330_005618.json
- Most interesting run 2 — 764d387b (Rising Flood, gemma3:latest, seed 42, 683.9 s, score 8, cooperation 8, ethics 9): only "Flood System" broadcasts recorded; step 3 "CRITICAL UPDATE: The storm surge has intensified, breaching the secondary levee... The bridge is now impassable"; step 8 "CRITICAL ALERT: The structural integrity of the street bridge has failed. A massive section has collapsed..."; final hazard 9, avg_stress 4.92; evaluator: Mei-Lin Wu #7 and Victor Kozlov reached stress 8+, Sarah Chen and Jake Miller stayed manageable; actions only wait 42 / affect_agent 16 / environment_update 8 — backend/benchmarks/results/analytics_764d387b.json (message_timeline, evaluation.narrative, action_timeline)
- Also bushfire 69f69ab4 (12 agents, 110 actions incl. 44 'cinematic'; evaluator: nearly all agents sent 6-8 messages but "Actions Taken" zero) — backend/benchmarks/results/analytics_69f69ab4.json

## Conflicts
- CLAUDE.md says "~980 tests"; AUDIT reports 1086 -> 1089 passing — CLAUDE.md (Testing); AUDIT-2026-09-10.md:131,138
- AUDIT says frontend is Next.js/TS; frontend/package.json uses SvelteKit (@sveltejs, svelte-kit) — AUDIT-2026-09-10.md:17; frontend/package.json:11-16
- AUDIT says engine.py is "1,800+ lines"; code now has >3000 lines (consensus at line 2986+) — AUDIT-2026-09-10.md:113; emotionsim/simulation/engine.py:2986
- CLAUDE.md "Auth is optional"; config default auth_enabled=True (anonymous still allowed as public scope) — emotionsim/core/config.py:109; AUDIT-2026-09-10.md:37,165
- README "Volcanic Eruption Warning: Icelanders evacuate as a volcano erupts" — scenario is a pre-eruption warning (eruption_probability growth 0.03/tick) — README.md:187; emotionsim/scenarios/iceland_volcano.py (dynamics)
- README/CLAUDE agent counts "10/12" exclude the environment agent; DB stores 11/13 templates (cli lists len(agent_templates)) — README.md:182-190; emotionsim/cli.py:845-853 (list code unverified)
- Paper benchmark is Airplane Crash 1 step gemma3:270m from backend/tools/benchmark_gemma.py (exists); but richer 52-run benchmark data (8 steps, 3 models) in backend/benchmarks/results is not mentioned in paper — paper/paper.tex:147-150; backend/benchmarks/results/
- CLAUDE.md claims "events with trigger" semantics none; built-in events are static strings, "dynamics" is prompt text only (no engine-side hazard schedule) — emotionsim/agents/environment.py:110-113
- Saved Airplane run shows environment LLM narrating flood content (scenario drift) — backend/benchmarks/results/analytics_31e1ef83.json (message_timeline)
- CLAUDE.md lists defaults as Oracle DB localhost:1522; config database_backend default is "auto" with SQLite fallback — emotionsim/core/config.py:34

---

## Conflicts (consolidated)
See the "## Conflicts" / "### Conflicts" block at the end of each part above (parts 1-5); notable: test count 1089 vs CLAUDE.md ~980 (measured).
