"use client";

import { useState } from "react";
import { situation } from "../../lib/engine.ts";
import { DANGER, NEARBY, PEOPLE, PLACES, SCENE, placeName } from "../../lib/riverside.ts";
import DistrictMap from "../DistrictMap";
import { Check, Widget } from "./parts";

/* Both lines were written for this page. In a run the model writes them. */
const NARRATION = "Brown water pushes down the main street. The old bridge groans.";
const SHOUT = "The bridge is going! Get to the shelter!";
const MARCUS = 2;

export default function PerceptionWidget() {
  const [people, setPeople] = useState(PEOPLE);
  const [selected, setSelected] = useState(8);
  const [danger, setDanger] = useState(new Set(DANGER));
  const [shouts, setShouts] = useState(true);
  const [led, setLed] = useState(false);
  const me = people[selected - 1];
  const marcus = people[MARCUS - 1];
  const inSight = [me.location, ...NEARBY[me.location]];

  const toggle = (place: string, on: boolean) => {
    const next = new Set(danger);
    if (on) next.add(place);
    else next.delete(place);
    setDanger(next);
  };

  return (
    <Widget
      tryThis="This is Victor, number 8, on the bridge. He sees the street and the hill; the dashed people are out of his sight. Press “medical station” to put him there: the shout no longer reaches him, and he has no idea the bridge is failing."
      sources={["emotionsim/agents/grounded.py"]}
      note="First step only, and here you can take a place out of danger, which never happens in a run. Later the person also reads their own last three turns, their plan, and what was done to them. The narration and the shout were written for this page."
    >
      <div className="grid gap-8 lg:grid-cols-2">
        <div className="min-w-0">
          <DistrictMap
            people={people}
            danger={danger}
            idle={new Set(people.filter((p) => !inSight.includes(p.location)).map((p) => p.n))}
            selected={selected}
            onPerson={setSelected}
            onPlace={(place) => setPeople(people.map((p) => (p.n === selected ? { ...p, location: place } : p)))}
          />
          <div className="flex flex-wrap items-center justify-between gap-3 mt-4">
            <p className="text-sm text-secondary" aria-live="polite">
              {me.n}, {me.short}, is at the {placeName(me.location)}. Press a place to move them, or a number to be somebody else
            </p>
            <button type="button" className="btn" onClick={() => { setPeople(PEOPLE); setDanger(new Set(DANGER)); setLed(false); }}>Put everyone back</button>
          </div>
          <Check label={`Marcus, number ${MARCUS}, shouts from the ${placeName(marcus.location)}`} checked={shouts} onChange={setShouts} />
          <Check label={`Somebody led ${me.short} here before their turn`} checked={led} onChange={setLed} />
          <fieldset className="mt-4">
            <legend className="text-sm text-secondary mb-1">In danger</legend>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-4">
              {PLACES.map((place) => (
                <Check key={place} label={placeName(place)} checked={danger.has(place)} onChange={(on) => toggle(place, on)} />
              ))}
            </div>
          </fieldset>
        </div>
        <div className="min-w-0">
          <h3>What {me.short} is told</h3>
          <pre className="field font-mono !text-[13px] leading-6 whitespace-pre-wrap break-words">
            {situation(me, people, SCENE, danger, NARRATION, shouts ? { from: marcus, words: SHOUT } : undefined, led)}
          </pre>
        </div>
      </div>
    </Widget>
  );
}
