import type { ReactNode } from "react";
import DistrictMap from "./components/DistrictMap";
import ReplaySection, { hasReplay } from "./components/ReplaySection";
import {
  BigFiveWidget,
  CognitiveEngineWidget,
  DangerWidget,
  EmotionContagionWidget,
  OpinionDynamicsWidget,
  PerceptionWidget,
  ReplyWidget,
  RumorWidget,
  ScalingWidget,
  SceneDirectorWidget,
} from "./components/widgets";
import { Mode, StressKey } from "./components/widgets/parts";
import { CAST } from "./lib/riverside.ts";

const GITHUB = "https://github.com/jasperan/emotion-engine";

const NAV = [
  ...(hasReplay ? [["replay", "Replay"]] : []),
  ["modes", "Two modes"],
  ["perception", "Senses"],
  ["messages", "Answers"],
  ["scenes", "Turns"],
  ["danger", "Danger"],
  ["tick", "One step"],
  ["emotion", "Panic"],
  ["opinion", "Opinions"],
  ["scaling", "Crowds"],
  ["personality", "Traits"],
  ["cognitive", "Plans"],
  ["rumor", "Rumors"],
];

/** What differs, grounded mode first. */
const MODES: [string, ReactNode, ReactNode][] = [
  ["Where you get it", <><code>emotionsim whatif</code> always, <code>emotionsim run --grounded</code>, and new runs in the dashboard and the terminal client</>, <><code>emotionsim run</code> on its own</>],
  ["What a person knows", "What they can see and hear from where they stand", "Everything: every place, and where everybody is"],
  ["What the environment knows", "The situation, the hazard and the places, not who is where", "The hazard, the places and the last few messages"],
  ["Model calls per turn", "One", "One to three: think, plan, act. Every fifth step one more, to sum up"],
  ["Who acts", "Everybody, once per step", "At most three per place, if they beat the odds"],
  ["Who goes first", "Drawn from the seed, new every step", "The most extraverted, then cast order"],
  ["Who hears you", "People in the same place and next door", "Everybody"],
  ["Helping somebody", "Calms them, earns trust, and they come along if you move", "Is logged and changes nothing"],
  ["A step in danger", "Costs up to 1 health of 10", "Costs up to 0.3 health of 10"],
  ["Getting health back", "Never", "Half a point per step next to a first aid kit or medical supplies"],
  ["The hazard level", "Moves by at most 2 of 10 per step", "Is whatever the model says"],
  ["The seed", "Fixes the engine’s dice and is passed to the model", "Fixes the engine’s dice only"],
];

const STEPS: [string, string][] = [
  ["The environment moves on", "One model call. It reads the situation, the hazard level, the places and what it told before. It is not told where anybody is, so the disaster does not react to people. It says what people see and hear, sets the hazard level and lists the places in danger. A place in danger stays in danger."],
  ["Danger costs health", "Plain arithmetic: whoever stands in one of those places loses a tenth of the hazard level. Nothing gives health back. At 0 health a person takes no more turns, but others can still move them."],
  ["People act, place by place", "One model call each, one after another in an order drawn from the seed, so the second speaker has heard the first."],
  ["The engine decides what happens", "After each answer. You can walk to a neighboring place, and help somebody who is with you. You change place once per step, on foot or led by somebody. If you are led somewhere before your own turn, you are told that you cannot go further in this step."],
  ["Stress spreads, opinions shift", "Between people who ended up in the same place, by the arithmetic further down."],
  ["The step is saved", "Places, health, stress, speech and private thoughts. That is what a replay reads."],
];

const OPT_IN: [string, string][] = [
  ["GROUNDED_AGENTS_ENABLED", "Grounded mode for every run that does not say which mode it wants"],
  ["DYNAMIC_SPAWNING_ENABLED", "Evacuees arrive during the run and exhausted people leave"],
  ["RUMOR_DISTORTION_ENABLED", "Retold messages arrive garbled. Older default only"],
  ["THEORY_OF_MIND_ENABLED", "People keep beliefs about what the others want. Only the older default shows them to the model"],
  ["EMOTION_DIMENSIONS_ENABLED", "Mood gets two numbers, pleasant or not and tense or calm. Only the older default shows them to the model"],
];

