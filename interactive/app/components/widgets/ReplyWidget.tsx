"use client";

import { useId, useState, type ReactNode } from "react";
import { groundedWord, readReply, resolveMove, stressWord } from "../../lib/engine.ts";
import { NEARBY, PEOPLE, placeName } from "../../lib/riverside.ts";
import { Check, Widget } from "./parts";

const FROM = "shelter";
const STRESS_BEFORE = 2;

/* Written for this page, in the shape human.py asks for. */
const BASE = {
  action: "She pulls the first aid kit off the shelf and heads for the door.",
  speech: "Bobby, Marcus, is anyone hurt out there?",
  thought: "If the bridge goes, we lose the hill.",
  emotion: "focused",
  move_to: "safe hill",
  stress_level: 4,
};
const EXAMPLES: [string, object][] = [
  ["Far-off place", BASE],
  ["Says nothing", { ...BASE, speech: null, move_to: null }],
  ["Helps Elena", { ...BASE, helps: "Elena", move_to: "rooftop" }],
  ["Asks for a vote", { ...BASE, move_to: null, call_for_vote: "Evacuate now?" }],
  ["Stress of 15", { ...BASE, stress_level: 15 }],
];
const pretty = (value: object) => JSON.stringify(value, null, 2);

export default function ReplyWidget() {
  const [source, setSource] = useState(pretty(BASE));
  const [grounded, setGrounded] = useState(false);
  const id = useId();
  const result = readReply(source, STRESS_BEFORE);
  const rows: [string, ReactNode][] = [];

  if (result.ok) {
    const { reply } = result;
    const move = reply.moveTo ? resolveMove(FROM, reply.moveTo, NEARBY) : null;
    const helped = PEOPLE.find((p) => reply.helps && p.location === FROM && p.n !== 1 && p.name.toLowerCase().includes(reply.helps.toLowerCase()));
    const leaves = move !== null && move.to !== FROM;
    rows.push(
      ["Speech", reply.speech ? `Heard by ${grounded ? `people at the ${[FROM, ...NEARBY[FROM]].map(placeName).join(", ")}` : "everyone, wherever they are"}` : "Silent"],
      [
        "Location",
        !reply.moveTo ? "Stays at the shelter"
          : !move ? `Stays. There is no “${reply.moveTo}”`
          : move.to === FROM ? "Already there"
          : move.route.length > 2 ? `Goes to the ${placeName(move.to)}, first stop of ${move.route.map(placeName).join(", ")}`
          : `Goes to the ${placeName(move.to)}`,
      ],
      ["Stress", `${STRESS_BEFORE} becomes ${reply.stress}, so others see her as ${grounded ? groundedWord(reply.stress) : stressWord(reply.stress)}`],
      ["Help", !reply.helps ? "Helps nobody"
        : !grounded ? "Written to the log, changes nothing"
        : !helped ? `“${reply.helps}” is not here, so it fails`
        : `${helped.short}'s stress goes from ${helped.stress_level} to ${helped.stress_level - 1}, her trust in Sarah from 5 to 6${leaves ? ", and she comes along" : ""}`],
      ["Action", grounded && helped ? `${helped.short} is told what Sarah does for her` : "Recorded. Nobody else is told"],
      ["Thought, emotion", "Recorded. Only you will read them"],
      ["Ignored", reply.ignored.length ? reply.ignored.map((key) => <code key={key} className="mr-2">{key}</code>) : "Nothing"],
    );
  }

  return (
    <Widget
      tryThis="Press “Helps Elena”, then switch on grounded mode: the same reply now does something. Or edit the text, invent a field of your own and see where it ends up."
      sources={["emotionsim/agents/base.py", "emotionsim/llm/schemas.py", "emotionsim/simulation/engine.py"]}
      note="The example reply was written for this page."
    >
      <div className="grid gap-8 md:grid-cols-2 md:gap-12">
        <div className="min-w-0">
          <label htmlFor={id} className="block text-sm text-secondary mb-2">Reply from Dr. Sarah Chen, at the shelter</label>
          <textarea
            id={id}
            className="field font-mono !text-sm leading-6 h-72"
            spellCheck={false}
            value={source}
            onChange={(e) => setSource(e.target.value)}
          />
          <div className="flex flex-wrap gap-2 mt-3">
            {EXAMPLES.map(([label, value]) => (
              <button key={label} type="button" className="btn" onClick={() => setSource(pretty(value))}>{label}</button>
            ))}
          </div>
        </div>
        <div aria-live="polite" className="min-w-0">
          <div className="flex flex-wrap items-center justify-between gap-x-4 mb-3">
            <h3 className="!mb-0">What the engine does with it</h3>
            <Check label="Grounded mode" checked={grounded} onChange={setGrounded} />
          </div>
          {result.ok ? (
            <dl className="border-t border-border">
              {rows.map(([term, value]) => (
                <div key={term} className="grid grid-cols-[128px_minmax(0,1fr)] gap-4 py-3 border-b border-border text-sm leading-6">
                  <dt className="text-muted">{term}</dt>
                  <dd className="break-words">{value}</dd>
                </div>
              ))}
            </dl>
          ) : (
            <p className="text-sm leading-6 text-secondary">
              <span className="text-[var(--tense)]">Rejected: {result.error}.</span> The engine shows the model
              this error and asks once more. It uses the second answer as it comes.
            </p>
          )}
        </div>
      </div>
    </Widget>
  );
}
