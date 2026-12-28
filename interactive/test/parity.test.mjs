/* The site claims its widgets use the engine's formulas. This holds it to that:
   reference.py runs the real Python, and every port must give the same answer.
   Needs Node 22.18+ and the repository's .venv (or PYTHON=...). */

import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import * as engine from "../app/lib/engine.ts";
import { CAST, DANGER, NEARBY, PEOPLE, PLACES, SCENE, TURN_ORDER } from "../app/lib/riverside.ts";

const root = fileURLToPath(new URL("../..", import.meta.url));
const venv = `${root}.venv/bin/python`;
const python = process.env.PYTHON ?? (existsSync(venv) ? venv : "python3");
const ref = JSON.parse(
  execFileSync(python, [`${root}interactive/test/reference.py`], { cwd: root, maxBuffer: 1 << 26 }).toString(),
);

const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} is not ${b}`);

test("traits: chances, limits and prompt lines", () => {
  for (const p of ref.personas) {
    close(engine.respondProbability(p.traits, p.happened, p.others), p.respond);
    assert.equal(engine.urgencyModifier(p.traits), p.urgency);
    assert.equal(engine.deadlinePatience(p.traits), p.patience);
    assert.equal(engine.replanThreshold(p.traits), p.threshold);
    assert.equal(engine.thinkLines(p.traits).join(" "), p.think);
    assert.ok(p.constraints.includes(`at most ${engine.maxPlanSteps(p.traits)} steps`));
    assert.ok(p.constraints.includes(engine.planLines(p.traits).join(" ")));
    assert.ok(p.prompt.includes(`Your personality:\n${engine.personalityLines(p.traits).join("\n")}\n`));
    assert.ok(p.prompt.includes(engine.stressLine(p.traits.stress_level)));
    assert.equal(engine.characterLines(p.traits).join("\n"), p.character);
  }
});

test("think, plan, act, reflect", () => {
  for (const p of ref.personas) {
    assert.deepEqual(engine.runCycle(p.traits, p.moves).map((r) => [r.planned, r.done]), p.cycle);
  }
});

test("how people look to each other in grounded mode", () => {
  assert.deepEqual(ref.conditions.map((row, health) => row.map((_, i) => engine.condition(health, i + 1))), ref.conditions);
});

test("what a grounded person is told, word for word", () => {
  for (const c of ref.perceptions) {
    const people = PEOPLE.map((p, i) => ({ ...p, ...c.people[i] }));
    const told = engine.situation(
      people[c.me], people, SCENE, new Set(c.danger), "The water rises.", { from: people[c.speaker], words: "This way!" }, c.led,
    );
    assert.equal(told, c.text);
  }
});

test("what a step in danger costs", () => {
  ref.steps_in_danger.forEach((steps, grounded) => steps.forEach(([health], hazard) => close(engine.dangerCost(hazard, grounded === 1), -health)));
});

test("in grounded mode danger adds no stress and nothing heals", () => {
  assert.ok(ref.steps_in_danger[1].every(([, stress]) => stress === 0));
  assert.deepEqual(ref.beside_first_aid, [[0.5, 0], [0, 0]]);
});

test("the grounded environment reads about places, not about people", () => {
  for (const place of PLACES) assert.ok(ref.environment.includes(`- ${place} (`), place);
  for (const { short } of PEOPLE) assert.ok(!ref.environment.includes(short), short);
});

test("contagion and the order of turns", () => {
  for (const c of ref.contagion) {
    const stress = c.people.map((p) => p.stress_level);
    assert.deepEqual(engine.contagionStep(c.people, stress, c.trust), c.after);
    const order = (turns) => turns.acting.map((p) => c.people.indexOf(p));
    assert.deepEqual(order(engine.sceneTurns(c.people)), c.order);
    assert.deepEqual(order(engine.sceneTurns(c.people, (p) => c.line[c.people.indexOf(p)])), c.grounded_order);
  }
});

test("opinion shifts", () => {
  for (const o of ref.opinions) close(engine.opinionShift(o.listener, o.speaker, o), o.shift);
});

test("topics, stance and rumors", () => {
  for (const s of ref.sentences) {
    assert.deepEqual(engine.extractTopics(s.text), s.topics);
    assert.equal(engine.readStance(s.text).stance, s.stance);
    assert.equal(engine.chainId(s.text), s.chain);
    [0.05, 0.15, 0.3].forEach((drop, i) => {
      assert.deepEqual(s.hops[i].map((_, h) => engine.distortText(s.text, h, s.chain, drop)), s.hops[i]);
    });
  }
});

test("rule-based weights", () => {
  for (const p of ref.personas) {
    const weights = engine.ruleWeights(p.traits, p.happened, p.others > 0);
    for (const [action, weight] of Object.entries(p.weights)) close(weights[action], weight);
  }
});

test("a reply becomes actions, one broadcast and a stress level", () => {
  const { raw, out } = ref.reply;
  const { reply } = engine.readReply(JSON.stringify(raw), 5);
  assert.deepEqual(out.actions.map((a) => [a.action_type, a.target]), [["help", reply.helps], ["move", reply.moveTo]]);
  assert.deepEqual([reply.speech, "broadcast"], [out.message.content, out.message.message_type]);
  assert.equal(reply.stress, out.state_changes.stress_level);
  assert.equal(reply.thought, out.reasoning);
  assert.equal(reply.plan, out._cinematic.plan);
  assert.deepEqual(reply.ignored, ["propose"]);
  assert.deepEqual(engine.resolveMove("shelter", "the safe hill", NEARBY), {
    to: "street",
    route: ["shelter", "street", "bridge", "safe_hill"],
  });
});

test("the Rising Flood cast and map", () => {
  assert.deepEqual(NEARBY, ref.places);
  assert.deepEqual(DANGER, ref.danger);
  assert.deepEqual(TURN_ORDER, ref.turn_orders);
  assert.equal(CAST.length, ref.cast.length);
  CAST.forEach((person, i) => {
    const original = ref.cast[i];
    assert.ok(original.name.startsWith(person.name), `${original.name} is not ${person.name}`);
    for (const key of Object.keys(person)) {
      if (!["n", "name", "short"].includes(key)) assert.equal(person[key], original[key], `${person.name} ${key}`);
    }
  });
});
