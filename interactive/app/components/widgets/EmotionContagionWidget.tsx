"use client";

import { useState } from "react";
import { contagionDelta, contagionPull, contagionStep, DEFAULT_TRUST } from "../../lib/engine.ts";
import { PEOPLE } from "../../lib/riverside.ts";
import { LineChart, Slider, StressKey, Widget, stressColor } from "./parts";

interface Room {
  /** Indexes into PEOPLE. */
  ids: number[];
  /** Stress of each of them after every step so far. */
  history: number[][];
  watched: number;
}

const ROOMS: [string, Room][] = [
  ["One calm person", { ids: [7, 0], history: [[10, 2]], watched: 7 }],
  ["Two calm people", { ids: [7, 0, 5], history: [[10, 2, 2]], watched: 7 }],
  ["A louder panic", { ids: [3, 0, 5, 1], history: [[10, 2, 2, 2]], watched: 0 }],
];
const signed = (value: number, digits = 2) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(digits)}`;

export default function EmotionContagionWidget() {
  const [room, setRoom] = useState(ROOMS[0][1]);
  const [trust, setTrust] = useState(DEFAULT_TRUST);
  const { ids, history, watched } = room;
  const people = ids.map((id) => PEOPLE[id]);
  const now = history[history.length - 1];
  const next = contagionStep(people, now, trust);
  const settled = next.every((stress, i) => stress === now[i]);

  const run = (steps: number) => {
    const grown = [...history];
    for (let i = 0; i < steps; i++) grown.push(contagionStep(people, grown[grown.length - 1], trust));
    setRoom({ ...room, history: grown.slice(-13) });
  };
  const toggle = (id: number) => {
    const at = ids.indexOf(id);
    if (at >= 0 && ids.length <= 2) return;
    const kept = at >= 0 ? ids.filter((other) => other !== id) : [...ids, id];
    const stress = kept.map((other) => (ids.includes(other) ? now[ids.indexOf(other)] : PEOPLE[other].stress_level));
    setRoom({ ids: kept, history: [stress], watched: kept.includes(watched) ? watched : kept[0] });
  };

  const target = ids.indexOf(watched);
  const pulls = people
    .map((from, i) => ({ from, stress: now[i], pull: i === target ? 0 : contagionPull(from, now[i], people[target], now[target], trust) }))
    .filter((_, i) => i !== target);
  const total = pulls.reduce((sum, p) => sum + p.pull, 0);

  return (
    <Widget
      tryThis="Victor is at 10 and calm Sarah is next to him. Run a step: nothing moves. Now press “Two calm people” and run it again. Or go back to one and find the trust at which she is enough."
      sources={["emotionsim/simulation/emotion_contagion.py"]}
      note="Everyone starts at trust 5. By default it stays there; in grounded mode each act of help adds 1. In a run the model also sets a person's stress whenever they act."
    >
      <div className="flex flex-wrap gap-2 mb-6">
        {ROOMS.map(([label, preset]) => (
          <button key={label} type="button" className="btn" aria-pressed={ids.join() === preset.ids.join()} onClick={() => setRoom(preset)}>
            {label}
          </button>
        ))}
      </div>

      <div className="grid gap-8 md:grid-cols-[320px_minmax(0,1fr)] md:gap-12">
        <div>
          <h3>Who is in the room</h3>
          <div className="flex flex-wrap gap-2 mb-6">
            {PEOPLE.map((p, id) => (
              <button key={p.n} type="button" className="btn" aria-pressed={ids.includes(id)} onClick={() => toggle(id)}>{p.short}</button>
            ))}
          </div>
          <div className="grid gap-3">
            {people.map((p, i) => (
              <Slider
                key={p.n}
                label={<><span className="inline-block w-2 h-2 rounded-full mr-2" style={{ background: stressColor(now[i]) }} />{p.short}, stress</>}
                value={now[i]}
                onChange={(value) => setRoom({ ...room, history: [now.map((s, j) => (j === i ? value : s))] })}
              />
            ))}
            <div className="mt-3 pt-3 border-t border-border">
              <Slider label="Trust between them" value={trust} onChange={setTrust} />
            </div>
          </div>
        </div>

        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className="btn btn-primary" onClick={() => run(1)}>Run one step</button>
            <button type="button" className="btn" onClick={() => run(10)}>Run ten</button>
            <p className="text-sm text-secondary ml-1" aria-live="polite">
              {settled ? "Settled: another step changes nothing" : "Still moving"}
            </p>
          </div>
          <Trace history={history} names={people.map((p) => p.short)} watched={target} />
          <StressKey />

          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 mt-8 mb-3">
            <label htmlFor="watched" className="text-[15px] font-medium">Why does this person change?</label>
            <select id="watched" className="field !w-auto" value={watched} onChange={(e) => setRoom({ ...room, watched: Number(e.target.value) })}>
              {ids.map((id) => <option key={id} value={id}>{PEOPLE[id].short}</option>)}
            </select>
          </div>
          <table className="rows">
            <thead>
              <tr><th scope="col">Pulled by</th><th scope="col">At stress</th><th scope="col" className="!text-right !pr-0">Pull</th></tr>
            </thead>
            <tbody>
              {pulls.map(({ from, stress, pull }) => (
                <tr key={from.n}>
                  <td>{from.short}</td>
                  <td>{stress}</td>
                  <td className="text-right !pr-0">{pull === 0 ? "too close to matter" : signed(pull)}</td>
                </tr>
              ))}
              <tr>
                <td className="!text-foreground" colSpan={2}>Together, rounded, at most 2 either way</td>
                <td className="text-right !pr-0 !text-foreground whitespace-nowrap">
                  {signed(total)} gives {signed(contagionDelta(total), 0)}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </Widget>
  );
}

function Trace({ history, names, watched }: { history: number[][]; names: string[]; watched: number }) {
  const x = (step: number) => (step / 12) * 60;
  const y = (stress: number) => ((10 - stress) / 9) * 100;
  const last = history[history.length - 1];
  const ends = [...new Set(last)].map((stress) => ({ stress, who: names.filter((_, i) => last[i] === stress) }));

  return (
    <LineChart
      label={`Stress now: ${names.map((name, i) => `${name} ${last[i]}`).join(", ")}`}
      ticks={[10, 7, 4, 1].map((level) => ({ y: y(level), text: String(level) }))}
      lines={names.map((_, i) => ({
        points: history.map((stress, step) => [x(step), y(stress[i])]),
        tone: i === watched ? "strong" : "quiet",
      }))}
      marks={ends.map(({ stress, who }) => ({
        x: x(history.length - 1),
        y: y(stress),
        text: who.length > 2 ? `${who[0]} and ${who.length - 1} more` : who.join(", "),
        strong: last[watched] === stress,
      }))}
    />
  );
}
