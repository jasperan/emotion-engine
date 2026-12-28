/* Ports of the engine's own arithmetic. Each block names the Python it copies;
   test/parity.test.mjs runs both and fails when they disagree. */

import { md5Hex } from "./md5.ts";

export interface Traits {
  openness: number;
  conscientiousness: number;
  extraversion: number;
  agreeableness: number;
  neuroticism: number;
  risk_tolerance: number;
  empathy_level: number;
  leadership: number;
  stress_level: number;
}

const clamp = (value: number, low: number, high: number) => Math.max(low, Math.min(high, value));

/** Python's round(): exact halves go to the even neighbour. */
export function pyRound(value: number): number {
  const floor = Math.floor(value);
  const rest = value - floor;
  const rounded = rest === 0.5 ? (floor % 2 === 0 ? floor : floor + 1) : Math.round(value);
  return rounded + 0; // -0 becomes 0
}

/* ---- emotionsim/agents/human.py ---- */

/** HumanAgent.should_respond: the probability it draws against. */
export function respondProbability(p: Traits, somethingHappened: boolean, othersHere: number): number {
  const extraversion = (p.extraversion - 5) * 0.05;
  const neuroticism = somethingHappened ? (p.neuroticism - 5) * 0.08 : 0;
  const leadership = (p.leadership - 5) * 0.03;
  const stress = (p.stress_level - 5) * 0.05;
  const activity = Math.min(othersHere * 0.1, 0.3);
  return clamp(0.3 + extraversion + neuroticism + leadership + stress + activity, 0.1, 0.9);
}

/** The trait-dependent sentences of HumanAgent.get_system_prompt. */
export function personalityLines(p: Traits): string[] {
  const lines: string[] = [];
  const add = (value: number, high: string, low: string) => {
    if (value >= 7) lines.push(high);
    else if (value <= 3) lines.push(low);
  };
  add(p.extraversion, "You speak first, think second. Silence makes you uneasy.", "You observe before you act. Words cost you something.");
  add(p.conscientiousness, "You make plans and you keep them. Chaos is your enemy.", "Plans fall apart. You improvise and adapt.");
  add(p.agreeableness, "You pull people together. Conflict sits badly in your chest.", "You say what you mean. Feelings can wait.");
  add(p.neuroticism, "Your emotions run close to the surface. You feel everything first.", "You stay level under pressure. Panic is for other people.");
  add(p.leadership, "You lead naturally. People look to you and you feel it.", "You follow, not lead. You trust others to make the calls.");
  return lines.length ? lines : ["You do what needs to be done."];
}

export function stressLine(stress: number): string {
  if (stress >= 8) return "You are at your limit. Every sound feels like a threat.";
  if (stress >= 5) return "You are running on adrenaline. Your hands won't stop shaking.";
  return "You are holding it together. For now.";
}

/** The word other people read next to your name in HumanAgent.build_context. */
export function stressWord(stress: number): "focused" | "tense" | "desperate" {
  if (stress >= 8) return "desperate";
  if (stress >= 6) return "tense";
  return "focused";
}

/* ---- emotionsim/agents/grounded.py ---- */

/** condition(): how somebody looks to the others in grounded mode. */
export function condition(health: number, stress: number): string {
  if (health <= 0) return "unresponsive";
  const body = health <= 3 ? "badly hurt" : health <= 6 ? "hurt" : "";
  const mind = stress >= 9 ? "panicking" : stress >= 7 ? "very frightened" : stress >= 5 ? "tense" : "calm";
  return body ? `${body}, ${mind}` : mind;
}

/** character(): the traits only grounded mode turns into sentences. Middling scores say nothing. */
export function characterLines(p: Traits): string[] {
  const lines: string[] = [];
  const add = (value: number, low: string, high: string) => {
    if (value <= 3) lines.push(low);
    else if (value >= 7) lines.push(high);
  };
  add(p.openness, "You trust what you know. New ideas have to wait.", "You try things nobody has tried before.");
  add(p.risk_tolerance, "You avoid risk. You would rather wait than gamble.", "You take risks other people would not.");
  add(p.empathy_level, "Other people's pain does not move you much.", "Other people's pain reaches you at once.");
  return lines;
}

