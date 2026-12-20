import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403

PANEL_Y = -1.85          # centre of the per-phase illustration
ROW_Y = 0.6              # pipeline chip row


# ======================================================================= illustrations
def stat_number(tracker, size=BODY, color_fn=None, color=INK):
    """Integer DecimalNumber driven by a ValueTracker (colour follows value if color_fn)."""
    num = DecimalNumber(0, num_decimal_places=0, font_size=size, color=color)

    def upd(m):
        v = tracker.get_value()
        m.set_value(v)
        m.set_color(color_fn(round(v)) if color_fn else color)
    num.add_updater(upd)
    upd(num)
    return num


def env_panel():
    hz = ValueTracker(2)
    lab = T("hazard", size=BODY - 4, color=HOT)
    track = Rectangle(width=2.8, height=0.3, stroke_color=FAINT, stroke_width=3)
    track.next_to(lab, RIGHT, buff=0.3)
    fill = always_redraw(lambda: Rectangle(width=max(0.02, 2.8 * hz.get_value() / 10), height=0.3,
                                           stroke_width=0, fill_color=HOT, fill_opacity=0.9)
                         .align_to(track, LEFT).align_to(track, DOWN))
    num = DecimalNumber(0, num_decimal_places=0, font_size=BODY, color=HOT)
    num.add_updater(lambda m: m.set_value(hz.get_value()).next_to(track, RIGHT, buff=0.25))
    num.set_value(2).next_to(track, RIGHT, buff=0.25)
    gauge = VGroup(lab, track, fill, num)
    gauge.move_to([-3.0, PANEL_Y, 0])
    msg = Chip("Water is rising on the street", DOC, font_size=SMALL)
    msg.move_to([3.15, PANEL_Y, 0])
    g = VGroup(gauge, msg)
    g.hz, g.msg = hz, msg
    return g


def scenes_panel():
    def loc(name, toks, x):
        circ = Circle(radius=0.85, stroke_color=MUTED, stroke_width=3)
        cap = T(name, size=SMALL, color=MUTED)
        n = len(toks)
        pos = {2: [(-0.32, 0.0), (0.32, 0.0)], 3: [(-0.32, 0.22), (0.32, 0.22), (0.0, -0.34)]}[n]
        tk = VGroup(*[AgentToken(i, None, accent=ROW, radius=0.26).move_to([px, py, 0])
                      for i, (px, py) in zip(toks, pos)])
        g = VGroup(circ, tk)
        cap.next_to(g, RIGHT, buff=0.3)
        return VGroup(g, cap).move_to([x, PANEL_Y, 0])

    return VGroup(loc("shelter", ["SC", "ER", "AP"], -2.4), loc("street", ["MT", "BW"], 2.6))


def contagion_panel():
    st = ValueTracker(4)
    src = AgentToken("JM", None, accent=HOT)
    dst = AgentToken("ER", None, accent=ROW)
    src.move_to([-2.4, PANEL_Y + 0.3, 0])
    dst.move_to([2.4, PANEL_Y + 0.3, 0])
    ar = Arrow(src.get_right() + RIGHT * 0.15, dst.get_left() + LEFT * 0.15, buff=0, color=HOT, stroke_width=5)

    def meter(tok, tracker, color_fn):
        lab = T("stress", size=SMALL, color=MUTED)
        n = stat_number(tracker, size=BODY - 4, color_fn=color_fn)
        grp = VGroup(lab, n).arrange(RIGHT, buff=0.2)
        n.add_updater(lambda m: None)
        grp.next_to(tok, DOWN, buff=0.18)
        return lab, n

    src_tr = ValueTracker(6)
    s_lab, s_num = meter(src, src_tr, stress_color)
    d_lab, d_num = meter(dst, st, stress_color)

    def follow(num, lab):
        num.add_updater(lambda m: m.next_to(lab, RIGHT, buff=0.2))
    follow(s_num, s_lab)
    follow(d_num, d_lab)
    g = VGroup(src, dst, ar, s_lab, s_num, d_lab, d_num)
    g.st, g.ar = st, ar
    return g


def reaction_panel():
    a = AgentToken("SC", None, accent=ROW).move_to([-3.0, PANEL_Y, 0])
    b_ = AgentToken("MT", None, accent=ROW).move_to([3.0, PANEL_Y, 0])
    prop = Chip("proposal", DOC, font_size=SMALL)
    acc = Chip("accept", PROJ, font_size=SMALL)
    g = VGroup(a, b_)
    g.a, g.b, g.prop, g.acc = a, b_, prop, acc
    return g


