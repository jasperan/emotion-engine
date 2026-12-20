import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import FLOOD_RUN  # noqa: E402


def at(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


def arc_below(p0, p1, depth):
    """Dashed HILITE link dipping below two points."""
    c = CubicBezier(p0, p0 + DOWN * depth, p1 + DOWN * depth, p1)
    c.set_stroke(HILITE, 2.5)
    return DashedVMobject(c, num_dashes=28, dashed_ratio=0.55)


class S12_FloodSetup(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 4", "Two runs, step by step")

        board = RunBoard("flood")
        board.place(0)
        g = board.graph
        header = SectionHeader("Part 4 · Run 1", "Rising Flood")
        header.to_corner(UL, buff=0.45)

        # ---------------------------------------------------------------- b01
        with self.beat("b01") as b:
            self.play(FadeIn(header, shift=DOWN * 0.2),
                      Create(g.edge_group, lag_ratio=0.15),
                      LaggedStart(*[FadeIn(n, scale=0.9) for n in g.node_group], lag_ratio=0.12),
                      run_time=b.until("run"))

            def chip(text, color=DOC):
                return Chip(text, color=color)

            c_seed, c_steps, c_model, c_gpu = (chip("seed 42"), chip("10 steps"), chip("Qwen3.5-4B"),
                                               chip("vLLM · 1 GPU"))
            row1 = VGroup(c_seed, c_steps, c_model).arrange(RIGHT, buff=0.22)
            row1.move_to([6.55 - row1.width / 2, 3.2, 0])
            c_gpu.move_to([6.55 - c_gpu.width / 2, 2.55, 0])
            wall = Mono("343 s wall clock", size=20, color=MUTED).move_to([c_gpu.get_left()[0] - 0.2 - 1.2, 2.55, 0])
            # (wall label sits left of the GPU chip, right-aligned against it)
            wall.next_to(c_gpu, LEFT, buff=0.25)
            b.wait_until("run")
            self.play(FadeIn(c_seed, shift=DOWN * 0.2), run_time=0.5)
            at(b, b.at_word("ten"))
            self.play(FadeIn(c_steps, shift=DOWN * 0.2), run_time=0.5)
            at(b, b.at_word("Chwen"))
            self.play(FadeIn(c_model, shift=DOWN * 0.2), run_time=0.5)
            b.wait_until("gpu")
            self.play(FadeIn(c_gpu, shift=DOWN * 0.2), run_time=0.5)
            self.play(FadeIn(wall, shift=DOWN * 0.2), run_time=0.5)
            at(b, 12.9)
            self.play(FadeOut(VGroup(row1, c_gpu, wall)), run_time=0.5)
            self.play(FadeIn(board.hud, shift=DOWN * 0.15), run_time=b.remaining() if b.remaining() > 0.3 else 0.3)

        # ---------------------------------------------------------------- b02
        with self.beat("b02") as b:
            pulses = []
            for k in ("street", "flooded_house", "bridge"):
                box = g.boxes[k].copy().set_fill(opacity=0).set_stroke(HOT, 8)
                pulses.append(ShowPassingFlash(box, time_width=1.0, run_time=0.9))
            self.play(AnimationGroup(
                LaggedStart(*pulses, lag_ratio=0.85),
                Succession(Wait(1.0), Indicate(board.hud_fields["hazard"], run_time=1.0)),
            ), run_time=2.4)
            at(b, b.at_word("flash"))
            chips = []

            def event_chip(text, pos):
                c = Chip(text, color=DOC).move_to(pos)
                chips.append(c)
                return c

            c1 = event_chip("flash flood warning", [-4.3, -1.75, 0])
            self.play(FadeIn(c1, shift=UP * 0.15), run_time=0.5)
            at(b, b.at_word("power"))
            c2 = event_chip("power out", [-4.3, -2.5, 0])
            self.play(FadeIn(c2, shift=UP * 0.15), run_time=0.5)
            at(b, b.at_word("calling"))
            c3 = event_chip("calling for help", [5.2, -2.95, 0])
            a3 = Arrow(c3.get_top() + LEFT * 0.6, g.boxes["flooded_house"].get_bottom() + RIGHT * 1.0,
                       buff=0.05, color=DOC, stroke_width=3, max_tip_length_to_length_ratio=0.5)
            self.play(FadeIn(c3, shift=UP * 0.15), GrowArrow(a3), run_time=0.6)
            at(b, b.at_word("bridge"))
            c4 = event_chip("bridge under stress", [5.1, -0.75, 0])
            a4 = Arrow(c4.get_top() + LEFT * 0.5, g.boxes["bridge"].get_bottom() + RIGHT * 0.5,
                       buff=0.05, color=DOC, stroke_width=3, max_tip_length_to_length_ratio=0.3)
            self.play(FadeIn(c4, shift=UP * 0.15), GrowArrow(a4), run_time=0.6)
            event_group = VGroup(c1, c2, c3, a3, c4, a4)

        # ---------------------------------------------------------------- b03
        with self.beat("b03") as b:
            self.play(FadeOut(event_group), run_time=0.5)
            order = ["Sarah", "Marcus", "Elena", "Jake", "Aisha", "Bobby", "Mei-Lin", "Victor",
                     "Sarah #9", "Marcus #10"]
            self.play(LaggedStart(*[FadeIn(board.token(n), scale=0.5) for n in order], lag_ratio=0.2),
                      run_time=2.4)
            b.wait_until("dupes")
            pos = board.positions(0)
            rings = VGroup(*[Circle(radius=0.34, stroke_color=HILITE, stroke_width=4)
                             .move_to(board.token(n).circle.get_center()) for n in ("Sarah #9", "Marcus #10")])
            self.play(LaggedStart(*[Create(r) for r in rings], lag_ratio=0.3), run_time=0.9)
            at(b, b.at_word("Sarah", 1) - 0.3)
            link_s = arc_below(pos["Sarah"] + DOWN * 0.72, pos["Sarah #9"] + DOWN * 0.72, 0.5)
            self.play(Create(link_s), run_time=1.0)
            at(b, b.at_word("Marcus.") - 0.3)
            link_m = arc_below(pos["Marcus"] + DOWN * 0.72, pos["Marcus #10"] + DOWN * 0.72, 0.5)
            self.play(Create(link_m), run_time=1.0)
            b.wait_until("goals")
            frame = RoundedRectangle(corner_radius=0.14, width=4.15, height=1.45, stroke_color=DOC,
                                     stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
            frame.move_to([-6.45 + 2.075, -3.3 + 0.725, 0])
            tag = T("goal 1 of 5", size=SMALL, color=MUTED).move_to(frame.get_top() + DOWN * 0.3)
            tag.align_to(frame, LEFT).shift(RIGHT * 0.25)
            l1 = T("save as many lives as possible,", size=24, color=INK)
            l2 = T("including yourself", size=24, color=INK)
            l1.next_to(tag, DOWN, buff=0.17, aligned_edge=LEFT)
            l2.next_to(l1, DOWN, buff=0.12, aligned_edge=LEFT)
            self.play(FadeIn(frame), FadeIn(tag), run_time=0.6)
            at(b, b.at_word("save"))
            self.play(Write(l1), run_time=min(1.9, max(0.5, b.at_word("including") - b.elapsed() - 0.1)))
            at(b, b.at_word("including"))
            self.play(Write(l2), run_time=max(0.4, min(1.0, b.remaining())))
            goal = VGroup(frame, tag, l1, l2)
            dupes = VGroup(rings, link_s, link_m)

        # ---------------------------------------------------------------- b04
        with self.beat("b04") as b:
            self.play(FadeOut(goal), FadeOut(dupes), run_time=0.8)

            def underline(field):
                ln = Line(field.get_corner(DL) + DOWN * 0.08, field.get_corner(DR) + DOWN * 0.08,
                          color=HILITE, stroke_width=4)
                return ln

            ul_h = underline(board.hud_fields["hazard"])
            ul_s = underline(board.hud_fields["avg stress"])
            ul_r = underline(board.hud_fields["rescued"])
            for mark, key, ul in (("hz", "hazard", ul_h), ("st", "avg stress", ul_s), ("res", "rescued", ul_r)):
                b.wait_until(mark)
                self.play(Indicate(board.hud_fields[key]), Create(ul), run_time=0.9)
            at(b, b.elapsed())
            rest = b.remaining()
            self.play(FadeOut(VGroup(header, g, board.token_group, board.hud, ul_h, ul_s, ul_r)),
                      run_time=max(0.4, min(0.6, rest + 0.2)))