export interface Bystander {
  name: string;
  age: number;
  occupation: string;
  location: string;
  health: number;
  stress_level: number;
}

export interface Place {
  /** The description without the sentences that name somebody. */
  about: string;
  notices: string[];
  nearby: string[];
}

/** SimulationEngine._speak_nearby: who hears words said out loud. */
export function inEarshot(speakerAt: string, listenerAt: string, places: Record<string, Place>): boolean {
  return listenerAt === speakerAt || places[speakerAt].nearby.includes(listenerAt);
}

/** situation(): everything a person is told in the first step, word for word. */
export function situation(
  me: Bystander,
  people: Bystander[],
  places: Record<string, Place>,
  danger: Set<string>,
  narration: string,
  shout?: { from: Bystander; words: string },
  /** Somebody led them here before their own turn, so they have changed place already. */
  led = false,
): string {
  const label = (place: string) => place.replaceAll("_", " ");
  const here = me.location;
  const lines = ["Step 1.", `\nWhat is happening around you:\n${narration}`];

  if (shout && shout.from !== me && inEarshot(shout.from.location, here, places)) {
    const origin = shout.from.location === here ? "" : ` (shouting from the ${label(shout.from.location)})`;
    lines.push("\nWhat you heard since your last turn:", `- ${shout.from.name}${origin}: "${shout.words}"`);
  }

  lines.push(`\nNow you are at the ${label(here)}.`, places[here].about);
  if (places[here].notices.length) lines.push(`You notice: ${places[here].notices.join("; ")}.`);
  lines.push(
    danger.has(here)
      ? "This place is in danger: every step you stay costs you health."
      : "This place is out of danger: nothing happens to you while you stay.",
    `You: health ${pyRound(me.health)}/10, stress ${pyRound(me.stress_level)}/10.`,
    led
      ? "\nYou were brought here in this step, so you cannot go anywhere else until the next one. Next to here:"
      : "\nPlaces you can reach from here:",
  );
  for (const name of places[here].nearby) {
    const there = people.filter((p) => p.location === name).map((p) => `${p.name} (${condition(p.health, p.stress_level)})`);
    lines.push(`- ${label(name)} (${danger.has(name) ? "in danger, costs health" : "out of danger"}): ${there.join(", ") || "nobody in sight"}`);
  }

  const company = people
    .filter((p) => p !== me && p.location === here)
    .map((p) => `- ${p.name} (${p.age}, ${p.occupation.toLowerCase()}): ${condition(p.health, p.stress_level)}`);
  lines.push("\nHere with you:", ...(company.length ? company : ["- nobody. You are alone here."]), "\nWhat do you do?");
  return lines.join("\n");
}

/** SimulationEngine._apply_location_health_effects: what one step in a place in danger costs. */
export const dangerCost = (hazard: number, grounded: boolean) => (hazard / 10) * (grounded ? 1 : 0.3);

/* ---- emotionsim/agents/personality_mechanics.py ---- */

export const urgencyModifier = (p: Traits) => pyRound((p.neuroticism - 5) * 0.5);

export function maxPlanSteps(p: Traits): number {
  if (p.conscientiousness >= 8) return 5;
  if (p.conscientiousness >= 6) return 3;
  if (p.conscientiousness >= 4) return 2;
  return 1;
}

export const deadlinePatience = (p: Traits) =>
  Math.max(2, Math.trunc(5 - (p.neuroticism - 5) + (p.conscientiousness - 5) * 0.5));

export function replanThreshold(p: Traits): number {
  if (p.neuroticism >= 7) return 1;
  if (p.neuroticism >= 4) return 2;
  return 3;
}

