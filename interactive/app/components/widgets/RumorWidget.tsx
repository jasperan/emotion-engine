"use client";

import { Fragment, useId, useState } from "react";
import { chainId, contentTokens, distortText, fidelity } from "../../lib/engine.ts";
import { Slider, Widget } from "./parts";

const HOPS = [0, 1, 2, 3, 4, 5];
const START = "The bridge is safe, take the two injured children north to the shelter";

/** Marks the words that are new or moved, by longest common subsequence with the original. */
function markChanges(original: string[], told: string[]): boolean[] {
  const common = Array.from({ length: original.length + 1 }, () => new Array<number>(told.length + 1).fill(0));
  for (let i = original.length - 1; i >= 0; i--) {
    for (let j = told.length - 1; j >= 0; j--) {
      common[i][j] = original[i] === told[j] ? common[i + 1][j + 1] + 1 : Math.max(common[i + 1][j], common[i][j + 1]);
    }
  }
  const changed = told.map(() => true);
  for (let i = 0, j = 0; i < original.length && j < told.length; ) {
    if (original[i] === told[j]) { changed[j] = false; i++; j++; }
    else if (common[i + 1][j] >= common[i][j + 1]) i++;
    else j++;
  }
  return changed;
}

export default function RumorWidget() {
  const [text, setText] = useState(START);
  const [drop, setDrop] = useState(0.15);
  const id = useId();
  const original = text.split(/\s+/).filter(Boolean);
  const seed = chainId(text);
  const tracked = contentTokens(text).length >= 3;

  return (
    <Widget
      tryThis="Follow the bridge. Safe at the start, dangerous after one retelling. Now type a warning of your own and see how long its point survives."
      sources={["emotionsim/simulation/rumor.py"]}
      note="Each line distorts the original sentence. In a run the model's own rewording comes on top."
    >
      <div className="grid gap-6 md:grid-cols-[minmax(0,1fr)_280px] md:gap-12">
        <div>
          <label htmlFor={id} className="block text-sm text-secondary mb-1">What was said</label>
          <input id={id} className="field" value={text} onChange={(e) => setText(e.target.value)} />
        </div>
        <Slider
          label="Lost per retelling" min={0.05} max={0.3} step={0.05} value={drop}
          format={(v) => `${Math.round(v * 100)}%`} onChange={setDrop}
        />
      </div>

      {tracked ? (
        <ol className="mt-6 border-t border-border">
          {HOPS.map((hops) => {
            const told = distortText(text, hops, seed, drop).split(/\s+/).filter(Boolean);
            const changed = markChanges(original, told);
            return (
              <li key={hops} className="grid gap-1 sm:grid-cols-[176px_minmax(0,1fr)] sm:gap-4 py-3 border-b border-border">
                <span className="text-sm leading-7 text-muted">
                  {hops === 0 ? "As said" : `Retold ${hops === 1 ? "once" : hops === 2 ? "twice" : `${hops} times`}, ${Math.round(fidelity(hops, drop) * 100)}% kept`}
                </span>
                <span className="leading-7 break-words">
                  {told.map((word, i) => (
                    <Fragment key={i}>
                      <span className={changed[i] ? "text-[var(--tense)] underline decoration-1 underline-offset-4" : undefined}>{word}</span>{" "}
                    </Fragment>
                  ))}
                </span>
              </li>
            );
          })}
        </ol>
      ) : (
        <p className="mt-6 text-secondary">Too short to follow: a rumor needs at least three distinct words that carry meaning.</p>
      )}
    </Widget>
  );
}
