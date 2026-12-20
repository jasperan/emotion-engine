import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from lib.components import _btext  # noqa: E402
from scenes._shared import *  # noqa: E402,F401,F403


def to(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


def lerp_col(c0, c1, a):
    return interpolate_color(ManimColor(c0), ManimColor(c1), float(np.clip(a, 0, 1)))


class Pill(VGroup):
    """Compact pill (font >= 20) with tighter padding than lib Chip. Attributes: box, label."""

    def __init__(self, text, color=ROW, filled=False, fs=20, pad=0.3):
        super().__init__()
        self.label, dy = _btext(text, fs, BLACK if filled else color)
        h = fs / 22 * 0.56
        self.box = RoundedRectangle(corner_radius=h / 2, width=self.label.width + 2 * pad,
                                    height=h, stroke_color=color, stroke_width=2.5,
                                    fill_color=color, fill_opacity=1.0 if filled else 0.12)
        self.label.move_to(self.box.get_center() + UP * dy)
        self.label.set_z_index(2)
        self.add(self.box, self.label)


CARD_W, CARD_H = 6.2, 2.85


class Panel(VGroup):
    """One cell of the 2x2 grid: rounded PANEL card + heading + dimming overlay."""

    def __init__(self, title, cx, cy):
        super().__init__()
        self.cx, self.cy = cx, cy
        self.frame = RoundedRectangle(corner_radius=0.2, width=CARD_W, height=CARD_H,
                                      stroke_color=MUTED, stroke_width=2.5, fill_color=PANEL,
                                      fill_opacity=1.0).move_to([cx, cy, 0])
        self.heading = T(title, 26, INK, weight=BOLD)
        self.heading.move_to([cx - CARD_W / 2 + 0.3, cy + CARD_H / 2 - 0.36, 0],
                             aligned_edge=LEFT)
        self.add(self.frame, self.heading)
        self.overlay = RoundedRectangle(corner_radius=0.2, width=CARD_W, height=CARD_H,
                                        stroke_width=0, fill_color=BLACK,
                                        fill_opacity=0.65).move_to([cx, cy, 0])
        self.overlay.set_z_index(20)

    def at(self, dx, dy):
        return np.array([self.cx + dx, self.cy + dy, 0.0])


class S11_Guardrails(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 3 · The social fabric", "guardrails & scale")
        p_goal = Panel("goal tree", -3.2, 1.25)
        p_gov = Panel("governance", 3.2, 1.25)
        p_loop = Panel("loops & budget", -3.2, -1.85)
        p_light = Panel("lightweight agents", 3.2, -1.85)
        panels = [p_goal, p_gov, p_loop, p_light]
        state = {"cur": None}

        def focus(i):
            """Animations: undim panel i, dim the previously active one."""
            anims = [FadeOut(panels[i].overlay)]
            if state["cur"] is not None:
                anims.append(FadeIn(panels[state["cur"]].overlay))
            state["cur"] = i
            return anims

        # =====================================================================  b01 goal tree
        with self.beat("b01") as b:
            self.play(FadeIn(header),
                      LaggedStart(*[FadeIn(p, shift=UP * 0.2) for p in panels], lag_ratio=0.25),
                      *[FadeIn(p.overlay) for p in panels[1:]], run_time=2.0)
            state["cur"] = 0
            self.play(Indicate(p_goal.heading, color=HILITE), run_time=0.6)

            to(b, b.mark("tree"))
            mission = Pill("MISSION", ROW, filled=True, pad=0.4).move_to(p_goal.at(0, 0.45))
            group = Pill("GROUP: survive and support each other", ROW, pad=0.3).move_to(
                p_goal.at(0, -0.22))
            leaves = [Pill("your goal", ROW, pad=0.25).move_to(p_goal.at(dx, -0.9))
                      for dx in (-1.95, 0, 1.95)]
            l_top = [Line(mission.get_bottom(), group.get_top(), stroke_color=MUTED,
                          stroke_width=2.5)]
            l_leaf = [Line(group.get_bottom(), lf.get_top(), stroke_color=MUTED, stroke_width=2.5)
                      for lf in leaves]
            self.play(FadeIn(mission, shift=DOWN * 0.15, scale=0.9), run_time=0.6)
            self.play(Indicate(mission.label, color=HILITE), run_time=0.6)

            to(b, b.at_word("shared"))
            self.play(Create(l_top[0]), FadeIn(group, shift=DOWN * 0.15, scale=0.9), run_time=0.8)
            self.play(Indicate(group.label, color=HILITE), run_time=0.6)

            to(b, b.at_word("own") - 0.2)
            self.play(LaggedStart(*[AnimationGroup(Create(ln), FadeIn(lf, shift=DOWN * 0.15))
                                    for ln, lf in zip(l_leaf, leaves)], lag_ratio=0.3),
                      run_time=1.2)

        # =====================================================================  b02 governance
        with self.beat("b02") as b:
            self.play(*focus(1), run_time=0.5)
            gate = Rectangle(width=5.6, height=0.12, stroke_width=0, fill_color=ROW,
                             fill_opacity=0.9).move_to(p_gov.at(0, 0.0))
            act = Pill("leave the injured behind", DOC, pad=0.3).move_to(p_gov.at(0, 0.5))
            self.play(Create(gate), FadeIn(act, shift=DOWN * 0.2), run_time=0.8)
            to(b, b.at_word("scans"))
            self.play(ShowPassingFlash(Line(gate.get_left(), gate.get_right(), stroke_color=HILITE,
                                            stroke_width=8), time_width=0.4), run_time=0.9)

            to(b, b.at_word("eight"))
            n8 = T("8 categories", 22, MUTED).move_to(
                p_gov.at(CARD_W / 2 - 0.3, CARD_H / 2 - 0.36), aligned_edge=RIGHT)
            self.play(FadeIn(n8, shift=LEFT * 0.15), run_time=0.5)

            cats = {k: Pill(k, HOT, pad=0.22) for k in
                    ("abandonment", "hoarding", "deception", "coercion")}
            VGroup(cats["abandonment"], cats["hoarding"]).arrange(RIGHT, buff=0.15).move_to(
                p_gov.at(0, -0.42))
            VGroup(cats["deception"], cats["coercion"]).arrange(RIGHT, buff=0.15).move_to(
                p_gov.at(0, -0.98))
            for k in cats:
                to(b, b.at_word(k) - 0.05)
                self.play(FadeIn(cats[k], shift=UP * 0.2, scale=0.9), run_time=0.5)

            to(b, b.mark("flag"))
            ab = cats["abandonment"]
            warn = T("warning → next prompt", 22, MUTED)
            tot2 = ab.width + 0.35 + warn.width
            ab_to = p_gov.at(-tot2 / 2 + ab.width / 2, -0.98)
            warn.move_to(p_gov.at(tot2 / 2 - warn.width / 2, -0.98))
            tot1 = 0.4 + act.width
            act_to = p_gov.at(-tot1 / 2 + 0.4 + act.width / 2, -0.42)
            self.play(FadeOut(cats["hoarding"]), FadeOut(cats["deception"]),
                      FadeOut(cats["coercion"]), run_time=0.4)
            self.play(act.animate.move_to(act_to), ab.animate.move_to(ab_to), run_time=1.0)
            self.play(Flash(gate.get_center(), color=HILITE, line_length=0.15), run_time=0.3)
            fx, fy = p_gov.at(-tot1 / 2 + 0.12, -0.42)[:2]
            pole = Line([fx, fy - 0.26, 0], [fx, fy + 0.26, 0], stroke_color=HOT, stroke_width=3.5)
            cloth = Polygon([fx, fy + 0.26, 0], [fx + 0.26, fy + 0.15, 0], [fx, fy + 0.04, 0],
                            stroke_width=0, fill_color=HOT, fill_opacity=1)
            flag = VGroup(pole, cloth)
            to(b, b.at_word("flags") - 0.1)
            self.play(FadeIn(flag, shift=DOWN * 0.15), Flash(pole.get_top(), color=HOT,
                                                             line_length=0.15, flash_radius=0.3),
                      Indicate(ab.label, color=HILITE), run_time=0.7)
            to(b, b.at_word("warning") - 0.1)
            self.play(FadeIn(warn, shift=UP * 0.12), run_time=0.6)

        # =====================================================================  b03 loops & budget
        with self.beat("b03") as b:
            self.play(*focus(2), run_time=0.5)
            slots_x = [-2.3, -0.8, 0.7]
            srch = [Pill("search", ROW, pad=0.28) for _ in range(3)]
            for p, x in zip(srch, slots_x):
                p.move_to(p_loop.at(x, 0.4))
            slots = [DashedVMobject(RoundedRectangle(corner_radius=0.25, width=p.width,
                                                     height=p.height, stroke_color=FAINT,
                                                     stroke_width=2).move_to(p.get_center()),
                                    num_dashes=24) for p in srch]
            self.play(LaggedStart(*[Create(s) for s in slots], lag_ratio=0.3), run_time=1.2)
            for p, s, w in zip(srch, slots, ["three", "identical", "actions"]):
                to(b, b.at_word(w) - 0.05)
                self.play(FadeOut(s), FadeIn(p, scale=0.85), run_time=0.45)
            stuck = Pill("stuck", HOT, filled=True, pad=0.28).move_to(p_loop.at(2.2, 0.4))
            to(b, b.at_word("stuck") - 0.05)
            self.play(FadeIn(stuck, shift=LEFT * 0.2, scale=0.9),
                      Indicate(srch[2].label, color=HOT), run_time=0.6)
            sug = Pill("suggestion", PROJ, pad=0.28).move_to(p_loop.at(1.95, -0.5))
            s_arrow = Arrow(stuck.get_bottom() + DOWN * 0.04, sug.get_top() + UP * 0.04, buff=0,
                            stroke_width=4, color=PROJ, max_tip_length_to_length_ratio=0.35)
            to(b, b.at_word("suggestions") - 0.05)
            self.play(Create(s_arrow), FadeIn(sug, shift=UP * 0.15), run_time=0.7)

            # --- budget bar
            to(b, b.mark("budget") - 0.15)
            self.play(FadeOut(Group(*srch, stuck, sug, s_arrow)), run_time=0.45)
            bx0, bw = -2.6, 4.4
            by = -0.1
            bt = ValueTracker(0.0)
            bframe = RoundedRectangle(corner_radius=0.06, width=bw, height=0.36,
                                      stroke_color=MUTED, stroke_width=2.5)
            bframe.move_to(p_loop.at(bx0 + bw / 2, by))

            def bfill():
                v = bt.get_value()
                w = max(0.01, bw * v)
                r = Rectangle(width=w, height=0.3, stroke_width=0,
                              fill_color=lerp_col(ROW, HOT, (v - 0.85) / 0.15), fill_opacity=0.95)
                r.move_to(p_loop.at(bx0 + w / 2, by))
                return r

            bf = always_redraw(bfill)
            bnum = always_redraw(lambda: Integer(int(round(bt.get_value() * 100)), font_size=34,
                                                 color=lerp_col(INK, HOT, (bt.get_value() - 0.85) / 0.15)
                                                 ).move_to(p_loop.at(bx0 + bw + 0.5, by)))
            bpct = always_redraw(lambda: T("%", 28, MUTED).next_to(bnum, RIGHT, buff=0.04))
            btitle = T("generation budget", 22, MUTED).move_to(p_loop.at(bx0, 0.65),
                                                                  aligned_edge=LEFT)
            self.play(Create(bframe), FadeIn(bf), FadeIn(bnum), FadeIn(bpct),
                      FadeIn(btitle, shift=DOWN * 0.1), run_time=0.7)
            self.play(bt.animate.set_value(0.6), run_time=max(0.3, b.until("budget") + 2.4),
                      rate_func=linear)
            to(b, b.at_word("eighty-five") - 0.5)
            tx = p_loop.at(bx0 + bw * 0.85, by)
            tick = Line(tx + UP * 0.28, tx + DOWN * 0.28, stroke_color=HILITE, stroke_width=4)
            self.play(Create(tick), bt.animate.set_value(0.85), run_time=1.3)
            to(b, b.at_word("wrap") - 0.1)
            wrap = T("wrap up", 22, HILITE).next_to(tick, UP, buff=0.1)
            self.play(FadeIn(wrap, shift=DOWN * 0.1), run_time=0.5)
            to(b, b.at_word("hundred") - 0.1)
            self.play(bt.animate.set_value(1.0), run_time=0.9, rate_func=smooth)
            stop = T("stop", 22, HOT, weight=BOLD).next_to(bframe, DOWN, buff=0.12).align_to(
                bframe, RIGHT)
            self.play(FadeIn(stop, shift=UP * 0.1), run_time=0.6)

        # =====================================================================  b04 lightweight
        with self.beat("b04") as b:
            self.play(*focus(3), run_time=0.5)
            big = T("100+", 56, HILITE, weight=BOLD).move_to(p_light.at(0, -0.05))
            self.play(FadeIn(big, scale=0.8), run_time=0.6)

            to(b, b.mark("light") - 0.1)
            self.play(FadeOut(big, scale=1.2), run_time=0.3)
            pitch = 0.3
            dots = {}
            grp = VGroup()
            for r in range(6):
                for c in range(10):
                    d = Dot(radius=0.07, color=ROW).set_opacity(0.55)
                    d.move_to(p_light.at(-2.7 + c * pitch, 0.65 - r * pitch - 0.05 + 0.0))
                    dots[(r, c)] = d
                    grp.add(d)
            self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in grp], lag_ratio=0.02),
                      run_time=1.4)
            calls = Integer(0, font_size=48, color=PROJ).move_to(p_light.at(1.5, 0.2))
            calls_lbl = T("model calls", 22, MUTED).next_to(calls, DOWN, buff=0.15)
            to(b, b.at_word("no") - 0.05)
            self.play(FadeIn(calls, scale=0.8), FadeIn(calls_lbl, shift=UP * 0.1), run_time=0.6)
            self.play(Indicate(calls, color=HILITE), run_time=0.7)

            # --- weighted dice bar chart (illustrative weights)
            to(b, b.at_word("dice") - 0.1)
            self.play(FadeOut(calls), FadeOut(calls_lbl), run_time=0.4)
            acts = [("speak", 0.85), ("help", 0.6), ("move", 0.4), ("gather", 0.3),
                    ("observe", 0.5), ("wait", 0.2)]
            bars, labs = VGroup(), VGroup()
            for i, (name, w) in enumerate(acts):
                y = 0.62 - i * 0.3
                lab = T(name, 20, MUTED).move_to(p_light.at(1.05, y), aligned_edge=RIGHT)
                bar = Rectangle(width=1.75 * w, height=0.2, stroke_width=0, fill_color=ROW,
                                fill_opacity=0.9)
                bar.move_to(p_light.at(1.15, y), aligned_edge=LEFT)
                labs.add(lab)
                bars.add(bar)
            self.play(FadeIn(labs, lag_ratio=0.1),
                      LaggedStart(*[GrowFromEdge(bar, LEFT) for bar in bars], lag_ratio=0.12),
                      run_time=1.4)

            # --- promotion
            to(b, b.mark("promote") - 0.1)
            target = dots[(1, 9)]
            self.play(FadeOut(labs), FadeOut(bars), run_time=0.4)
            msg = Pill("message", DOC, pad=0.22).move_to(p_light.at(2.3, 0.35))
            m_arrow = Arrow(msg.get_left() + LEFT * 0.04, target.get_right() + RIGHT * 0.1,
                            buff=0, stroke_width=4, color=DOC,
                            max_tip_length_to_length_ratio=0.2)
            self.play(FadeIn(msg, shift=LEFT * 0.15), Create(m_arrow), run_time=0.7)
            self.play(Flash(target, color=DOC, line_length=0.12, flash_radius=0.3),
                      target.animate.set_opacity(1.0).set_color(DOC), run_time=0.6)
            to(b, b.at_word("extravert") - 0.05)
            scene_ring = DashedVMobject(Circle(radius=0.5, stroke_color=GRAPH, stroke_width=2.5)
                                        .move_to(target.get_center()), num_dashes=20)
            self.play(FadeOut(Group(msg, m_arrow)), Create(scene_ring), run_time=0.8)
            to(b, b.at_word("promoted") - 0.3)
            tok = AgentToken("EL", None, ROW, radius=0.34).move_to(p_light.at(1.3, -0.05))
            ring = Circle(radius=0.5, stroke_color=HILITE, stroke_width=4).move_to(tok)
            lbl = T("promoted", 24, HILITE).next_to(ring, DOWN, buff=0.08)
            self.play(target.animate.move_to(tok.get_center()).scale(2), FadeOut(scene_ring),
                      run_time=0.5)
            self.play(FadeOut(target), GrowFromCenter(tok), Create(ring), run_time=0.6)
            self.play(FadeIn(lbl, shift=UP * 0.1), run_time=0.5)
            to(b, b.duration - 0.8)
            self.play(FadeOut(*self.mobjects), run_time=0.7)