export function thinkLines(p: Traits): string[] {
  const lines: string[] = [];
  const urgency = urgencyModifier(p);
  if (urgency >= 1) lines.push("You feel a heightened sense of urgency; threats feel amplified.");
  else if (urgency <= -1) lines.push("You feel calm under pressure; threats seem manageable.");
  lines.push(
    p.openness >= 6
      ? "Consider creative or unconventional options alongside standard ones."
      : "Stick to practical, proven approaches rather than untested ideas.",
  );
  if (p.empathy_level >= 7) lines.push("You are acutely aware of others' distress and needs.");
  else if (p.empathy_level <= 3) lines.push("Focus on your own survival first.");
  return lines;
}

/** PersonalityMechanics.plan_constraints_text, minus the two sentences that only restate numbers. */
export function planLines(p: Traits): string[] {
  const lines: string[] = [];
  if (p.risk_tolerance >= 7) lines.push("Bold moves are acceptable when the payoff justifies the risk.");
  else if (p.risk_tolerance >= 4) lines.push("Balance caution with opportunity.");
  else lines.push("Avoid risky actions; prefer safe, incremental progress.");
  if (p.leadership >= 7) lines.push("Take charge and delegate tasks to others.");
  else if (p.leadership >= 4) lines.push("Look for ways to cooperate and share responsibility.");
  else lines.push("Prefer to work independently unless cooperation is essential.");
  return lines;
}

/* ---- emotionsim/agents/cognitive_engine.py ---- */

export interface CycleRow {
  step: number;
  planned: boolean;
  reflected: boolean;
  calls: number;
  /** Plan steps ticked off after this step. */
  done: number;
  note: string;
}

/** Runs determine_phases and reflect over a list of steps. One entry per step:
    did the person move? Assumes the model fills every plan step it is allowed. */
export function runCycle(p: Traits, moves: boolean[]): CycleRow[] {
  const planLength = maxPlanSteps(p);
  const rows: CycleRow[] = [];
  let plan: { done: number; deadline: number; retries: number } | null = null;

  moves.forEach((moved, index) => {
    const step = index + 1;
    const expired = plan !== null && step >= plan.deadline;
    const planned = plan === null || expired;
    if (planned) plan = { done: 0, deadline: step + deadlinePatience(p), retries: 0 };
    const current = plan!;

    let note = expired ? "Ran out of time and made a new plan. " : planned ? "Had no plan, so made one. " : "Followed the plan. ";
    let dropped = false;
    if (moved) {
      current.done += 1;
      current.retries = 0;
      dropped = current.done >= planLength;
      note += dropped ? "Moved and finished it" : `Moved: ${current.done} of ${planLength} done`;
    } else {
      current.retries += 1;
      dropped = current.retries >= replanThreshold(p);
      note += dropped ? "Stayed put and gave it up" : `Stayed put: still ${current.done} of ${planLength} done`;
    }
    if (dropped) plan = null;

    const reflected = step % 5 === 0;
    rows.push({
      step, planned, reflected, note,
      done: current.done,
      calls: (planned ? 3 : 1) + (reflected ? 1 : 0),
    });
  });
  return rows;
}

/* ---- emotionsim/simulation/scene_director.py + scene_processor.py ---- */

export const SCENE_MAX_TURNS = 3;

/** Turn order at one location: most extraverted first, then cast order, cut at three.
    Grounded mode passes where each person comes in the line drawn for this step. Then nobody
    is cut and no trait counts. */
export function sceneTurns<T extends { extraversion: number }>(
  here: T[],
  placeInLine?: (person: T) => number,
): { acting: T[]; skipped: T[] } {
  if (here.length < 2) return { acting: here, skipped: [] };
  if (placeInLine) return { acting: [...here].sort((a, b) => placeInLine(a) - placeInLine(b)), skipped: [] };
  const first = here.reduce((best, p) => (p.extraversion > best.extraversion ? p : best));
  const order = [first, ...here.filter((p) => p !== first)];
  return { acting: order.slice(0, SCENE_MAX_TURNS), skipped: order.slice(SCENE_MAX_TURNS) };
}

