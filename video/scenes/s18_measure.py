import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import BENCH, EVAL_RESULTS, TESTS_COLLECTED  # noqa: E402


def to(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


FP = EVAL_RESULTS["fingerprint"][:16]


REAL_CELLS = {("Rising Flood", 1): "35a3f5", ("Rising Flood", 2): "badbfb",
              ("Rising Flood", 3): "75d649", ("Space Station", 1): "a12e21",
              ("Space Station", 2): "640821", ("Space Station", 3): "57a9a3"}


def cell_hash(scn, seed):
    """First 6 hex of the real fingerprint in /tmp/emotion-explainer/runs/eval_results.json."""
    return REAL_CELLS[(scn, seed)]


def box(w, h, color, label, size=30, label_color=None):
    r = RoundedRectangle(corner_radius=0.12, width=w, height=h, stroke_color=color, stroke_width=3,
                         fill_color=PANEL, fill_opacity=1)
    t = T(label, size, label_color or color).move_to(r)
    t.set_z_index(r.z_index + 1)
    return VGroup(r, t)


class S18_Measure(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 5", "Measuring it")
        header = SectionHeader("Part 5 · Measuring it", "eval harness")

        # =====================================================================  b01 stub + matrix
        with self.beat("b01") as b:
            eng = box(2.4, 1.1, ROW, "engine", 32).move_to([-3.9, 0.6, 0])
            llm = box(2.4, 1.1, DOC, "LLM", 32).move_to([2.6, 0.6, 0])
            arrow = Arrow(eng[0].get_right(), llm[0].get_left(), buff=0.15, stroke_width=5,
                          color=MUTED, max_tip_length_to_length_ratio=0.12)
            self.play(FadeIn(header), FadeIn(eng, shift=RIGHT * 0.3), Create(arrow),
                      FadeIn(llm, shift=LEFT * 0.3), run_time=1.5)
            to(b, b.mark("stub"))
            stub = box(2.4, 1.1, MUTED, "stub", 32).move_to(llm)
            line = Mono('always: "We need to move now and stick together!"', 24, DOC)
            if line.width > 11.6:
                line.scale_to_fit_width(11.6)
            line.move_to([0, -1.0, 0])
            self.play(FadeOut(llm), run_time=0.3)
            self.play(FadeIn(stub, scale=0.9), run_time=0.4)
            self.play(Write(line), run_time=1.3)
            self.play(Indicate(stub[1], color=HILITE), run_time=0.8)

            # matrix scaffold lands on the mark; cells fill after it
            XL, XC = -4.0, [-1.2, 1.6, 4.4]
            YH, YR = 1.0, [0.1, -0.9]
            scns = EVAL_RESULTS["scenarios"]
            col_lbls = VGroup(*[T(f"seed {s}", 28, MUTED).move_to([XC[i], YH, 0])
                                for i, s in enumerate(EVAL_RESULTS["seeds"])])
            row_lbls = VGroup(*[T(n, 28, INK).move_to([XL, YR[r], 0]) for r, n in enumerate(scns)])
            cells, hashes = {}, {}
            for r, n in enumerate(scns):
                for c, s in enumerate(EVAL_RESULTS["seeds"]):
                    cells[(r, c)] = RoundedRectangle(corner_radius=0.1, width=2.5, height=0.75,
                                                     stroke_color=FAINT, stroke_width=2.5,
                                                     fill_color=PANEL, fill_opacity=1
                                                     ).move_to([XC[c], YR[r], 0])
                    hashes[(r, c)] = Mono(cell_hash(n, s), 26, INK).move_to([XC[c], YR[r], 0])
            grid = VGroup(*cells.values())
            to(b, b.mark("matrix") - 1.0)
            self.play(FadeOut(VGroup(eng, arrow, stub, line)), run_time=0.5)
            self.play(FadeIn(col_lbls, shift=DOWN * 0.15), FadeIn(row_lbls, shift=RIGHT * 0.15),
                      FadeIn(grid), run_time=0.5)
            to(b, b.mark("matrix"))
            anims = []
            for r in range(2):
                for c in range(3):
                    anims.append(AnimationGroup(
                        cells[(r, c)].animate.set_stroke(PROJ, 3),
                        FadeIn(hashes[(r, c)], scale=0.85)))
            self.play(LaggedStart(*anims, lag_ratio=0.28), run_time=min(2.0, b.remaining() - 0.2))
        matrix = VGroup(col_lbls, row_lbls, grid, *hashes.values())

        # =====================================================================  b02 rolling hash
        with self.beat("b02") as b:
            chip = Chip("Rising Flood · seed 1", ROW, font_size=24).move_to([4.3, 2.4, 0])
            self.play(FadeOut(matrix), FadeIn(chip, shift=DOWN * 0.15), run_time=0.6)
            PITCH = 0.78
            xs = [(i - 4.5) * PITCH for i in range(10)]
            steps, hboxes, down, chain = [], [], [], []
            for i, x in enumerate(xs):
                sq = RoundedRectangle(corner_radius=0.08, width=0.6, height=0.6, stroke_color=ROW,
                                      stroke_width=2.5, fill_color=PANEL, fill_opacity=1
                                      ).move_to([x, 1.05, 0])
                num = T(str(i + 1), 22, ROW).move_to(sq)
                steps.append(VGroup(sq, num))
                hb = RoundedRectangle(corner_radius=0.08, width=0.6, height=0.6,
                                      stroke_color=GRAPH, stroke_width=2.5, fill_color=PANEL,
                                      fill_opacity=1).move_to([x, 0.1, 0])
                hb = VGroup(hb, T("#", 24, GRAPH).move_to(hb))
                hboxes.append(hb)
                down.append(Arrow([x, 0.72, 0], [x, 0.47, 0], buff=0, stroke_width=3, color=MUTED,
                                  max_tip_length_to_length_ratio=0.5, tip_length=0.12))
                if i:
                    chain.append(Arrow([xs[i - 1] + 0.32, 0.1, 0], [x - 0.32, 0.1, 0], buff=0,
                                       stroke_width=3, color=GRAPH, tip_length=0.12,
                                       max_tip_length_to_length_ratio=0.6))
            step_lbl = T("step", 22, MUTED).next_to(steps[0], UP, buff=0.15).align_to(steps[0], LEFT)
            self.play(LaggedStart(*[FadeIn(s, shift=DOWN * 0.1) for s in steps], lag_ratio=0.08),
                      FadeIn(step_lbl), run_time=0.9)
            to(b, b.mark("hash"))
            seq = []
            for i in range(10):
                parts = [Create(down[i]), FadeIn(hboxes[i], scale=0.8)]
                if i:
                    parts.append(Create(chain[i - 1]))
                seq.append(AnimationGroup(*parts))
            self.play(LaggedStart(*seq, lag_ratio=0.75), run_time=4.0)
            h1 = Mono(FP, 32, INK)
            h1.move_to([-0.9, -0.75, 0])
            lbl1 = T("run 1", 24, MUTED).move_to([-5.3, -0.75, 0])
            e_y = h1.get_center()[1]
            into = VGroup(
                Line([xs[-1], -0.23, 0], [xs[-1], e_y, 0], stroke_color=GRAPH, stroke_width=3),
                Arrow([xs[-1], e_y, 0], [h1.get_right()[0] + 0.15, e_y, 0], buff=0,
                      stroke_width=3, color=GRAPH, tip_length=0.14))
            to(b, b.at_word("step", 2) - 0.2)
            self.play(FadeIn(h1, shift=DOWN * 0.15), FadeIn(lbl1), Create(into), run_time=0.9)

            to(b, b.mark("twice"))
            h2 = Mono(FP, 32, INK).move_to([-0.9, -1.6, 0])
            lbl2 = T("run 2", 24, MUTED).move_to([-5.3, -1.6, 0])
            self.play(FadeIn(h2, shift=UP * 0.15), FadeIn(lbl2), run_time=0.7)
            pair = [AnimationGroup(Indicate(h1[i], color=PROJ, scale_factor=1.3),
                                   Indicate(h2[i], color=PROJ, scale_factor=1.3))
                    for i in range(len(FP))]
            self.play(LaggedStart(*pair, lag_ratio=0.5), run_time=min(2.4, b.until("ok") - 0.7))
            self.play(h1.animate.set_color(PROJ), h2.animate.set_color(PROJ), run_time=0.3)

            to(b, b.mark("ok"))
            ok = Mono(f"Determinism: OK ({EVAL_RESULTS['runs']} runs, "
                      f"{EVAL_RESULTS['violations']} violations)", 28, PROJ).move_to([0, -2.6, 0])
            stamp = Stamp("DETERMINISTIC", PROJ, size=30).move_to([4.4, -1.6, 0])
            self.play(Write(ok), run_time=1.3)
            self.play(FadeIn(stamp, scale=1.6), run_time=0.6)
        stage2 = Group(chip, step_lbl, *steps, *hboxes, *down, *chain, h1, h2, lbl1, lbl2, into,
                       ok, stamp)

        # =====================================================================  b03 metrics
        M = EVAL_RESULTS["metrics"]
        rows = [("cooperation", "0.5", "cooperation", 1),
                ("distinct speakers", str(M["distinct speakers"]), "distinct", 1),
                ("action types", str(M["action types"]), "action", 1),
                ("super-spreaders", str(M["super-spreaders"]), "super-spreaders", 1),
                ("opinion anchors", str(M["opinion anchors"]), "opinion", 1),
                ("opinion spread", f"{M['opinion spread']:.3f}", "opinion", 2)]
        with self.beat("b03") as b:
            self.play(FadeOut(stage2), run_time=0.6)
            cap0 = T("Rising Flood · seed 1 · stub LLM", 24, MUTED).move_to([0, 2.35, 0])
            self.play(FadeIn(cap0, shift=DOWN * 0.15), run_time=0.4)
            ys = [1.55 - 0.6 * i for i in range(6)]
            labels, values = [], []
            for (name, val, _, _), y in zip(rows, ys):
                lab = T(name, 30, INK)
                lab.move_to([-0.35 - lab.width / 2, y, 0])
                v = Mono(val, 28, ROW)
                v.move_to([0.35 + v.width / 2, y, 0])
                labels.append(lab)
                values.append(v)
            spine = Line([0, ys[0] + 0.3, 0], [0, ys[-1] - 0.3, 0], stroke_color=FAINT, stroke_width=2)
            self.play(Create(spine), run_time=0.01)
            for (name, val, word, occ), lab, v in zip(rows, labels, values):
                to(b, b.at_word(word, occ))
                self.play(FadeIn(lab, shift=RIGHT * 0.2), FadeIn(v, shift=LEFT * 0.2), run_time=0.5)

            to(b, b.mark("flat"))
            cap = T("stub LLM: same answer every time", 26, MUTED).move_to([0, -2.5, 0])
            self.play(Indicate(labels[2], color=HILITE, scale_factor=1.12),
                      Indicate(labels[1], color=HILITE, scale_factor=1.12),
                      Indicate(labels[0], color=HILITE, scale_factor=1.12),
                      FadeIn(cap, shift=UP * 0.15), run_time=1.2)
            to(b, b.at_word("repeatability"))
            ul = Line([-3.6, -1.9, 0], [3.6, -1.9, 0], stroke_color=HILITE, stroke_width=5)
            self.play(Create(ul), run_time=0.8)
        stage3 = Group(cap0, spine, *labels, *values, cap, ul)

        # =====================================================================  b04 benchmark
        with self.beat("b04") as b:
            self.play(FadeOut(stage3), run_time=0.6)
            lines = ["$ benchmark_gemma.py",
                     "agents      " + str(BENCH["agents"]),
                     "steps       " + str(BENCH["steps"]),
                     "model       gemma3:270m",
                     "requests    " + str(BENCH["requests"]),
                     "generated   " + f"{BENCH['generated']:,} tokens",
                     "wall time   " + f"{BENCH['seconds']:.2f} s",
                     "throughput  " + f"{BENCH['tok_s']:.2f} tok/s"]
            term = Terminal(lines, width=7.6, title="benchmark", font_size=26)
            term.move_to([0, -0.3, 0])
            grp = [term.line(i) for i in range(len(lines))]
            for g in grp[1:]:
                g.set_opacity(0)
            self.play(FadeIn(term, shift=UP * 0.2), run_time=0.8)

            def reveal(i, rt=0.4):
                return grp[i].animate.set_opacity(1)

            to(b, b.mark("bench"))
            self.play(reveal(1), run_time=0.35)
            to(b, b.at_word("step"))
            self.play(reveal(2), run_time=0.35)
            to(b, b.at_word("gemma"))
            self.play(reveal(3), run_time=0.35)
            to(b, b.mark("nums"))
            self.play(reveal(4), run_time=0.35)
            to(b, b.at_word("eight"))
            self.play(reveal(5), run_time=0.35)
            to(b, b.at_word("forty-two"))
            self.play(reveal(6), run_time=0.35)
            to(b, b.at_word("seconds") - 0.1)
            self.play(reveal(7), run_time=0.35)

        # =====================================================================  b05 tests
        with self.beat("b05") as b:
            self.play(FadeOut(term), run_time=0.6)
            tr = ValueTracker(0)
            num = DecimalNumber(0, num_decimal_places=0, font_size=130, color=PROJ)
            num.add_updater(lambda m: m.set_value(tr.get_value()).move_to([0, 0.3, 0]))
            num.set_value(0).move_to([0, 0.3, 0])
            lab = T("tests collected", 36, MUTED).move_to([0, -1.2, 0])
            self.play(FadeIn(num), FadeIn(lab, shift=UP * 0.15), run_time=0.6)
            to(b, b.mark("tests"))
            self.play(tr.animate.set_value(TESTS_COLLECTED), run_time=1.2, rate_func=smooth)
            num.clear_updaters()
            b.wait(max(0.0, b.remaining() - 0.3))
            self.play(FadeOut(num), FadeOut(lab), FadeOut(header), run_time=0.5)
