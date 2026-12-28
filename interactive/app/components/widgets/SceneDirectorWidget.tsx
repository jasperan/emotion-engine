"use client";

import { useState } from "react";
import { respondProbability, sceneTurns } from "../../lib/engine.ts";
import { CAST, PLACES, placeName, type Person } from "../../lib/riverside.ts";
import DistrictMap from "../DistrictMap";
import { Check, Widget } from "./parts";

const NOBODY_YET = CAST.map(() => ({ last: 0, turns: 0 }));

export default function SceneDirectorWidget() {
  const [people, setPeople] = useState(CAST);
  const [selected, setSelected] = useState(4);
  const [grounded, setGrounded] = useState(false);
  const [step, setStep] = useState(1);
  /** Per person: step of their last turn, and how many turns they have had. */
  const [record, setRecord] = useState(NOBODY_YET);
  const mover = people[selected - 1];

  const lastTurn = (p: Person) => record[p.n - 1].last;
  const scenes = PLACES.map((place) => ({
    place,
    ...sceneTurns(people.filter((p) => p.location === place), grounded ? lastTurn : undefined),
  })).filter((scene) => scene.acting.length > 0);
  const acting = new Set(scenes.flatMap((scene) => scene.acting.map((p) => p.n)));

  const restart = () => { setStep(1); setRecord(NOBODY_YET); };
  const nextStep = () => {
    setRecord(record.map((r, i) => (acting.has(i + 1) ? { last: step, turns: r.turns + 1 } : r)));
    setStep(step + 1);
  };
  const turnsSoFar = (p: Person) => {
    const { turns } = record[p.n - 1];
    return <span className="text-muted text-right">{turns === 1 ? "1 turn" : `${turns} turns`}</span>;
  };

  return (
    <Widget
      tryThis="Four people start in the shelter, so one of them (number 9, dashed) gets no turn. Run a few steps: it is always the same one. Then switch on grounded mode and run a few more."
      sources={["emotionsim/simulation/scene_director.py", "emotionsim/simulation/scene_processor.py", "emotionsim/agents/human.py"]}
      note="Percentages assume something has already happened this step. In a run people walk one place at a time; here you can put them anywhere."
    >
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_400px]">
        <div>
          <DistrictMap
            people={people}
            idle={new Set(people.filter((p) => !acting.has(p.n)).map((p) => p.n))}
            selected={selected}
            onPerson={setSelected}
            onPlace={(place) => setPeople(people.map((p) => (p.n === selected ? { ...p, location: place } : p)))}
          />
          <div className="flex flex-wrap items-center justify-between gap-3 mt-4">
            <p className="text-sm text-secondary" aria-live="polite">
              {mover.n}, {mover.short}, is at the {placeName(mover.location)}. Press a place to move them
            </p>
            <button type="button" className="btn" onClick={() => { setPeople(CAST); restart(); }}>Put everyone back</button>
          </div>
        </div>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 mb-4">
            <button type="button" className="btn btn-primary" onClick={nextStep}>Run step {step}</button>
            <Check label="Grounded mode" checked={grounded} onChange={(on) => { setGrounded(on); restart(); }} />
          </div>
          {scenes.map((scene) => (
            <div key={scene.place} className="py-3 border-t border-border text-sm">
              <p className="text-muted mb-1 first-letter:uppercase">{placeName(scene.place)}</p>
              <ol className="grid gap-1 tabular-nums">
                {scene.acting.map((p, i) => (
                  <li key={p.n} className="grid grid-cols-[minmax(0,1fr)_88px_64px] gap-2">
                    <span>{i + 1}. {p.short}</span>
                    <span className="text-secondary">
                      {grounded ? "acts" : `${Math.round(respondProbability(p, true, scene.acting.length + scene.skipped.length - 1) * 100)}% to act`}
                    </span>
                    {turnsSoFar(p)}
                  </li>
                ))}
                {scene.skipped.map((p) => (
                  <li key={p.n} className="grid grid-cols-[minmax(0,1fr)_88px_64px] gap-2 text-[var(--tense)]">
                    <span>{p.short}</span>
                    <span>no turn</span>
                    {turnsSoFar(p)}
                  </li>
                ))}
              </ol>
            </div>
          ))}
        </div>
      </div>
    </Widget>
  );
}
