"use client";

import { useState } from "react";
import {
  characterLines, deadlinePatience, maxPlanSteps, personalityLines, planLines, replanThreshold,
  respondProbability, stressLine, thinkLines, urgencyModifier, type Traits,
} from "../../lib/engine.ts";
import { PEOPLE } from "../../lib/riverside.ts";
import { Check, PersonSelect, Slider, Widget } from "./parts";

const SLIDERS: [keyof Traits, string][] = [
  ["extraversion", "Extraversion"],
  ["neuroticism", "Neuroticism"],
  ["conscientiousness", "Conscientiousness"],
  ["agreeableness", "Agreeableness"],
  ["openness", "Openness"],
  ["leadership", "Leadership"],
  ["risk_tolerance", "Risk tolerance"],
  ["empathy_level", "Empathy"],
  ["stress_level", "Stress right now"],
];

const URGENCY: Record<number, string> = {
  [-2]: "Two levels calmer than the model says",
  [-1]: "One level calmer than the model says",
  0: "Whatever the model says",
  1: "One level more urgent than the model says",
  2: "Two levels more urgent than the model says",
};

export default function BigFiveWidget() {
  const [base, setBase] = useState(PEOPLE[7]);
  const [traits, setTraits] = useState<Traits>(PEOPLE[7]);
  const [happened, setHappened] = useState(true);
  const [others, setOthers] = useState(2);

  const chance = Math.round(respondProbability(traits, happened, others) * 100);
  const gaveUp = replanThreshold(traits);
  const character = characterLines(traits);
  const facts: [string, string][] = [
    ["Reads the danger as", URGENCY[urgencyModifier(traits)]],
    ["Longest plan", maxPlanSteps(traits) === 1 ? "1 step" : `${maxPlanSteps(traits)} steps`],
    ["Drops a plan after", `${deadlinePatience(traits)} simulation steps`],
    ["Gives up if stuck for", gaveUp === 1 ? "1 turn" : `${gaveUp} turns`],
  ];

  return (
    <Widget
      tryThis="This is Victor, who starts on the bridge. Take his neuroticism from 8 down to 3: he acts less often, but he holds on to a plan three times as long before giving up."
      sources={["emotionsim/agents/human.py", "emotionsim/agents/grounded.py", "emotionsim/agents/personality_mechanics.py"]}
      note="In grounded mode everybody acts and makes one short plan per turn, so of all this only the first two lists of sentences apply. The model also reads what the person wants: the goals in the scenario."
    >
      <div className="grid gap-8 md:grid-cols-[320px_minmax(0,1fr)] md:gap-12">
        <div className="grid gap-3 content-start">
          <PersonSelect value={base.n} onChange={(p) => { setBase(p); setTraits(p); }} />
          {/* On a phone the result sits below nine sliders, so keep it in sight. */}
          <p className="sticky top-12 z-10 flex justify-between py-3 bg-surface border-b border-border md:hidden" aria-hidden="true">
            Chance of acting <span className="text-accent tabular-nums">{chance}%</span>
          </p>
          {SLIDERS.map(([key, label]) => (
            <Slider key={key} label={label} value={traits[key]} onChange={(v) => setTraits({ ...traits, [key]: v })} />
          ))}
          <button type="button" className="btn justify-self-start" onClick={() => setTraits(base)}>
            Back to {base.short}
          </button>
        </div>

        <div className="min-w-0">
          <p className="text-sm text-secondary">Chance of acting when their turn comes, older default</p>
          <p className="font-display text-5xl tabular-nums my-2" aria-live="polite">{chance}%</p>
          <div className="h-2 rounded bg-[var(--surface-alt)]">
            <div className="h-2 rounded bg-accent" style={{ width: `${chance}%` }} />
          </div>
          <div className="grid sm:grid-cols-2 gap-x-8 gap-y-2 mt-4 items-center">
            <Check label="Something happened this step" checked={happened} onChange={setHappened} />
            <Slider label="Other people here" min={0} max={5} value={others} onChange={setOthers} />
          </div>

          <dl className="mt-6 border-t border-border">
            {facts.map(([term, value]) => (
              <div key={term} className="grid grid-cols-[136px_minmax(0,1fr)] gap-4 py-2 border-b border-border text-sm">
                <dt className="text-muted">{term}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>

          <h3 className="mt-6">What the model is told about them, in both modes</h3>
          <ul className="grid gap-1 text-sm leading-6 text-secondary">
            {[...personalityLines(traits), stressLine(traits.stress_level)].map((line) => <li key={line}>{line}</li>)}
          </ul>
          <h3 className="mt-6">Only in grounded mode</h3>
          <ul className="grid gap-1 text-sm leading-6 text-secondary">
            {character.length
              ? character.map((line) => <li key={line}>{line}</li>)
              : <li>Nothing more: openness, risk tolerance and empathy are all between 4 and 6</li>}
          </ul>
          <h3 className="mt-6">Only in the older default, when they think and plan</h3>
          <ul className="grid gap-1 text-sm leading-6 text-secondary">
            {[...thinkLines(traits), ...planLines(traits)].map((line) => <li key={line}>{line}</li>)}
          </ul>
        </div>
      </div>
    </Widget>
  );
}
