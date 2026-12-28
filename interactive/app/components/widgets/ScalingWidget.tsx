"use client";

import { useState } from "react";
import { ruleWeights, type RuleAction } from "../../lib/engine.ts";
import { PEOPLE } from "../../lib/riverside.ts";
import { Check, PersonSelect, Widget } from "./parts";

const LABELS: Record<RuleAction, string> = {
  speak: "Says a stock line",
  help: "Offers help",
  move: "Walks somewhere",
  gather: "Searches for supplies",
  observe: "Watches",
  wait: "Waits",
};
const ACTIONS = Object.keys(LABELS) as RuleAction[];

export default function ScalingWidget() {
  const [person, setPerson] = useState(PEOPLE[1]);
  const [near, setNear] = useState(true);
  const [heard, setHeard] = useState(true);
  const [drawn, setDrawn] = useState<Record<RuleAction, number> | null>(null);

  const weights = ruleWeights(person, near, heard);
  const total = ACTIONS.reduce((sum, a) => sum + weights[a], 0);

  const drawTurns = () => {
    const counts = Object.fromEntries(ACTIONS.map((a) => [a, 0])) as Record<RuleAction, number>;
    for (let i = 0; i < 100; i++) {
      let rest = Math.random() * total;
      counts[ACTIONS.find((a) => (rest -= weights[a]) < 0) ?? "wait"] += 1;
    }
    setDrawn(counts);
  };

  return (
    <Widget
      tryThis="Draw 100 turns for Marcus, then leave him alone in the street by clearing the first box and draw again."
      sources={["emotionsim/agents/lightweight_agent.py"]}
    >
      <div className="grid gap-8 md:grid-cols-[320px_minmax(0,1fr)] md:gap-12">
        <div className="grid gap-3 content-start">
          <PersonSelect value={person.n} onChange={(p) => { setPerson(p); setDrawn(null); }} />
          <Check label="Someone else is here" checked={near} onChange={(on) => { setNear(on); setDrawn(null); }} />
          <Check label="They just heard something" checked={heard} onChange={(on) => { setHeard(on); setDrawn(null); }} />
          <button type="button" className="btn btn-primary justify-self-start" onClick={drawTurns}>Draw 100 turns</button>
          <p className="hint">Model calls used: 0</p>
        </div>
        <table className="rows self-start">
          <thead>
            <tr>
              <th scope="col">What they do</th>
              <th scope="col" className="w-2/5 hidden sm:table-cell"><span className="sr-only">Bar</span></th>
              <th scope="col" className="!text-right">Chance</th>
              <th scope="col" className="!text-right !pr-0">Drawn</th>
            </tr>
          </thead>
          <tbody>
            {ACTIONS.map((action) => {
              const share = (weights[action] / total) * 100;
              return (
                <tr key={action}>
                  <td className="!text-foreground">{LABELS[action]}</td>
                  <td className="hidden sm:table-cell !align-middle">
                    <div className="h-2 rounded bg-accent" style={{ width: `${share * 2}%` }} />
                  </td>
                  <td className="text-right">{share.toFixed(0)}%</td>
                  <td className="text-right !pr-0">{drawn ? drawn[action] : "–"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Widget>
  );
}
