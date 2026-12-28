"use client";

import { useState } from "react";
import { deadlinePatience, maxPlanSteps, replanThreshold, runCycle } from "../../lib/engine.ts";
import { PEOPLE } from "../../lib/riverside.ts";
import { PersonSelect, Widget } from "./parts";

const MAX_STEPS = 12;

export default function CognitiveEngineWidget() {
  const [person, setPerson] = useState(PEOPLE[7]);
  const [moves, setMoves] = useState<boolean[]>([false, false]);
  const rows = runCycle(person, moves);
  const calls = rows.reduce((sum, row) => sum + row.calls, 0);
  const full = moves.length >= MAX_STEPS;
  const stuck = replanThreshold(person);

  return (
    <Widget
      tryThis="Press “Stays put” a few times with Victor and watch the model calls climb. Then pick Dr. Sarah Chen, who starts with the same two still steps, and keep going."
      sources={["emotionsim/agents/cognitive_engine.py", "emotionsim/agents/human.py"]}
      note="Assumes the model fills every plan step it is allowed, never needs a retry, and the person acts every step."
    >
      <div className="grid gap-6 md:grid-cols-[320px_minmax(0,1fr)] md:gap-12">
        <div className="grid gap-4 content-start">
          <PersonSelect value={person.n} onChange={setPerson} />
          <p className="hint">
            Plans up to {maxPlanSteps(person)} steps, drops a plan after {deadlinePatience(person)} simulation
            steps, gives up after {stuck === 1 ? "1 still turn" : `${stuck} still turns`}.
          </p>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn" disabled={full} onClick={() => setMoves([...moves, false])}>Stays put</button>
            <button type="button" className="btn" disabled={full} onClick={() => setMoves([...moves, true])}>Moves somewhere</button>
            <button type="button" className="btn" disabled={!moves.length} onClick={() => setMoves([])}>Start over</button>
          </div>
          <p aria-live="polite">
            <span className="font-display text-5xl tabular-nums">{calls}</span>
            <span className="text-secondary"> model calls in {moves.length} {moves.length === 1 ? "step" : "steps"}</span>
          </p>
        </div>

        <ol className="border-t border-border text-sm min-w-0">
          {rows.length === 0 && <li className="py-3 text-muted">No steps yet</li>}
          {rows.map((row) => (
            <li key={row.step} className="grid grid-cols-[52px_minmax(0,1fr)] gap-3 py-3 border-b border-border">
              <span className="text-muted tabular-nums">Step {row.step}</span>
              <div>
                <div className="flex flex-wrap gap-1">
                  {["think", "plan", "act"].map((phase) => {
                    const ran = phase === "act" || row.planned;
                    return (
                      <span
                        key={phase}
                        className={`px-2 py-1 rounded ${ran ? "bg-accent text-[#0b1f1c]" : "text-muted line-through"}`}
                      >
                        {phase}
                      </span>
                    );
                  })}
                  {row.reflected && <span className="px-2 py-1 rounded bg-accent text-[#0b1f1c]">sum up</span>}
                </div>
                <p className="mt-2 text-secondary">
                  {row.note}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </div>
    </Widget>
  );
}
