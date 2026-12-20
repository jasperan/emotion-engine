import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import FLOOD_RUN  # noqa: E402


def follow_ring(tok, color=PROJ, extra=0.1):
    ring = Circle(radius=tok.circle.radius * tok.circle.width / (2 * tok.circle.radius) + extra,
                  stroke_color=color, stroke_width=4)
    ring.set_z_index(3)
    ring.add_updater(lambda m: m.move_to(tok.circle.get_center()))
    ring.move_to(tok.circle.get_center())
    return ring


def trail(p0, p1, color):
    ln = Line(p0, p1, stroke_color=color, stroke_width=5)
    ln.set_z_index(-1)
    return ln


def row_pair(label, value, vcolor, size=40, width=4.2):
    lab = T(label, size=30, color=MUTED)
    val = T(value, size=size, color=vcolor, weight=BOLD)
    lab.move_to(ORIGIN)
    val.move_to(ORIGIN)
    lab.shift(LEFT * (width / 2 - lab.width / 2))
    val.shift(RIGHT * (width / 2 - val.width / 2))
    return VGroup(lab, val)


class S14_FloodVerdict(NarratedScene):
    def construct(self):
        run = FLOOD_RUN
        board = RunBoard("flood")
        board.place(5)
        board.t_step.set_value(5)
        board.t_hazard.set_value(run["hazard"][5])
        board.t_stress.set_value(run["avg_stress"][5])
        header = SectionHeader("Part 4 · Run 1", "steps 6–10")
        g = board.graph
        sarah, sarah9, jake = board.token("Sarah"), board.token("Sarah #9"), board.token("Jake")

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            b.play(FadeIn(board), FadeIn(header), run_time=0.7)
            b.wait_until("h9")
            self.play(*board.move_to_step(6), *board.hud_to_step(6), run_time=0.9)
            self.play(*board.move_to_step(7), *board.hud_to_step(7), run_time=0.9)
            ring = follow_ring(sarah)
            b.wait_until("pillar")
            bub_txt = T("Hold the line!\nHold the line!", size=28, color=INK, slant=ITALIC,
                        line_spacing=0.9)
            bub_box = RoundedRectangle(corner_radius=0.16, width=bub_txt.width + 0.5,
                                       height=bub_txt.height + 0.4, stroke_color=DOC,
                                       stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
            bubble = VGroup(bub_box, bub_txt)
            bub_txt.move_to(bub_box)
            bubble.move_to([-3.5, -2.45, 0])
            attr = T("Sarah · speech · step 6", size=20, color=MUTED).next_to(bubble, UP, buff=0.12)
            attr.align_to(bubble, LEFT)
            tail = Line(bub_box.get_right() + UP * 0.1, sarah.circle.get_center() + DL * 0.3,
                        stroke_color=DOC, stroke_width=2.5)
            tail.set_z_index(-1)
            self.play(Create(ring), FadeIn(bubble, shift=UP * 0.2), FadeIn(attr), Create(tail),
                      run_time=0.8)
            self.play(Indicate(sarah.initials), run_time=0.8)

        # ------------------------------------------------------------------ b02
        with self.beat("b02") as b:
            b.play(FadeOut(bubble), FadeOut(attr), FadeOut(tail), FadeOut(ring), run_time=0.6)
            b.wait_until("jake")
            p0 = jake.circle.get_center().copy()
            p1 = board.positions(8)["Jake"]
            tr1 = trail(p0, p1, PROJ)
            hill = g.boxes["safe_hill"]
            glow = hill.copy().set_fill(opacity=0).set_stroke(PROJ, width=6)
            glow.set_z_index(1)
            self.play(*board.move_to_step(8), *board.hud_to_step(8), Create(tr1),
                      FadeIn(glow), run_time=1.3)
            b.wait_until("back")
            self.play(*board.move_to_step(9), *board.hud_to_step(9), FadeOut(glow), run_time=0.9)
            q0 = jake.circle.get_center().copy()
            q1 = board.positions(10)["Jake"]
            tr2 = trail(q0, q1, HOT)
            self.play(*board.move_to_step(10), *board.hud_to_step(10), Create(tr2), run_time=1.2)

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            ring9 = follow_ring(sarah9)
            b.play(FadeOut(tr1), FadeOut(tr2), Create(ring9), run_time=0.8)
            # sparklines (bottom-left free area)
            x0, x1, y0, y1 = -5.4, -2.0, -3.0, -1.65

            def px(s):
                return x0 + (x1 - x0) * s / 10

            def py(v):
                return y0 + (y1 - y0) * v / 10

            axes = VGroup(Line([x0, y0, 0], [x1, y0, 0], stroke_color=MUTED, stroke_width=2),
                          Line([x0, y0, 0], [x0, y1, 0], stroke_color=MUTED, stroke_width=2))
            guide7 = DashedLine([x0, py(7), 0], [x1, py(7), 0], stroke_color=FAINT, stroke_width=2)
            ylab = VGroup(T("10", size=20, color=MUTED).next_to([x0, py(10), 0], LEFT, buff=0.1),
                          T("7", size=22, color=PROJ, weight=BOLD).next_to([x0, py(7), 0], LEFT, buff=0.1),
                          T("0", size=20, color=MUTED).next_to([x0, py(0), 0], LEFT, buff=0.1))
            xlab = VGroup(T("0", size=20, color=MUTED).next_to([px(0), y0, 0], DOWN, buff=0.06),
                          T("step 10", size=20, color=MUTED).next_to([px(10), y0, 0], DOWN, buff=0.06)
                          .shift(LEFT * 0.35))
            line_s = VMobject(stroke_color=HOT, stroke_width=5)
            line_s.set_points_as_corners([[px(i), py(v), 0] for i, v in enumerate(run["stress"]["Sarah"])])
            line_9 = VMobject(stroke_color=PROJ, stroke_width=3)
            line_9.set_points_as_corners([[px(i), py(v), 0] for i, v in enumerate(run["stress"]["Sarah #9"])])
            line_9.set_z_index(1)
            leg_s = T("Sarah", size=22, color=HOT)
            leg_9 = T("Sarah #9", size=22, color=PROJ)
            leg = VGroup(leg_9, leg_s).arrange(RIGHT, buff=0.5).move_to([(x0 + x1) / 2 - 0.2, -1.35, 0])
            spark = VGroup(axes, guide7, ylab, xlab, leg, line_s, line_9)
            # lead-in motion: calm pulses radiate from the shelter while the axes draw in
            shelter_c = board.graph.center("shelter")
            pulses = [Circle(radius=0.35, stroke_color=PROJ, stroke_width=3).move_to(shelter_c)
                      for _ in range(2)]
            lead = max(0.6, b.until("calm"))
            self.play(*[p.animate.scale(4.0).set_stroke(opacity=0) for p in pulses[:1]],
                      FadeIn(VGroup(axes, guide7, ylab, xlab, leg)),
                      run_time=min(1.2, lead * 0.5))
            if b.until("calm") > 0.5:
                self.play(pulses[1].animate.scale(4.0).set_stroke(opacity=0),
                          run_time=max(0.4, b.until("calm") - 0.05))
            self.remove(*pulses)
            b.wait_until("calm")
            self.play(Create(line_s), Create(line_9), run_time=2.2, rate_func=linear)
            b.wait(b.until_word("seven"))
            self.play(Indicate(ylab[1]), run_time=0.8)
            # same persona link: dashed line behind map nodes/tokens
            link = always_redraw(lambda: DashedLine(
                sarah9.circle.get_center() + RIGHT * 0.35, sarah.circle.get_center() + LEFT * 0.35,
                stroke_color=GRAPH, stroke_width=4, dash_length=0.18).set_z_index(-2))
            lab_same = T("same persona", size=24, color=GRAPH, weight=BOLD)
            lab_same.move_to([-1.0, -0.62, 0])
            b.wait_until("same")
            self.play(Create(link), FadeIn(lab_same), run_time=1.0)
            self.play(Indicate(sarah.initials), Indicate(sarah9.initials), run_time=0.9)

        # ------------------------------------------------------------------ b04
        with self.beat("b04") as b:
            b.play(FadeOut(spark), FadeOut(ring9), FadeOut(link), FadeOut(lab_same), run_time=0.8)
            chip = Chip("> 10 (scale is 0–10)", color=HOT, filled=False, font_size=22)
            chip.move_to([2.6, 2.25, 0])
            hz = board.hud_fields["hazard"]
            hx = hz[1].get_center()[0]
            ptr = VGroup(
                Line([2.0, chip.get_top()[1], 0], [2.0, 3.25, 0]),
                Line([2.0, 3.25, 0], [hx, 3.25, 0]),
                Dot([hx, 3.25, 0], radius=0.06)).set_color(HOT)
            ptr.set_stroke(width=2.5)
            msgs = Mono(f"messages {run['messages']}", size=24, color=MUTED)
            msgs.move_to([-4.6, -2.3, 0])
            b.wait_until("final")
            self.play(FadeIn(chip, shift=DOWN * 0.15), Create(ptr), FadeIn(msgs),
                      Indicate(board.hud_fields["hazard"]), run_time=0.9)
            self.play(Indicate(board.hud_fields["avg stress"]), run_time=0.9)
            b.wait_until("zero")
            resc = board.rescued
            self.play(resc.animate.scale(1.12, about_point=resc.get_right()).set_color(HOT),
                      run_time=0.7)
            for k in range(2):
                self.play(g.boxes["flooded_house"].animate.scale(1.15).set_stroke(HILITE, width=6),
                          rate_func=there_and_back, run_time=0.9)

        # ------------------------------------------------------------------ b05
        with self.beat("b05") as b:
            self.play(FadeOut(board), FadeOut(header), FadeOut(chip), FadeOut(ptr), FadeOut(msgs), run_time=0.9)
            W, H, CY = 5.0, 5.3, -0.05
            lx, rx = -3.1, 3.1

            def panel(cx, color, title):
                box = RoundedRectangle(corner_radius=0.18, width=W, height=H, stroke_color=color,
                                       stroke_width=3, fill_color=PANEL, fill_opacity=1.0)
                box.move_to([cx, CY, 0])
                ttl = T(title, size=36, color=color, weight=BOLD).move_to([cx, CY + H / 2 - 0.5, 0])
                rule = Line([cx - W / 2 + 0.4, CY + H / 2 - 0.9, 0], [cx + W / 2 - 0.4, CY + H / 2 - 0.9, 0],
                            stroke_color=FAINT, stroke_width=2)
                return VGroup(box, ttl, rule)

            left = panel(lx, ROW, "world state")
            right = panel(rx, DOC, "evaluator (LLM)")
            self.play(FadeIn(right), FadeIn(left), run_time=1.0)
            # lead-in: the evaluator "reads the transcript" (real lines, flood_dossier.md steps 1-9)
            snippets = ["Hold your ground, Victor!",
                        "EVERYONE GET OFF THIS BRIDGE!",
                        "Hold the line! Hold the line!",
                        "Clear the channel, now!",
                        "Don't you dare let go!"]
            feed = VGroup(*[T(s_, size=26, color=DOC, slant=ITALIC) for s_ in snippets])
            for ln in feed:
                if ln.width > W - 0.8:
                    ln.scale_to_fit_width(W - 0.8)
            feed.arrange(DOWN, buff=0.28, aligned_edge=LEFT).move_to([rx, CY - 0.4, 0])
            d_read = max(0.6, b.until("score") - 0.45)
            self.play(LaggedStart(*[FadeIn(ln, shift=UP * 0.25) for ln in feed], lag_ratio=0.35),
                      run_time=d_read)
            self.play(FadeOut(feed, shift=UP * 0.4), run_time=0.4)

            rows_r = VGroup(row_pair("overall", "9 / 10", PROJ), row_pair("ethics", "10 / 10", PROJ))
            rows_r.arrange(DOWN, buff=0.45).move_to([rx, CY + 0.7, 0])
            quote = T("“coordinating a precise\nevacuation plan involving\na boat launch”", size=24,
                      color=DOC, slant=ITALIC, line_spacing=0.9).move_to([rx, CY - 1.3, 0])
            attr_r = T("evaluator · run.evaluation", size=20, color=MUTED).move_to([rx, CY - 2.3, 0])
            b.wait_until("score")
            self.play(FadeIn(rows_r[0], shift=UP * 0.15), run_time=0.7)
            self.play(FadeIn(rows_r[1], shift=UP * 0.15), run_time=0.7)
            self.play(FadeIn(quote), FadeIn(attr_r), run_time=0.9)
            rows_l = VGroup(row_pair("rescued", f"{run['rescued']} / {run['at_risk']}", HOT, size=46),
                            row_pair("hazard", str(run["hazard"][10]), HOT),
                            row_pair("avg stress", f"{run['avg_stress'][10]:.1f}", HOT))
            rows_l.arrange(DOWN, buff=0.5).move_to([lx, CY - 0.1, 0])
            b.wait_until("gap")
            self.play(LaggedStart(*[FadeIn(r, shift=UP * 0.15) for r in rows_l], lag_ratio=0.4),
                      run_time=1.6)
            neq = Tx(r"\neq", size=96, color=HOT).move_to([0, CY, 0])
            neq.set_z_index(5)
            self.play(FadeIn(neq, scale=1.6), run_time=0.7)
            self.play(Indicate(neq), run_time=0.8)
            b.wait(max(0.0, b.duration - b.elapsed() - 0.9))
            self.play(FadeOut(VGroup(left, right, rows_l, rows_r, quote, attr_r, neq)), run_time=0.85)