/* ---- emotionsim/simulation/emotion_contagion.py ---- */

export interface Emitter {
  extraversion: number;
  neuroticism: number;
}

export const DEFAULT_TRUST = 5;

/** What one person adds to another's stress this step, before rounding. */
export function contagionPull(from: Emitter, fromStress: number, to: Emitter, toStress: number, trust = DEFAULT_TRUST): number {
  const diff = fromStress - toStress;
  if (Math.abs(diff) < 2) return 0;
  const emission = (from.extraversion / 10) * 0.3;
  const susceptibility = 0.3 + 0.7 * (to.neuroticism / 10);
  const trustWeight = 0.5 + 0.5 * (trust / 10);
  const raw = diff * emission * susceptibility * trustWeight;
  return raw < 0 ? raw * 0.5 : raw;
}

export function contagionDelta(total: number): number {
  return Math.abs(total) < 0.5 ? 0 : clamp(pyRound(total), -2, 2);
}

/** One contagion step for everybody at a location. */
export function contagionStep(people: Emitter[], stress: number[], trust = DEFAULT_TRUST): number[] {
  return people.map((to, i) => {
    let total = 0;
    people.forEach((from, j) => {
      if (i !== j) total += contagionPull(from, stress[j], to, stress[i], trust);
    });
    return clamp(stress[i] + contagionDelta(total), 1, 10);
  });
}

/* ---- emotionsim/simulation/opinion_dynamics.py ---- */

export interface OpinionDials {
  influence: number;
  bias: number;
  speed: number;
  /** 1 to 10, as stored in memory. */
  trust: number;
}

export function opinionShift(listener: number, speaker: number, d: OpinionDials): number {
  const direction = speaker - listener;
  const distanceFactor = 1 - (Math.abs(direction) / 2) * 0.3;
  const raw = direction * 0.15 * d.influence * ((d.trust - 1) / 9) * (1 - d.bias) * d.speed * distanceFactor;
  return clamp(raw, -0.3, 0.3);
}

/** The listener's stance after 0..count messages. Shifts under 0.001 are dropped. */
export function opinionTrace(speaker: number, d: OpinionDials, count: number): number[] {
  const trace = [0];
  for (let i = 0; i < count; i++) {
    const now = trace[i];
    const shift = opinionShift(now, speaker, d);
    trace.push(Math.abs(shift) > 0.001 ? clamp(now + shift, -1, 1) : now);
  }
  return trace;
}

/* ---- emotionsim/simulation/topic_extractor.py ---- */

export const TOPIC_KEYWORDS: Record<string, string[]> = {
  evacuation: ["evacuat", "leave now", "flee", "abandon the", "get out", "escape"],
  rescue: ["rescue", "save the", "pull them out", "search and rescue", "retrieve"],
  bridge: ["bridge", "crossing", "cross the river"],
  shelter: ["shelter", "safe house", "take cover", "high ground", "hill", "rooftop"],
  supplies: ["food", "water", "medicine", "med kit", "supplies", "first aid", "rations"],
  medical: ["medical", "injured", "wound", "doctor", "nurse", "triage", "hospital"],
  cooperation: ["help", "together", "cooperate", "assist", "team", "share", "unite"],
  leadership: ["follow me", "take charge", "lead", "organize", "command", "in charge"],
  communication: ["radio", "signal", "call for", "message", "contact", "reach them"],
  danger: ["danger", "risk", "unsafe", "collapse", "rising water", "flood", "trapped"],
  hope: ["hope", "survive", "we will make it", "stay strong", "better"],
};
const POSITIVE = new Set(
  "help hope safe together good great rescue saved trust support survive strong better yes win".split(" "),
);
const NEGATIVE = new Set(
  "danger risk unsafe collapse trapped fear panic dead drown flood bad no lose fail abandon worse".split(" "),
);

