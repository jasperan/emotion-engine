"use client";

import { useId, useState } from "react";
import { extractTopics, opinionTrace, readStance, type OpinionDials } from "../../lib/engine.ts";
import { LineChart, Slider, Widget } from "./parts";

const MESSAGES = 200;
const DEFAULTS: OpinionDials = { influence: 0.5, bias: 0.5, speed: 0.5, trust: 5 };
const EXAMPLES = [
  ["Hopeful", "We go together, help each other and survive"],
  ["Worried", "The bridge could collapse, it is a risk"],
  ["Off topic", "Please hold my hand"],
];
const twoDigits = (value: number) => value.toFixed(2);
const signed = (value: number) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(2)}`;

export default function OpinionDynamicsWidget() {
  const [text, setText] = useState(EXAMPLES[0][1]);
  const [dials, setDials] = useState(DEFAULTS);
  const id = useId();

  const topics = extractTopics(text);
  const { positive, negative, stance } = readStance(text);
  const speaker = topics.length ? (stance ?? 0) : 0;
  const trace = opinionTrace(speaker, dials, MESSAGES);
  const half = speaker === 0 ? -1 : trace.findIndex((s) => Math.abs(s) >= Math.abs(speaker) / 2);
  const dial = (key: keyof OpinionDials, value: number) => setDials({ ...dials, [key]: value });

  const y = (s: number) => (1 - s) * 50;

  return (
    <Widget
      tryThis="With the engine's default dials, count the messages it takes to win someone halfway. Then push trust to 10 and resistance to 0. Or write a sentence with none of the engine's topic words in it."
      sources={["emotionsim/simulation/opinion_dynamics.py", "emotionsim/simulation/topic_extractor.py"]}
      note="The listener starts with no opinion, as everyone in the built-in scenarios does."
    >
      <label htmlFor={id} className="block text-sm text-secondary mb-1">Someone says, again and again</label>
      <input id={id} className="field" value={text} onChange={(e) => setText(e.target.value)} />
      <div className="flex flex-wrap gap-2 mt-3">
        {EXAMPLES.map(([label, example]) => (
          <button key={label} type="button" className="btn" onClick={() => setText(example)}>{label}</button>
        ))}
      </div>

      <div className="grid gap-8 md:grid-cols-[320px_minmax(0,1fr)] md:gap-12 mt-8">
        <div className="grid gap-3 content-start">
          <Slider label="Trust in the speaker" value={dials.trust} onChange={(v) => dial("trust", v)} />
          <Slider label="Speaker's influence" min={0} max={1} step={0.05} value={dials.influence} format={twoDigits} onChange={(v) => dial("influence", v)} />
          <Slider label="Listener's resistance" min={0} max={1} step={0.05} value={dials.bias} format={twoDigits} onChange={(v) => dial("bias", v)} />
          <Slider label="Listener's reaction speed" min={0} max={1} step={0.05} value={dials.speed} format={twoDigits} onChange={(v) => dial("speed", v)} />
          <button type="button" className="btn justify-self-start" onClick={() => setDials(DEFAULTS)}>Back to the defaults</button>
        </div>

        <div className="min-w-0">
          <div aria-live="polite">
            <p className="text-secondary">
              {!topics.length ? "No topic word in there, so nobody forms an opinion"
                : speaker === 0 ? `About ${topics.join(", ")}, but with no lean either way, so nothing shifts`
                : half < 0 ? `Not halfway after ${MESSAGES} messages`
                : <><span className="font-display text-5xl text-foreground tabular-nums">{half}</span> {half === 1 ? "message" : "messages"} to get halfway</>}
            </p>
          </div>
          <LineChart
            label={`Listener's stance after ${MESSAGES} messages: ${signed(trace[MESSAGES])}`}
            ticks={[{ y: 0, text: "for" }, { y: 50, text: "neutral" }, { y: 100, text: "against" }]}
            lines={[
              ...(speaker !== 0 ? [{ points: [[0, y(speaker)], [100, y(speaker)]] as [number, number][], tone: "guide" as const }] : []),
              { points: trace.map((s, i) => [(i / MESSAGES) * 100, y(s)]), tone: "strong" },
            ]}
            marks={half >= 0 ? [{ x: (half / MESSAGES) * 100, y: y(trace[half]), strong: true }] : []}
            caption={`${MESSAGES} messages`}
          />
          <dl className="border-t border-border text-sm">
            {[
              ["Topics found", topics.join(", ") || "none"],
              ["Words for", positive.join(", ") || "none"],
              ["Words against", negative.join(", ") || "none"],
              ["Speaker's stance", topics.length ? signed(speaker) : "none"],
              [`After ${MESSAGES}`, signed(trace[MESSAGES])],
            ].map(([term, value]) => (
              <div key={term} className="grid grid-cols-[136px_minmax(0,1fr)] gap-4 py-2 border-b border-border">
                <dt className="text-muted">{term}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </Widget>
  );
}
