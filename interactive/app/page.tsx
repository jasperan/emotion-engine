import DistrictMap from "./components/DistrictMap";
import ReplaySection, { hasReplay } from "./components/ReplaySection";
import {
  BigFiveWidget,
  CognitiveEngineWidget,
  EmotionContagionWidget,
  OpinionDynamicsWidget,
  ReplyWidget,
  RumorWidget,
  ScalingWidget,
  SceneDirectorWidget,
} from "./components/widgets";
import { StressKey } from "./components/widgets/parts";
import { CAST } from "./lib/riverside.ts";

const GITHUB = "https://github.com/jasperan/emotion-engine";

const NAV = [
  ...(hasReplay ? [["replay", "Replay"]] : []),
  ["personality", "Traits"],
  ["scenes", "Turns"],
  ["cognitive", "Plans"],
  ["messages", "Replies"],
  ["emotion", "Panic"],
  ["opinion", "Opinions"],
  ["rumor", "Rumors"],
  ["scaling", "Crowds"],
  ["tick", "One step"],
];

const STEPS: [string, string][] = [
  ["The flood acts", "A model plays the environment: it sets the hazard level, names what happens and tells everyone. People in flooded places lose up to 0.3 health."],
  ["People act, place by place", "Up to three turns at each location, one after another, so the second speaker has heard the first."],
  ["Stress spreads", "Between people at the same location, by the arithmetic above."],
  ["Opinions shift", "Every message is scanned for topic words and nudges the people who heard it."],
  ["The step is saved", "Locations, health, stress, speech and private thoughts go to the database, which is what a replay reads."],
];

const OPT_IN: [string, string][] = [
  ["GROUNDED_AGENTS_ENABLED", "People know only what they could see or hear, take turns by who has waited longest, and can help each other. The flood can also strike someone directly"],
  ["RUMOR_DISTORTION_ENABLED", "Retold messages arrive garbled"],
  ["DYNAMIC_SPAWNING_ENABLED", "Evacuees arrive during the run and exhausted people leave"],
  ["THEORY_OF_MIND_ENABLED", "People keep beliefs about what the others want"],
  ["EMOTION_DIMENSIONS_ENABLED", "Mood gets two numbers, pleasant or not and tense or calm"],
];

export default function Home() {
  return (
    <>
      <a href="#main-content" className="skip-link">Skip to main content</a>

      <nav className="sticky top-0 z-50 bg-background border-b border-border" aria-label="Sections">
        <div className="page-shell site-nav flex items-center gap-1 h-12">
          <a href="#top" className="font-display font-medium mr-4">Emotion Engine</a>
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
            Emotion Engine puts a group of people in a disaster and lets a language model decide what each of
            them says and does. The rest is ordinary arithmetic: who gets a turn, how far panic spreads, when a
            plan is dropped. Work it by hand here, with the engine&apos;s own formulas and its own cast.
          </p>
          <div className="flex flex-wrap items-center gap-x-6 gap-y-4 mt-8">
            <a href={hasReplay ? "#replay" : "#personality"} className="button-main">
              {hasReplay ? "Watch a recorded run" : "Start with Victor, number 8"}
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

        <section id="personality" className={hasReplay ? "section" : "section !mt-0"}>
          <h2>A trait is a number, then a sentence</h2>
          <p>
            Everyone has five personality traits and a few habits, scored 1 to 10. Some scores feed formulas:
            how likely a person is to act, how long a plan can be, how soon they give up. Others only pick
            sentences for the model to read. For people played by the model, openness and agreeableness never
            touch a formula at all.
          </p>
          <BigFiveWidget />
        </section>

        <section id="scenes" className="section">
          <h2>Three turns to a place</h2>
          <p>
            Each step, people at the same location share a scene. The most extraverted person goes first, the
            rest follow in cast order, and after three turns the scene is over. Then each of those three still
            has to beat the odds from the last section before the model is asked anything.
          </p>
          <SceneDirectorWidget />
          <p className="!mt-6">
            In a crowded place the default starves the same people every step. Grounded mode, an option you can
            switch on, serves whoever has waited longest and skips the dice.
          </p>
        </section>

        <section id="cognitive" className="section">
          <h2>Thinking is expensive, so plans are kept</h2>
          <p>
            Someone without a plan costs three model calls: think, plan, act. Someone with one only acts. After
            each turn plain code checks for progress, and every fifth step one more call sums up the lessons.
          </p>
          <CognitiveEngineWidget />
          <p className="!mt-6">
            By default, only changing place counts as progress. A doctor who stays to treat people looks stuck
            and has to plan again. In grounded mode any physical act counts.
          </p>
        </section>

        <section id="messages" className="section">
          <h2>What the model may say, and what becomes of it</h2>
          <p>
            A turn ends in a small piece of JSON with six fields: <code>action</code>, <code>speech</code>,{" "}
            <code>thought</code>, <code>emotion</code>, <code>move_to</code> and <code>stress_level</code>.
            Grounded mode adds a seventh, <code>helps</code>. Only speech, movement, stress and help can change
            anything for the others.
          </p>
          <ReplyWidget />
        </section>

        <section id="emotion" className="section">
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
          <h2>Opinions barely move, and only on certain words</h2>
          <p>
            The engine looks for topic words in what people say, counts words for and against, and shifts every
            listener a little towards the speaker. It is a measurement: nobody&apos;s opinions are shown back to
            the model.
          </p>
          <OpinionDynamicsWidget />
        </section>

        <section id="rumor" className="section">
          <h2>How a warning becomes a rumor</h2>
          <p>
            With <code>RUMOR_DISTORTION_ENABLED=true</code>, a message that is passed on loses accuracy with
            every retelling. Words swap places, drop out or turn into their opposite. No dice: the same
            sentence always breaks the same way.
          </p>
          <RumorWidget />
        </section>

        <section id="scaling" className="section">
          <h2>A crowd without a model</h2>
          <p>
            Set <code>MAX_LLM_AGENTS_PER_STEP=4</code> and only the first four people to act each step reach the
            model. Everyone after them follows this table instead: six things to do, weighted by personality.
          </p>
          <ScalingWidget />
        </section>

        <section id="tick" className="section">
          <h2>One step, in order</h2>
          <p>
            A run repeats these five things until it reaches its step limit. The built-in scenarios allow 100.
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

          <div className="grid gap-12 md:grid-cols-2 mt-12">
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
                  A seed fixes the engine&apos;s own dice. It does not fix the model, so by default two runs with
                  the same seed drift apart; only the offline stand-in, which plays back canned lines, repeats
                  itself. Grounded mode also hands the seed to the model server.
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
emotionsim scenarios --create-builtin
emotionsim run --scenario "Rising Flood" --max-steps 10 --seed 42`}</pre>
        </section>
      </main>

      <footer className="border-t border-border py-8">
        <div className="page-shell flex flex-wrap justify-between gap-4 text-sm text-muted">
          <span>Emotion Engine, MIT License</span>
          <a href={GITHUB} className="text-link">github.com/jasperan/emotion-engine</a>
        </div>
      </footer>
    </>
  );
}
