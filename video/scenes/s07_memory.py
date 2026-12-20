import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403

X0, PITCH, CW, SC = -4.55, 0.7, 0.56, 0.13
BASE = -1.0
IMPS14 = [3, 5, 2, 8, 4, 3, 9, 2, 5, 6, 3, 7, 4, 6]
IMPS16 = [4, 2] + IMPS14


def sx(slot):
    return X0 + slot * PITCH


def mem_cell(imp, x, base, color=DOC):
    h = imp * SC
    return Rectangle(width=CW, height=h, stroke_color=color, stroke_width=2, fill_color=color,
                     fill_opacity=0.25).move_to([x, base + h / 2, 0])


def bracket(x0, x1, y, color=MUTED, tick=0.14):
    return VGroup(Line([x0, y, 0], [x1, y, 0], color=color, stroke_width=3),
                  Line([x0, y, 0], [x0, y - tick, 0], color=color, stroke_width=3),
                  Line([x1, y, 0], [x1, y - tick, 0], color=color, stroke_width=3))


class S07_Memory(NarratedScene):
    def at(self, b, t):
        d = t - b.elapsed()
        if d > 0.02:
            b.wait(d)

    def construct(self):
        header = SectionHeader("Part 2 · Inside one mind", "memory")
        baseline = Line([-5.1, BASE, 0], [5.1, BASE, 0], color=FAINT, stroke_width=2)

        # ================================================================== b01: window + summary
        cells = [mem_cell(IMPS16[i], sx(i if i < 14 else i - 2), BASE) for i in range(16)]
        older = T("older", 22, MUTED).move_to([sx(0), BASE - 0.3, 0])
        newest = T("newest", 22, MUTED).move_to([sx(13), BASE - 0.3, 0])
        with self.beat("b01") as b:
            b.play(FadeIn(header, shift=DOWN * 0.2), Create(baseline), run_time=0.9)
            b.play(FadeIn(older), FadeIn(newest), run_time=0.4)
            b.wait_until("window")
            b.play(LaggedStart(*[FadeIn(c, shift=LEFT * 1.2) for c in cells[:14]], lag_ratio=0.08),
                   run_time=1.5)
            # the window slides: two old cells fall off the left, two new ones arrive
            self.at(b, b.at_word("sliding"))
            falling = [c.animate.shift(LEFT * 1.4 + DOWN * 0.8).set_opacity(0) for c in cells[:2]]
            slide = [c.animate.shift(LEFT * 1.4) for c in cells[2:14]]
            b.play(*falling, *slide, LaggedStart(*[FadeIn(c, shift=LEFT * 0.6) for c in cells[14:]],
                                                   lag_ratio=0.3), run_time=0.9)
            self.remove(cells[0], cells[1])
            br = bracket(sx(0) - 0.3, sx(13) + 0.3, BASE + 1.45)
            brl = T("last 50 events", 26, INK).next_to(br, UP, buff=0.12)
            self.at(b, b.at_word("last"))
            b.play(Create(br), FadeIn(brl, shift=DOWN * 0.15), run_time=0.6)
            self.at(b, b.at_word("fifty"))
            self.play(Indicate(brl, color=HILITE), run_time=0.7)

            # summary: five oldest cells collapse into one wider episode card
            b.wait_until("summary")
            old5 = VGroup(*cells[2:7])
            card = Rectangle(width=2.0, height=1.3, stroke_color=GRAPH, stroke_width=3,
                             fill_color=GRAPH, fill_opacity=0.25)
            card.move_to([sx(0) - 0.28 + 1.0 + 0.68, BASE + 0.65, 0])
            slab = T("summary", 24, INK).move_to(card)
            rest = VGroup(*cells[7:])
            self.play(FadeOut(br), FadeOut(brl), ReplacementTransform(old5, card),
                      rest.animate.shift(LEFT * 0.68), run_time=0.9)
            self.play(FadeIn(slab), run_time=0.3)
            chip30 = Chip("every 30 events → 1 summary", GRAPH, font_size=SMALL).move_to([-1.35, BASE + 1.75, 0])
            self.at(b, b.at_word("thirty") + 0.5)
            b.play(FadeIn(chip30, shift=DOWN * 0.15), run_time=0.5)
            self.at(b, b.at_word("episodic"))
            self.play(Indicate(slab, color=HILITE), run_time=0.8)
            stuff1 = [card, slab, rest, chip30, older, newest]

        # ================================================================== b02: score + top 3
        cells2 = [mem_cell(IMPS14[i], sx(i), BASE) for i in range(14)]
        age = lambda i: 13 - i  # noqa: E731
        scores = [IMPS14[i] * 0.98 ** age(i) for i in range(14)]
        top3 = sorted(range(14), key=lambda i: -scores[i])[:3]
        formula = Tx(r"\text{score}", r"=", r"\text{importance}", r"\times", r"0.98^{\,\text{age}}",
                     size=HEADING)
        formula[0].set_color(PROJ)
        formula[2].set_color(DOC)
        formula.move_to([0, 2.2, 0])
        bars = [Rectangle(width=0.3, height=scores[i] * SC, stroke_width=0, fill_color=PROJ, fill_opacity=0.85)
                .move_to([sx(i), BASE - 0.06 - scores[i] * SC / 2, 0]) for i in range(14)]
        score_lab = T("score", 22, PROJ).move_to([0, BASE - 1.45, 0])
        pbox = RoundedRectangle(corner_radius=0.12, width=5.6, height=0.9, stroke_color=DOC, stroke_width=2.5,
                                fill_color=PANEL, fill_opacity=1.0).move_to([0, 1.0, 0])
        ptxt = T("prompt", 26, DOC).move_to(pbox.get_left() + RIGHT * 1.0)
        with self.beat("b02") as b:
            b.play(*[FadeOut(m) for m in stuff1], FadeIn(VGroup(*cells2)), run_time=0.9)
            b.wait_until("score")
            b.play(Write(formula), run_time=1.2)
            self.at(b, b.at_word("importance"))
            self.play(Indicate(formula[2], color=HILITE), run_time=0.7)
            self.at(b, b.at_word("zero"))
            self.play(Indicate(formula[4], color=HILITE), run_time=0.8)
            self.at(b, b.at_word("power"))
            b.play(LaggedStart(*[GrowFromEdge(r, UP) for r in bars], lag_ratio=0.07), FadeIn(score_lab),
                   run_time=1.5)
            b.wait_until("top")
            glow = [cells2[i].animate.set_stroke(HILITE, 4).set_fill(HILITE, 0.5) for i in top3]
            b.play(*glow, FadeIn(pbox), FadeIn(ptxt), run_time=0.5)
            copies = [cells2[i].copy() for i in sorted(top3)]
            self.add(*copies)
            slots = [pbox.get_center() + RIGHT * (0.3 + 0.95 * k) for k in range(3)]
            b.play(LaggedStart(*[cp.animate.scale(0.5).move_to(s) for cp, s in zip(copies, slots)],
                               lag_ratio=0.25), run_time=1.0)

        # ================================================================== b03: decay curve
        axes = Axes(x_range=[0, 60, 10], y_range=[0, 1, 0.5], x_length=8.6, y_length=3.6,
                    axis_config={"color": MUTED, "stroke_width": 3, "include_ticks": True, "include_tip": False},
                    x_axis_config={"include_numbers": True, "font_size": 24,
                                   "decimal_number_config": {"num_decimal_places": 0}},
                    y_axis_config={"include_numbers": True, "font_size": 24,
                                   "decimal_number_config": {"num_decimal_places": 1}},
                    ).move_to([0.3, -0.35, 0])
        xlab = T("age (steps)", 24, MUTED).next_to(axes.x_axis, DOWN, buff=0.55)
        ylab = T("weight", 24, MUTED).next_to(axes.y_axis, UP, buff=0.25)
        curve = axes.plot(lambda x: 0.98 ** x, x_range=[0, 60], color=PROJ, stroke_width=5)
        stuff2 = [*cells2, *bars, formula, score_lab, pbox, ptxt, *copies, baseline]
        with self.beat("b03") as b:
            b.play(*[FadeOut(m) for m in stuff2], Create(axes), FadeIn(xlab), FadeIn(ylab), run_time=0.9)
            b.play(Create(curve), until="old")
            xt = ValueTracker(0)
            dot = always_redraw(lambda: Dot(axes.c2p(xt.get_value(), 0.98 ** xt.get_value()), radius=0.12,
                                            color=HILITE).set_z_index(6))
            vg = always_redraw(lambda: DashedLine(axes.c2p(xt.get_value(), 0),
                                                  axes.c2p(xt.get_value(), 0.98 ** xt.get_value()),
                                                  color=HILITE, stroke_width=2, dash_length=0.1))
            hg = always_redraw(lambda: DashedLine(axes.c2p(0, 0.98 ** xt.get_value()),
                                                  axes.c2p(xt.get_value(), 0.98 ** xt.get_value()),
                                                  color=HILITE, stroke_width=2, dash_length=0.1))
            self.add(vg, hg, dot)
            self.play(xt.animate.set_value(35), run_time=max(0.8, b.at_word("thirty-five") + 0.4 - b.elapsed()),
                      rate_func=smooth)
            lab = Tx(r"0.98^{35} \approx 0.49", size=BODY + 4, color=HILITE).move_to(axes.c2p(47, 0.8))
            ptr = Line(axes.c2p(36, 0.5), lab.get_bottom() + LEFT * 0.7 + DOWN * 0.05, color=HILITE,
                       stroke_width=2)
            self.play(FadeIn(lab, shift=UP * 0.15), Create(ptr), run_time=0.6)
            self.at(b, b.at_word("half-important"))
            ring = Circle(radius=0.14, stroke_color=PROJ, stroke_width=4).move_to(axes.c2p(0, 0.49))
            half = T("half-important, right now", 22, PROJ).move_to(axes.c2p(0, 0.49) + RIGHT * 2.0 + DOWN * 0.4)
            b.play(Create(ring), FadeIn(half, shift=RIGHT * 0.2), run_time=0.6)
            self.at(b, b.at_word("right"))
            self.play(Indicate(half, color=HILITE), run_time=0.7)

        # ================================================================== b04: reflection
        B4 = -2.7
        rx = lambda s: -5.2 + s * 10.4 / 15  # noqa: E731
        ry = 2.3
        ruler = Line([rx(0), ry, 0], [rx(15), ry, 0], color=MUTED, stroke_width=3)
        minor = VGroup(*[Line([rx(s), ry - 0.07, 0], [rx(s), ry + 0.07, 0], color=FAINT, stroke_width=2)
                         for s in range(0, 16) if s % 5])
        major = VGroup(*[Line([rx(s), ry - 0.2, 0], [rx(s), ry + 0.2, 0], color=HILITE, stroke_width=4)
                         for s in (5, 10, 15)])
        mlabs = VGroup(*[T(str(s), 22, HILITE).move_to([rx(s), ry - 0.5, 0]) for s in (5, 10, 15)])
        slab_ = T("step", 22, MUTED).move_to([rx(15) + 0.65, ry, 0])
        cursor = Dot([rx(0), ry, 0], radius=0.13, color=HILITE).set_z_index(5)
        tape4 = [mem_cell(IMPS14[i], sx(i), B4) for i in range(14)]
        newc = [mem_cell(9, sx(11 + k), B4) for k in range(3)]
        base4 = Line([-5.1, B4, 0], [5.1, B4, 0], color=FAINT, stroke_width=2)
        rcard = DocCard([("summary", '"water rising"'), ("lesson 1", '"stay together"'),
                         ("lesson 2", '"avoid the bridge"'), ("lesson 3", '"share supplies"')],
                        color=DOC, font_size=20).move_to([rx(5) - 0.2, 0.35, 0])
        rbr = bracket(sx(9) - 0.3, sx(13) + 0.3, B4 + 7 * SC + 0.25, color=MUTED)
        rbl = T("recent events", 22, MUTED).next_to(rbr, UP, buff=0.1)
        rarrow = CurvedArrow(rbl.get_left() + LEFT * 0.1, rcard.panel.get_right() + RIGHT * 0.05 + DOWN * 0.5,
                             angle=-TAU / 8, color=DOC, stroke_width=3)
        stuff3 = [axes, xlab, ylab, curve, dot, vg, hg, lab, ptr, ring, half]
        with self.beat("b04") as b:
            b.play(*[FadeOut(m) for m in stuff3], Create(ruler), FadeIn(minor), FadeIn(major), FadeIn(mlabs),
                   FadeIn(slab_), FadeIn(base4), FadeIn(VGroup(*tape4)), FadeIn(cursor), run_time=0.8)
            self.at(b, 0.3)
            b.play(cursor.animate.move_to([rx(5), ry, 0]), run_time=max(0.5, b.until("reflect")),
                   rate_func=smooth)
            self.play(FadeIn(rcard, shift=DOWN * 0.25), Flash(cursor, color=HILITE, flash_radius=0.4),
                      run_time=0.7)
            self.at(b, b.at_word("rereads") + 0.2)
            b.play(Create(rbr), FadeIn(rbl, shift=DOWN * 0.1), Create(rarrow), run_time=0.8)
            self.at(b, b.at_word("summary"))
            self.play(Indicate(rcard.line("summary"), color=HILITE), run_time=0.7)
            self.at(b, b.at_word("lessons,"))
            self.play(FadeOut(rbr), FadeOut(rbl), FadeOut(rarrow),
                      LaggedStart(*[Indicate(rcard.line(k), color=HILITE) for k in (1, 2, 3)], lag_ratio=0.3),
                      run_time=0.8)
            b.wait_until("lessons")
            tokens = [Rectangle(width=0.5, height=0.12, stroke_width=0, fill_color=DOC, fill_opacity=0.9)
                      .move_to([rcard.panel.get_right()[0] - 0.4, rcard.line(k).get_center()[1], 0])
                      for k in (1, 2, 3)]
            self.add(*tokens)
            falling = [c.animate.shift(LEFT * 2.1 + DOWN * 0.6).set_opacity(0) for c in tape4[:3]]
            slide = [c.animate.shift(LEFT * 2.1) for c in tape4[3:]]
            b.play(*falling, *slide,
                   LaggedStart(*[ReplacementTransform(t, c) for t, c in zip(tokens, newc)], lag_ratio=0.2),
                   run_time=1.0)
            for c in tape4[:3]:
                self.remove(c)
            self.at(b, b.at_word("importance"))
            self.play(LaggedStart(*[Indicate(c, color=HILITE) for c in newc], lag_ratio=0.2), run_time=0.9)

        # ================================================================== b05: graph memory
        sw_track = RoundedRectangle(corner_radius=0.25, width=1.0, height=0.5, stroke_color=MUTED,
                                    stroke_width=3, fill_color=PANEL, fill_opacity=1.0)
        sw_knob = Circle(radius=0.18, stroke_width=0, fill_color=MUTED, fill_opacity=1.0).set_z_index(3)
        sw_knob.move_to(sw_track.get_left() + RIGHT * 0.27)
        sw_lab = T("graph memory", 34, INK)
        switch = VGroup(VGroup(sw_track, sw_knob), sw_lab).arrange(RIGHT, buff=0.4).move_to([0, 0.6, 0])

        def loc(label, pos):
            lab = T(label, 26, INK)
            box = RoundedRectangle(corner_radius=0.14, width=lab.width + 0.5, height=0.64, stroke_color=GRAPH,
                                   stroke_width=3, fill_color=PANEL, fill_opacity=1.0).move_to(pos)
            lab.move_to(box).set_z_index(3)
            g = VGroup(box, lab)
            g.box = box
            return g

        n_shelter, n_street, n_bridge = loc("shelter", [-4.0, 0.0, 0]), loc("street", [-0.4, -0.5, 0]), \
            loc("bridge", [3.2, 0.0, 0])
        gedges = VGroup(*[Line(a.box.get_center(), c.box.get_center(), color=GRAPH, stroke_width=3.5)
                          .set_z_index(-2) for a, c in ((n_shelter, n_street), (n_street, n_bridge))])
        dot_defs = [(n_shelter, [-4.9, 1.0]), (n_shelter, [-3.2, 1.0]), (n_street, [-1.5, 0.4]),
                    (n_street, [0.7, 0.35]), (n_bridge, [2.2, 1.0]), (n_bridge, [4.2, 1.0]),
                    (n_bridge, [4.8, -0.25])]
        mdots = [Dot([*p, 0], radius=0.14, color=DOC).set_z_index(4) for _, p in dot_defs]
        dedges = [Line(d.get_center(), n.box.get_center(), color=GRAPH, stroke_width=1.8, stroke_opacity=0.8)
                  .set_z_index(-1) for d, (n, _) in zip(mdots, dot_defs)]
        old_dot, old_edge = mdots[4], dedges[4]
        chip_rel = Chip("relevance", PROJ, font_size=SMALL + 2).move_to([-1.7, 2.3, 0])
        chip_rec = Chip("recency", MUTED, font_size=SMALL + 2).move_to([1.7, 2.3, 0])
        chip_nomic = Chip("nomic-embed-text · 768-d", ROW, font_size=SMALL).move_to([-2.4, 2.3, 0])

        tx = Tx(r"0.7", r"\,\cos", r"\;+\;", r"0.3", r"\,\mathrm{kw}", size=40).move_to([-2.6, -1.55, 0])
        for k in (0, 1):
            tx[k].set_color(GRAPH)
        for k in (3, 4):
            tx[k].set_color(DOC)
        by = -2.5
        seg_v = Rectangle(width=5.6, height=0.55, stroke_width=0, fill_color=GRAPH, fill_opacity=0.9)
        seg_v.move_to([-4.0 + 2.8, by, 0])
        seg_k = Rectangle(width=2.4, height=0.55, stroke_width=0, fill_color=DOC, fill_opacity=0.9)
        seg_k.move_to([-4.0 + 5.6 + 1.2, by, 0])
        lab_v = T("vector", 24, INK).move_to(seg_v).set_z_index(3)
        lab_k = T("keyword", 24, BLACK).move_to(seg_k).set_z_index(3)

        token = AgentToken("JM", "Jake", ROW).move_to([0.2, -1.2, 0])
        prompt_box = RoundedRectangle(corner_radius=0.12, width=4.7, height=0.8, stroke_color=DOC,
                                      stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0).move_to([3.9, 2.3, 0])
        ptitle = T("prompt", 22, MUTED).next_to(prompt_box, UP, buff=0.08, aligned_edge=LEFT)
        step_small = T("step 4", 20, MUTED).next_to(old_dot, UP, buff=0.15)
        full = T("Step 4: the bridge is cracking", 20, DOC).move_to([2.3, 1.5, 0])
        stuff4 = [*tape4[3:], *newc, base4, ruler, minor, major, mlabs, slab_, cursor, rcard]

        with self.beat("b05", tail=1.3) as b:
            b.play(*[FadeOut(m) for m in (ruler, minor, major, mlabs, slab_, cursor, rcard)],
                   FadeIn(switch, shift=UP * 0.2), run_time=0.6)
            self.at(b, b.at_word("on"))
            b.play(sw_knob.animate.shift(RIGHT * 0.5).set_fill(PROJ),
                   sw_track.animate.set_stroke(PROJ).set_fill(PROJ, 0.3), run_time=0.5)
            b.wait_until("graph")
            b.play(*[FadeOut(m) for m in (*tape4[3:], *newc, base4, switch)],
                   LaggedStart(*[FadeIn(n, scale=0.85) for n in (n_shelter, n_street, n_bridge)], lag_ratio=0.25),
                   Create(gedges), run_time=1.0)
            self.at(b, b.at_word("relevance"))
            b.play(FadeIn(chip_rel, shift=DOWN * 0.15), run_time=0.5)
            self.at(b, b.at_word("recency"))
            b.play(FadeIn(chip_rec, shift=DOWN * 0.15), run_time=0.5)
            self.at(b, 4.3)
            self.play(FadeOut(chip_rel), FadeOut(chip_rec), run_time=0.3)
            self.at(b, b.at_word("Memories"))
            b.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in mdots], lag_ratio=0.12), run_time=1.0)
            self.at(b, b.at_word("embedded") + 0.05)
            b.play(FadeIn(chip_nomic, shift=DOWN * 0.15), run_time=0.5)
            self.at(b, b.at_word("linked"))
            b.play(LaggedStart(*[Create(e) for e in dedges], lag_ratio=0.1), run_time=1.0)

            b.wait_until("hybrid")
            b.play(Write(tx), run_time=0.9)
            self.at(b, b.at_word("seven") - 0.5)
            b.play(GrowFromEdge(seg_v, LEFT), run_time=1.0)
            b.play(FadeIn(lab_v), run_time=0.3)
            self.at(b, b.at_word("three") - 0.5)
            b.play(GrowFromEdge(seg_k, LEFT), run_time=0.8)
            self.at(b, b.at_word("keyword"))
            b.play(FadeIn(lab_k), run_time=0.3)

            b.wait_until("bridge")
            self.play(Indicate(old_dot, color=HILITE, scale_factor=1.8), FadeIn(step_small), run_time=0.8)
            self.at(b, b.at_word("thirty") - 1.0)
            b.play(FadeIn(token, shift=RIGHT * 0.3), run_time=0.5)
            b.play(token.animate.move_to([3.2, -1.1, 0]), FadeIn(prompt_box), FadeIn(ptitle),
                   run_time=max(0.8, b.at_word("surfaces") + 0.3 - b.elapsed()), rate_func=smooth)
            self.play(old_dot.animate.set_fill(HILITE).set_stroke(HILITE).scale(1.5),
                      old_edge.animate.set_stroke(HILITE, 3.5), FadeOut(step_small),
                      FadeIn(full, shift=UP * 0.1), run_time=0.5)
            self.play(old_dot.animate.move_to([2.0, 2.3, 0]).scale(0.8), full.animate.move_to([4.3, 2.3, 0]),
                      FadeOut(old_edge), run_time=0.8, rate_func=smooth)
        self.play(FadeOut(*self.mobjects), run_time=0.8)
