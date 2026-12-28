import { useId, type CSSProperties, type ReactNode } from "react";
import { stressWord } from "../../lib/engine.ts";
import { PEOPLE, type Person } from "../../lib/riverside.ts";

const REPO = "https://github.com/jasperan/emotion-engine/blob/main/";

const MODES = {
  grounded: "Grounded mode",
  both: "Both modes",
  older: "Older default only",
};

/** Says which mode a section is about. */
export function Mode({ of }: { of: keyof typeof MODES }) {
  return <p className="mode" data-mode={of}>{MODES[of]}</p>;
}

/** The frame every widget shares: something to try, the controls, the Python it copies. */
export function Widget({ tryThis, sources, note, children }: {
  tryThis: ReactNode;
  sources: string[];
  note?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="widget">
      <p className="widget-try">
        <strong>Try this.</strong> {tryThis}
      </p>
      <div className="widget-body">{children}</div>
      <p className="widget-source">
        Same formulas as{" "}
        {sources.map((path, i) => (
          <span key={path}>
            {i > 0 && (i === sources.length - 1 ? " and " : ", ")}
            <a className="text-link" href={REPO + path}>{path}</a>
          </span>
        ))}
        . {note}
      </p>
    </div>
  );
}

export function Slider({ label, value, onChange, min = 1, max = 10, step = 1, format = String }: {
  label: ReactNode;
  value: number;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  step?: number;
  format?: (value: number) => string;
}) {
  const id = useId();
  const fill = { "--fill": `${((value - min) / (max - min)) * 100}%` } as CSSProperties;
  return (
    <div>
      <div className="flex justify-between gap-3 text-sm">
        <label htmlFor={id} className="text-secondary">{label}</label>
        <output htmlFor={id} className="tabular-nums">{format(value)}</output>
      </div>
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        style={fill}
        aria-valuetext={format(value)}
        onChange={(e) => onChange(Number(e.target.value))}
      />
    </div>
  );
}

export function PersonSelect({ label = "Person", value, onChange }: {
  label?: string;
  value: number;
  onChange: (person: Person) => void;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="block text-sm text-secondary mb-1">{label}</label>
      <select id={id} className="field" value={value} onChange={(e) => onChange(PEOPLE[Number(e.target.value) - 1])}>
        {PEOPLE.map((p) => (
          <option key={p.n} value={p.n}>{p.name}</option>
        ))}
      </select>
    </div>
  );
}

/** A line chart whose labels stay readable at any width. Positions are percentages, y counted from the top. */
export function LineChart({ label, ticks, lines, marks = [], caption }: {
  label: string;
  ticks: { y: number; text: string }[];
  lines: { points: [number, number][]; tone: "strong" | "quiet" | "guide" }[];
  marks?: { x: number; y: number; text?: string; strong?: boolean }[];
  caption?: string;
}) {
  return (
    <div className="my-4">
      <div className="chart" role="img" aria-label={label}>
        {ticks.map(({ y, text }) => (
          <div key={text} className="chart-tick" style={{ top: `${y}%` }}><span>{text}</span></div>
        ))}
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          {lines.map(({ points, tone }, i) => (
            <polyline
              key={i}
              className={`chart-${tone}`}
              points={points.map((p) => p.join(",")).join(" ")}
              vectorEffect="non-scaling-stroke"
            />
          ))}
        </svg>
        {marks.map(({ x, y, text, strong }, i) => (
          <div key={i} className="chart-mark" data-strong={strong} style={{ left: `${x}%`, top: `${y}%` }}>{text}</div>
        ))}
      </div>
      {caption && <p className="text-right text-sm text-muted mt-2">{caption}</p>}
    </div>
  );
}

export function Check({ label, checked, onChange }: { label: string; checked: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className="check">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      {label}
    </label>
  );
}

export function stressColor(stress: number): string {
  return `var(--${stressWord(stress)})`;
}

export function StressKey() {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted" aria-label="Stress colours">
      {([["1 to 5", 1], ["6 to 7", 6], ["8 to 10", 8]] as const).map(([range, level]) => (
        <li key={range} className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full" style={{ background: stressColor(level) }} aria-hidden="true" />
          {stressWord(level)}, {range}
        </li>
      ))}
    </ul>
  );
}