def social_panel():
    pts = [[-1.6, PANEL_Y - 0.35, 0], [1.6, PANEL_Y - 0.35, 0], [0.0, PANEL_Y + 0.5, 0]]
    dots = [Dot(p, radius=0.2, color=GRAPH) for p in pts]
    edges = [Line(pts[i], pts[j], color=GRAPH, stroke_width=2) for i, j in ((0, 1), (1, 2), (2, 0))]
    clock = [0.0]
    for k, e in enumerate(edges):
        def upd(m, dt, k=k):
            if k == 0:
                clock[0] += dt
            m.set_stroke(width=2 + 4.5 * (0.5 + 0.5 * np.sin(2.6 * clock[0] - k * 2.1)))
        e.add_updater(upd)
    g = VGroup(*edges, *dots)
    g.edges = edges
    return g


def persist_panel():
    cyl = DBCylinder("DB", ROW, width=1.3).move_to([0.0, PANEL_Y, 0])
    row = Chip("step 1", ROW, font_size=SMALL).move_to([-3.2, PANEL_Y + 0.1, 0])
    evt = Chip("step_completed", DOC, font_size=SMALL)
    g = VGroup(cyl)
    g.cyl, g.row, g.evt = cyl, row, evt
    return g


class S03_TheTick(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 1 · The machine", "the tick loop")

        pipe = TickPipeline()
        if pipe.width > 12.2:
            pipe.scale(12.2 / pipe.width)
        pipe.move_to(ORIGIN)
        pipe.shift(UP * (ROW_Y - pipe.chips[0].get_center()[1]))

        step = ValueTracker(0)
        step_lab = T("step", size=BODY + 8, color=INK)
        step_num = DecimalNumber(0, num_decimal_places=0, group_with_commas=False, font_size=BODY + 12, color=HILITE)
        step_lab.move_to([-0.35, 2.0, 0])

        def step_upd(m):
            v = step.get_value()
            m.set_value(v)
            m.set_color(HOT if v >= 1000 else HILITE)
            m.next_to(step_lab, RIGHT, buff=0.22)
        step_num.add_updater(step_upd)
        step_upd(step_num)
        counter = VGroup(step_lab, step_num)

        cursor = Dot(radius=0.11, color=HILITE).move_to(pipe.cursor_point(0))
        cursor.set_z_index(5)

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            b.play(FadeIn(header, shift=DOWN * 0.15), run_time=0.8)
            self.play(FadeIn(counter, shift=UP * 0.2), run_time=0.6)
            b.wait(b.until_word("discrete"))
            self.play(Indicate(step_lab, color=HILITE), run_time=0.7)
            b.wait_until("step")
            parts = []
            for i, chip in enumerate(pipe.chips):
                if i:
                    parts.append(AnimationGroup(GrowArrow(pipe.arrows[i - 1]), FadeIn(chip, shift=RIGHT * 0.2),
                                                lag_ratio=0.3))
                else:
                    parts.append(FadeIn(chip, shift=RIGHT * 0.2))
            self.play(step.animate.set_value(1), LaggedStart(*parts, lag_ratio=0.5, run_time=3.0), run_time=3.0)
            b.wait(b.until_word("same"))
            self.play(Create(pipe.loop), run_time=min(0.9, max(0.3, b.remaining() - 0.05)))

        # ------------------------------------------------------------------ b02
        with self.beat("b02") as b:
            env = env_panel()
            self.play(FadeIn(cursor, scale=2.0), Indicate(pipe.chip(0).label, color=HILITE),
                      FadeIn(env[0], shift=UP * 0.2), run_time=0.7)
            b.wait(b.until_word("raises"))
            self.play(env.hz.animate.set_value(4), run_time=1.0)
            b.wait(b.until_word("floods"))
            self.play(FadeIn(env.msg, shift=LEFT * 0.2), run_time=0.7)
            b.wait_until("humans")
            sc = scenes_panel()
            self.play(FadeOut(env), run_time=0.3)
            self.play(cursor.animate.move_to(pipe.cursor_point(1)), Indicate(pipe.chip(1).label, color=HILITE),
                      FadeIn(sc, shift=UP * 0.2), run_time=0.6)
            tks = [m for g in sc for m in g[0][1]]
            b.wait(b.until_word("grouped"))
            self.play(LaggedStart(*[Indicate(t.initials, color=HILITE) for t in tks], lag_ratio=0.15), run_time=1.2)

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            cg = contagion_panel()
            self.play(FadeOut(sc), run_time=0.3)
            self.play(cursor.animate.move_to(pipe.cursor_point(2)), Indicate(pipe.chip(2).label, color=HILITE),
                      FadeIn(cg, shift=UP * 0.2), run_time=0.6)
            b.wait(b.until_word("spreads"))
            self.play(Flash(cg.ar.get_center(), color=HOT, flash_radius=0.4), run_time=0.5)
            b.wait(b.until_word("together."))
            self.play(cg.st.animate.set_value(5), run_time=0.9)
            b.wait_until("react")
            rg = reaction_panel()
            self.play(FadeOut(cg), run_time=0.3)
            self.play(cursor.animate.move_to(pipe.cursor_point(3)), Indicate(pipe.chip(3).label, color=HILITE),
                      FadeIn(rg, shift=UP * 0.2), run_time=0.6)
            rg.prop.move_to(rg.a.get_right() + RIGHT * 0.1 + UP * 0.45)
            rg.acc.move_to(rg.b.get_left() + LEFT * 0.1 + DOWN * 0.45)
            rg.prop.shift(RIGHT * rg.prop.width / 2)
            rg.acc.shift(LEFT * rg.acc.width / 2)
            b.wait(b.until_word("proposal"))
            p_end = rg.b.get_left() + LEFT * 0.1 + UP * 0.45 + LEFT * rg.prop.width / 2
            self.play(FadeIn(rg.prop, scale=0.6), run_time=0.3)
            self.play(rg.prop.animate.move_to(p_end), run_time=0.9)
            b.wait(b.until_word("answer"))
            a_end = rg.a.get_right() + RIGHT * 0.1 + DOWN * 0.45 + RIGHT * rg.acc.width / 2
            self.play(FadeIn(rg.acc, scale=0.6), run_time=0.3)
            self.play(rg.acc.animate.move_to(a_end), run_time=0.8)

        # ------------------------------------------------------------------ b04
        with self.beat("b04") as b:
            sg = social_panel()
            self.play(FadeOut(rg), FadeOut(rg.prop), FadeOut(rg.acc), run_time=0.3)
            self.play(cursor.animate.move_to(pipe.cursor_point(4)), Indicate(pipe.chip(4).label, color=HILITE),
                      FadeIn(sg, shift=UP * 0.2), run_time=0.6)
            b.wait_until("persist")
            pg = persist_panel()
            for e in sg.edges:
                e.clear_updaters()
            self.play(FadeOut(sg), run_time=0.3)
            self.play(cursor.animate.move_to(pipe.cursor_point(5)), Indicate(pipe.chip(5).label, color=HILITE),
                      FadeIn(pg, shift=UP * 0.2), run_time=0.6)
            self.add(pg.row)
            self.play(FadeIn(pg.row, shift=RIGHT * 0.1), run_time=0.3)
            self.play(pg.row.animate.move_to(pg.cyl.get_center() + UP * 0.1).fade_to(0.0), run_time=0.8)
            self.remove(pg.row)
            pg.evt.move_to(pg.cyl.get_top() + UP * 0.35)
            self.play(FadeIn(pg.evt, scale=0.6), run_time=0.3)
            self.play(pg.evt.animate.move_to([3.6, PANEL_Y + 0.55, 0]), run_time=1.0)
            b.wait(max(0, b.remaining() - 1.45))
            self.play(step.animate.set_value(2), cursor.animate.move_to(pipe.cursor_point(0)),
                      ShowPassingFlash(pipe.loop.copy().set_color(HILITE), time_width=0.6),
                      Indicate(pipe.chip(0).label, color=HILITE),
                      run_time=1.3)

        # ------------------------------------------------------------------ b05
        with self.beat("b05", tail=1.4) as b:
            self.play(FadeOut(pg), FadeOut(pg.evt), FadeOut(cursor), FadeOut(pipe),
                      step_lab.animate.move_to([-0.6, 2.2, 0]),
                      run_time=0.9)
            b.wait(b.until_word("limit,"))
            self.play(step.animate.set_value(1000), run_time=max(0.5, b.until("cap")), rate_func=smooth)
            cap_chip = Chip("max 1000 steps", HOT, font_size=SMALL).move_to([3.0, 2.2, 0])
            self.play(FadeIn(cap_chip, shift=LEFT * 0.2), Indicate(step_num, color=HOT), run_time=0.7)
            b.wait_until("vote")
            toks = VGroup(*[AgentToken(ch, None, accent=ROW).move_to([-4.5 + i * 1.0, 0.1, 0])
                            for i, ch in enumerate("ABCDEFGHIJ")])
            self.play(LaggedStart(*[FadeIn(t, shift=UP * 0.2) for t in toks], lag_ratio=0.08), run_time=1.2)
            formula = Tx(r"\text{votes} \geq 0.5\,N", r"\;\wedge\;", r"\text{end} \geq 0.6\,\text{votes}",
                         size=BODY + 6).move_to([-0.8, -1.4, 0])
            b.wait(b.until_word("least"))
            self.play(Write(formula[0]), run_time=1.0)
            b.wait(b.until_word("sixty"))
            ends = [Chip("end", PROJ, font_size=20).move_to(t.get_top() + UP * 0.35) for t in toks[:6]]
            self.play(Write(formula[1:]),
                      LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in ends], lag_ratio=0.12),
                      *[t.animate.set_opacity(0.35) for t in toks[6:]],
                      run_time=1.3)
            stamp = Stamp("STOP", PROJ).move_to([5.0, -1.4, 0])
            b.wait(max(0, b.until_word("saying")))
            self.play(FadeIn(stamp, scale=1.4), run_time=0.5)
            b.wait(max(0, b.remaining()))
            self.play(FadeOut(*self.mobjects), run_time=0.9)
