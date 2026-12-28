import { existsSync } from "node:fs";
import { join } from "node:path";
import { Mode } from "./widgets/parts";

/** Checked while the page is built, so a missing file means no nav link and no empty frame. */
export const hasReplay = existsSync(join(process.cwd(), "public", "replay.html"));

export default function ReplaySection() {
  if (!hasReplay) return null;
  const src = `${process.env.NEXT_PUBLIC_BASE_PATH}/replay.html`;
  return (
    <section id="replay" className="section !mt-0">
      <Mode of="grounded" />
      <h2>Watch a recorded run</h2>
      <p>
        A run played back step by step: who was where, what they said and what they kept to themselves.{" "}
        <a className="text-link" href={src}>Open the replay on its own page</a>
      </p>
      <iframe className="replay-frame mt-8" src={src} title="Recorded run" loading="lazy" />
    </section>
  );
}