export function extractTopics(text: string): string[] {
  const lowered = text.toLowerCase();
  return Object.entries(TOPIC_KEYWORDS)
    .filter(([, keywords]) => keywords.some((k) => lowered.includes(k)))
    .map(([topic]) => topic)
    .slice(0, 3);
}

/** The words that give a sentence its sign, and the stance they add up to. */
export function readStance(text: string): { positive: string[]; negative: string[]; stance: number | null } {
  const words = splitWords(text.toLowerCase()).map((w) => w.replace(/^[.,!?;:'"()[\]]+|[.,!?;:'"()[\]]+$/g, ""));
  const positive = words.filter((w) => POSITIVE.has(w));
  const negative = words.filter((w) => NEGATIVE.has(w));
  const total = positive.length + negative.length;
  return { positive, negative, stance: total ? (positive.length - negative.length) / total : null };
}

/* ---- emotionsim/simulation/rumor.py ---- */

const STOPWORDS = new Set(
  (
    "the a an is are was were be been being and or but if then else of to in on at for with i you he she it we they " +
    "my your his her its our their this that these those have has had do does did will would can could should shall " +
    "may might not no so as by from up down about into out over after before just very really also"
  ).split(" "),
);

const CONFUSIONS = new Map(
  (
    "yes:no north:south east:west bridge:street street:bridge flood:water water:rain roof:door door:window " +
    "strong:broken safe:dangerous dangerous:safe nearby:far far:nearby upstairs:ground help:wait helping:ignoring " +
    "careful:quick slowly:quickly morning:evening evening:morning two:five three:six many:few few:many " +
    "children:people injured:missing alive:safe trapped:free still:already"
  )
    .split(" ")
    .map((pair) => pair.split(":") as [string, string]),
);

function splitWords(text: string): string[] {
  return text.split(/\s+/).filter(Boolean);
}

export function contentTokens(text: string): string[] {
  const words = text.toLowerCase().match(/[a-z0-9']+/g) ?? [];
  return [...new Set(words.filter((w) => !STOPWORDS.has(w) && w.length > 2))].sort();
}

export const chainId = (text: string) => md5Hex(contentTokens(text).join("|")).slice(0, 16);

const draw = (seed: string, index: number) =>
  (parseInt(md5Hex(`${seed}:${index}`).slice(0, 8), 16) % 1_000_000) / 1_000_000;

export const fidelity = (hops: number, drop: number) => Math.max(0.25, 1 - hops * drop);

export function distortText(text: string, hops: number, seed: string, drop = 0.15): string {
  if (hops <= 0) return text;
  const kept = fidelity(hops, drop);
  const words = splitWords(text);
  const n = words.length;
  if (n < 3) return text;

  const corrupt = Math.max(1, Math.trunc(n * (1 - kept)));
  const picks = new Set<number>();
  for (let i = 1; i < corrupt + 3; i++) picks.add(Math.trunc(draw(seed, i) * n));
  const indexes = [...picks].sort((a, b) => a - b).slice(0, corrupt);

  for (const i of indexes) {
    const swap = CONFUSIONS.get(words[i].toLowerCase().replace(/[^a-z0-9']/g, ""));
    if (swap) words[i] = swap;
    else if (kept < 0.6 && draw(seed + "d", i) > 0.55) words[i] = "";
    else if (i + 1 < n) [words[i], words[i + 1]] = [words[i + 1], words[i]];
    else words[i] = i % 2 ? words[i].toUpperCase() : words[i].toLowerCase();
  }

  if (n >= 8 && kept < 0.6 && draw(seed, n) > 0.5) {
    const a = Math.trunc(draw(seed, n + 1) * n);
    const b = Math.trunc(draw(seed, n + 2) * n);
    [words[a], words[b]] = [words[b], words[a]];
  }
  return words.filter(Boolean).join(" ");
}

/* ---- emotionsim/agents/lightweight_agent.py ---- */

export type RuleAction = "speak" | "help" | "move" | "gather" | "observe" | "wait";

export function ruleWeights(p: Traits, someoneNear: boolean, heardSomething: boolean): Record<RuleAction, number> {
  const floor = (value: number) => Math.max(0.1, value);
  return {
    speak: floor(p.extraversion / 10) * (heardSomething ? 1.5 : 1),
    help: floor(((p.agreeableness / 10) * p.empathy_level) / 10) * (someoneNear ? 1.3 : 0.3),
    move: floor(((p.openness / 10) * p.risk_tolerance) / 10),
    gather: floor(p.conscientiousness / 10),
    observe: floor(((p.neuroticism / 10) * p.stress_level) / 10),
    wait: floor((10 - p.extraversion) / 10),
  };
}

/* ---- emotionsim/agents/base.py + simulation/engine.py ---- */

const TEXT_FIELDS = ["action", "speech", "thought", "emotion", "move_to", "helps", "plan"];

export interface Reply {
  action: string;
  speech: string | null;
  thought: string;
  emotion: string;
  moveTo: string | null;
  helps: string | null;
  plan: string;
  stress: number;
  ignored: string[];
}

/** Agent._normalize_response for the reply the prompt asks for, after the ActResponse check. */
export function readReply(source: string, stressBefore: number): { ok: true; reply: Reply } | { ok: false; error: string } {
  let raw: Record<string, unknown>;
  try {
    const parsed: unknown = JSON.parse(source);
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) throw new Error();
    raw = parsed as Record<string, unknown>;
  } catch {
    return { ok: false, error: "not a JSON object" };
  }
  for (const field of TEXT_FIELDS) {
    const value = raw[field];
    const empty = value === undefined || (value === null && field !== "action");
    if (!empty && typeof value !== "string") return { ok: false, error: `${field} must be text` };
  }
  const stress = raw.stress_level;
  if (stress !== undefined && stress !== null && !(Number.isInteger(stress) && Number(stress) >= 1 && Number(stress) <= 10)) {
    return { ok: false, error: "stress_level must be a whole number from 1 to 10" };
  }
  const text = (field: string) => (raw[field] as string | null | undefined) ?? "";
  return {
    ok: true,
    reply: {
      action: text("action"),
      speech: text("speech") || null,
      thought: text("thought"),
      emotion: text("emotion"),
      moveTo: text("move_to") || null,
      helps: text("helps").trim() || null,
      plan: text("plan"),
      stress: typeof stress === "number" ? stress : stressBefore,
      ignored: Object.keys(raw).filter((key) => key !== "stress_level" && !TEXT_FIELDS.includes(key)),
    },
  };
}

function matchPlace(target: string, places: string[]): string | null {
  const wanted = target.trim().toLowerCase().replace(/^(the|a|an) /, "");
  return (
    places.find((place) => {
      const name = place.toLowerCase();
      return (
        wanted === name ||
        wanted.replaceAll(" ", "_") === name ||
        wanted.replaceAll("_", " ") === name ||
        name.includes(wanted) ||
        wanted.includes(name)
      );
    }) ?? null
  );
}

/** Where `move_to` really puts someone: SimulationEngine._handle_movement. */
export function resolveMove(from: string, target: string, map: Record<string, string[]>): { to: string; route: string[] } | null {
  const goal = target in map ? target : matchPlace(target, Object.keys(map));
  if (!goal) return null;
  if (goal === from) return { to: from, route: [from] };
  const routes: string[][] = [[from]];
  const seen = new Set([from]);
  for (let route = routes.shift(); route; route = routes.shift()) {
    for (const next of map[route[route.length - 1]] ?? []) {
      if (seen.has(next)) continue;
      if (next === goal) return { to: route[1] ?? next, route: [...route, next] };
      seen.add(next);
      routes.push([...route, next]);
    }
  }
  return null;
}