export default function Home() {
  return (
    <>
      <a href="#main-content" className="skip-link">Skip to main content</a>

      <nav className="sticky top-0 z-50 bg-background border-b border-border" aria-label="Sections">
        <div className="page-shell site-nav flex items-center gap-1 h-12">
          <a href="#top" className="font-display font-medium mr-4">EmotionSim</a>
          {NAV.map(([id, label]) => (
            <a key={id} href={`#${id}`} className="nav-link">{label}</a>
          ))}
        </div>
      </nav>

      <header id="top" className="page-shell py-12 lg:py-20 grid gap-12 lg:grid-cols-[minmax(0,1fr)_520px] lg:gap-16 lg:items-center">
        <div>
          <h1 className="font-display text-[40px] md:text-[56px] font-medium leading-[1.05] tracking-[-0.02em] mb-6 text-balance">
            Ten people, one flood, and the rules between them
          </h1>
          <p className="text-[17px] text-secondary leading-relaxed max-w-[52ch]">
            EmotionSim puts a group of people in a disaster. A language model plays every one of them, and the
            environment too: it says how bad the flood gets and which places are in danger. The engine&apos;s own
            rules settle the rest: who can hear whom, whether a rescue works, what danger costs, how panic
            spreads. Work those by hand here, with the engine&apos;s formulas and its cast.
          </p>
          <div className="flex flex-wrap items-center gap-x-6 gap-y-4 mt-8">
            <a href={hasReplay ? "#replay" : "#perception"} className="button-main">
              {hasReplay ? "Watch a recorded run" : "See what Victor can see"}
            </a>
            <a href={GITHUB} className="text-link">Source on GitHub</a>
          </div>
        </div>

        <figure>
          <DistrictMap people={CAST} />
          <figcaption className="mt-6">
            <ol className="grid grid-cols-2 gap-x-6 gap-y-1 text-sm mb-4">
              {CAST.map((p) => (
                <li key={p.n} className="flex gap-2">
                  <span className="text-muted tabular-nums w-5 text-right">{p.n}</span>
                  <span>{p.short}</span>
                  <span className="ml-auto text-muted tabular-nums">{p.stress_level}</span>
                </li>
              ))}
            </ol>
            <StressKey />
            <p className="hint mt-3">
              The Rising Flood scenario before its first step: eight written people, two numbered copies, and
              their starting stress
            </p>
          </figcaption>
        </figure>
      </header>

      <main id="main-content" className="page-shell pb-24" tabIndex={-1}>
        <ReplaySection />

        <section id="modes" className={hasReplay ? "section" : "section !mt-0"}>
          <Mode of="both" />
          <h2>The same cast, two ways to run it</h2>
          <p>
            Grounded mode is the one to use. The older default came first and stays the default of{" "}
            <code>emotionsim run</code>, so that seeded runs people already have still come out the same. Every
            section below says which of the two it describes.
          </p>
          <dl className="compare">
            <div className="font-medium">
              <dt><span className="sr-only">What differs</span></dt>
              <dd className="!text-[var(--accent)]">Grounded mode</dd>
              <dd className="!text-[var(--tense)]">Older default</dd>
            </div>
            {MODES.map(([what, grounded, older]) => (
              <div key={what}>
                <dt>{what}</dt>
                <dd>{grounded}</dd>
                <dd>{older}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section id="perception" className="section">
          <Mode of="grounded" />
          <h2>People know what they can see and hear</h2>
          <p>
            Before a person decides, the engine writes down what they could know: the place, who is with them,
            who and how safe it is next door, what was said within earshot. Nothing else reaches the model, apart
            from who they are, what they want and how they feel. Press a person to read the scene through their eyes.
          </p>
          <PerceptionWidget />
        </section>

        <section id="messages" className="section">
          <Mode of="grounded" />
          <h2>One answer, eight fields</h2>
          <p>
            The model decides once per person and step. Its answer holds a private <code>thought</code>, a place
            to <code>move_to</code>, somebody the person <code>helps</code>, the <code>action</code> in words,{" "}
            <code>speech</code>, an <code>emotion</code>, a <code>stress_level</code> and a <code>plan</code> for
            later. The engine then decides what of that happens. You can only help somebody who is with you. If
            you help and move, they come along. Nobody changes place twice in a step.
          </p>
          <ReplyWidget />
          <p className="!mt-6">
            The older default asks for the same fields without <code>helps</code> and <code>plan</code>.
          </p>
        </section>

        <section id="scenes" className="section">
          <Mode of="both" />
          <h2>Everybody gets a turn, or only three</h2>
          <p>
            People in the same place act one after another. In grounded mode everybody acts once per step, in an
            order drawn from the seed: it changes every step and no trait decides it. The older default starts
            with the most extraverted, goes on in cast order and stops after three. Those three still have to
            beat their{" "}
            <a className="text-link" href="#personality">chance of acting</a>.
          </p>
          <SceneDirectorWidget />
        </section>

        <section id="danger" className="section">
          <Mode of="grounded" />
          <h2>Standing in danger costs health</h2>
          <p>
            The model says which places are in danger and how high the hazard is. What that does to people is
            arithmetic: each step in such a place takes a tenth of the hazard level, so 1 health of 10 at hazard
            10. A place in danger stays in danger, and lost health does not come back.
          </p>
          <DangerWidget />
        </section>

        <section id="tick" className="section">
          <Mode of="grounded" />
          <h2>One step, in order</h2>
          <p>
            Ten people and the environment make 11 model calls per step, so 8 steps take 88. After the last step{" "}
            <code>run</code> asks the model for its opinion of the run. <code>whatif</code> does not: it only counts.
          </p>
          <ol className="mt-8 border-t border-border">
            {STEPS.map(([title, text], i) => (
              <li key={title} className="grid grid-cols-[24px_minmax(0,1fr)] md:grid-cols-[24px_256px_minmax(0,1fr)] gap-x-4 gap-y-1 py-4 border-b border-border">
                <span className="text-muted tabular-nums">{i + 1}</span>
                <h3 className="font-medium">{title}</h3>
                <p className="col-start-2 md:col-start-3 text-secondary leading-7">{text}</p>
              </li>
            ))}
          </ol>
          <p className="!mt-6">
            The older default goes through the same six, with the differences in{" "}
            <a className="text-link" href="#modes">the table above</a>.
          </p>
        </section>

        <section id="emotion" className="section">
          <Mode of="both" />
          <h2>Panic travels better than calm</h2>
          <p>
            After everyone has acted, stress leaks between people at the same location. Extraverts give off
            more, neurotic people take in more, and calm works at half strength. A gap under 2 does nothing,
            and pulls that add up to less than half a point are dropped.
          </p>
          <EmotionContagionWidget />
          <p className="!mt-6">
            Stress then feeds back. It raises a person&apos;s odds of acting, changes what the model is told
            about them, and changes how the others see them.
          </p>
        </section>

        <section id="opinion" className="section">
          <Mode of="both" />
          <h2>Opinions barely move, and only on certain words</h2>
          <p>
            The engine looks for topic words in what people say, counts words for and against, and shifts every
            listener a little towards the speaker. In grounded mode only people in the same place count as listeners. It is a measurement: nobody&apos;s opinions are shown back to
            the model.
          </p>
          <OpinionDynamicsWidget />
        </section>

        <section id="scaling" className="section">
          <Mode of="both" />
          <h2>A crowd without a model</h2>
          <p>
            Set <code>MAX_LLM_AGENTS_PER_STEP=4</code> and only the first four people to act each step reach the
            model. Everyone after them follows this table instead: six things to do, weighted by personality.
          </p>
          <ScalingWidget />
        </section>

        <section id="personality" className="section">
          <Mode of="both" />
          <h2>A trait is a number, then a sentence</h2>
          <p>
            Everyone has five personality traits and a few habits, scored 1 to 10. In both modes some of them
            pick sentences for the model to read. In the older default others also feed formulas: how likely a
            person is to act, how long a plan can be, how soon they give up. For people played by the model,
            openness and agreeableness never touch a formula at all.
          </p>
          <BigFiveWidget />
        </section>

        <section id="cognitive" className="section">
          <Mode of="older" />
          <h2>Thinking is expensive, so plans are kept</h2>
          <p>
            Someone without a plan costs three model calls: think, plan, act. Someone with one only acts. After
            each turn plain code checks for progress, and every fifth step one more call sums up the lessons.
          </p>
          <CognitiveEngineWidget />
          <p className="!mt-6">
            Only changing place counts as progress, so a doctor who stays to treat people looks stuck and has to
            plan again. Grounded mode has no separate plan to drop: one sentence of it is part of every answer.
          </p>
        </section>

        <section id="rumor" className="section">
          <Mode of="older" />
          <h2>How a warning becomes a rumor</h2>
          <p>
            With <code>RUMOR_DISTORTION_ENABLED=true</code>, a message that is passed on loses accuracy with
            every retelling. Words swap places, drop out or turn into their opposite. No dice: the same
            sentence always breaks the same way.
          </p>
          <RumorWidget />
        </section>

        <section id="options" className="section">
          <Mode of="both" />
          <h2>Switches, seeds and silent parts</h2>
          <div className="grid gap-12 md:grid-cols-2 mt-8">
            <div>
              <h3 className="font-medium text-lg mb-3">Off until you switch it on</h3>
              <dl className="grid gap-4 text-secondary leading-7">
                {OPT_IN.map(([setting, effect]) => (
                  <div key={setting}>
                    <dt><code>{setting}</code></dt>
                    <dd>{effect}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <div className="grid gap-8 content-start text-secondary leading-7">
              <div id="negotiation" className="scroll-mt-20">
                <h3 id="trust" className="font-medium text-lg mb-3 text-foreground scroll-mt-20">Built, but silent in a normal run</h3>
                <p>
                  The code can handle proposals, votes, shared tasks and vouching for someone. The reply format has
                  no field for any of them, so none of it happens. That is why the cooperation score stays at 0.5,
                  and why trust stays at 5 unless grounded mode lets people help each other.
                </p>
              </div>
              <div>
                <h3 className="font-medium text-lg mb-3 text-foreground">Same seed, same run?</h3>
                <p>
                  A seed fixes the engine&apos;s own dice. Grounded mode also passes it to the model server, and
                  whether that repeats the answers word for word depends on the server. In the older default the
                  model never sees it, so two runs with the same seed drift apart.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section id="run" className="section">
          <h2>Run the real thing</h2>
          <p>
            From a checkout of the repository. Without a model server or a database it falls back to canned lines
            and a local SQLite file, so this works on any laptop with Python 3.11 or newer.
          </p>
          <pre className="field font-mono !text-sm leading-7 overflow-x-auto mt-6" tabIndex={0}>{`python3 -m venv .venv && source .venv/bin/activate
pip install -e .
emotionsim demo
emotionsim run --scenario "Rising Flood" --max-steps 8 --seed 1 --grounded`}</pre>
        </section>
      </main>

      <footer className="border-t border-border py-8">
        <div className="page-shell flex flex-wrap justify-between gap-4 text-sm text-muted">
          <span>EmotionSim, MIT License</span>
          <a href={GITHUB} className="text-link">github.com/jasperan/emotion-engine</a>
        </div>
      </footer>
    </>
  );
}
