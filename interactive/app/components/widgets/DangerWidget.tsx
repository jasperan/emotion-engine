"use client";

import { useState } from "react";
import { dangerCost } from "../../lib/engine.ts";
import { LineChart, Slider, Widget } from "./parts";

const STEPS = 8;
/** Where the lines end, in percent. The rest is room for the labels on a phone. */
const END = 58;
const tenths = (value: number) => (Math.round(value * 10) / 10).toString();

export default function DangerWidget() {
  const [hazard, setHazard] = useState(7);
  const health = (grounded: boolean) =>
    Array.from({ length: STEPS + 1 }, (_, step) => Math.max(0, 10 - step * dangerCost(hazard, grounded)));
  const line = (values: number[]) => values.map((v, step): [number, number] => [(step / STEPS) * END, 100 - v * 10]);
  const now = health(true);
  const older = health(false);

  return (
    <Widget
      tryThis="Set the hazard to 10: eight steps in the water leave a healthy person with 2 health. Somebody who starts at 6, like Elena, would be out cold after six."
      sources={["emotionsim/simulation/engine.py"]}
      note="Assumes the hazard stays put. In grounded mode nothing gives health back. In the older default a first aid kit or medical supplies in the place give back half a point per step, which is left out here."
    >
      <div className="grid gap-8 md:grid-cols-[320px_minmax(0,1fr)] md:gap-12">
        <div className="grid gap-4 content-start">
          <Slider label="Hazard level" min={2} max={10} value={hazard} onChange={setHazard} />
          <p aria-live="polite">
            <span className="font-display text-5xl tabular-nums">{tenths(dangerCost(hazard, true))}</span>
            <span className="text-secondary"> health lost per step</span>
          </p>
          <p className="hint">The older default takes {(Math.round(dangerCost(hazard, false) * 100) / 100).toString()} instead.</p>
        </div>
        <LineChart
          label={`Health of somebody who stays in danger for ${STEPS} steps at hazard ${hazard}: ${tenths(now[STEPS])} in grounded mode, ${tenths(older[STEPS])} in the older default`}
          ticks={[{ y: 0, text: "10" }, { y: 50, text: "5" }, { y: 100, text: "0" }]}
          lines={[{ points: line(older), tone: "quiet" }, { points: line(now), tone: "strong" }]}
          marks={[
            { x: END, y: 100 - older[STEPS] * 10, text: `older ${tenths(older[STEPS])}` },
            { x: END, y: 100 - now[STEPS] * 10, text: `grounded ${tenths(now[STEPS])}`, strong: true },
          ]}
          caption={`Health over ${STEPS} steps in the same place`}
        />
      </div>
    </Widget>
  );
}
