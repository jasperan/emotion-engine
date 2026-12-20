import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import FLOOD_RUN  # noqa: E402

VA = FLOOD_RUN["va_step10"]


def at(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


def quote_card(lines, attrib):
    """DOC-outlined quote card, bottom-left (clear of the step 0-5 token clusters)."""
    txt = VGroup(*[T(l, size=24, slant=ITALIC, color=INK) for l in lines]).arrange(
        DOWN, aligned_edge=LEFT, buff=0.08)
    att = T(attrib, size=SMALL, color=MUTED)
    content = VGroup(txt, att).arrange(DOWN, aligned_edge=LEFT, buff=0.15)
    frame = RoundedRectangle(corner_radius=0.14, width=content.width + 0.4, height=content.height + 0.3,
                             stroke_color=DOC, stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
    frame.move_to(content)
    card = VGroup(frame, content)
    card.move_to([-6.55, -3.35, 0], aligned_edge=DL)
    return card


def badge9(tok):
    c = Circle(radius=0.17, stroke_color=HOT, stroke_width=3, fill_color=PANEL, fill_opacity=1.0)
    n = T("9", size=20, color=HOT, weight=BOLD).move_to(c)
    g = VGroup(c, n).set_z_index(5)
    g.add_updater(lambda m, tk=tok: m.move_to(tk.circle.get_center() + np.array([0.35, 0.14, 0.0])))
    g.move_to(tok.circle.get_center() + np.array([0.35, 0.14, 0.0]))
    return g


class S13_FloodSpiral(NarratedScene):
    def construct(self):
        board = RunBoard("flood")
        board.place(0)
        g = board.graph
        header = SectionHeader("Part 4 · Run 1", "steps 1–5")
        header.to_corner(UL, buff=0.45)

        # ---------------------------------------------------------------- b01
        with self.beat("b01") as b:
            self.play(FadeIn(header), FadeIn(g), FadeIn(board.token_group), FadeIn(board.hud), run_time=0.5)
            at(b, 1.9)
            self.play(*board.hud_to_step(1), run_time=1.0)
            at(b, 4.0)
            self.play(*board.move_to_step(1), run_time=0.9)
            q = T("?", size=48, color=HOT, weight=BOLD).move_to(g.boxes["flooded_house"].get_right() + RIGHT * 0.45)
            b.wait_until("pull")
            self.play(FadeIn(q, scale=1.4), run_time=0.6)
            at(b, b.at_word("Toward"))
            e = g.edge("street", "bridge")
            s_, t_ = e.get_start(), e.get_end()
            d = (t_ - s_) / np.linalg.norm(t_ - s_)
            nrm = np.array([d[1], -d[0], 0.0])
            arrow = DashedLine(s_ + d * 0.05 + nrm * 0.25, t_ - d * 0.05 + nrm * 0.25, color=HILITE,
                               stroke_width=5, dash_length=0.14).add_tip(tip_length=0.22)
            self.play(Create(arrow), run_time=0.8)
            at(b, b.at_word("Victor"))
            self.play(Indicate(board.token("Victor")), run_time=min(0.8, max(0.4, b.remaining())))

        # ---------------------------------------------------------------- b02
        with self.beat("b02") as b:
            mn, vic = board.token("Marcus #10"), board.token("Victor")
            names = VGroup(mn.name_mob, vic.name_mob)
            self.play(FadeOut(names), mn.animate.shift(LEFT * 0.75), FadeOut(arrow), FadeOut(q), run_time=0.9)
            at(b, b.at_word("grabs"))
            mid = (mn.circle.get_center() + vic.circle.get_center()) / 2
            self.play(Wiggle(mn, rotation_angle=0.08 * TAU), Wiggle(vic, rotation_angle=0.08 * TAU),
                      Flash(mid, color=HILITE, flash_radius=0.4, line_length=0.15), run_time=1.0)
            at(b, b.at_word("shoulders") + 0.6)
            self.play(mn.animate.shift(RIGHT * 0.75), run_time=0.7)
            self.play(FadeIn(names), run_time=0.4)
            card = quote_card(["He's not going to move on",
                               "his own, I need to shake",
                               "that stupid paralysis away",
                               "or someone dies."], "Marcus #10 · thought · step 1")
            assert FLOOD_RUN["quotes"]["shake"] == "He's not going to move on his own, I need to shake that stupid paralysis away or someone dies."
            at(b, b.mark("quote") - 0.6)
            self.play(FadeIn(card, shift=UP * 0.15), run_time=0.6)

        # ---------------------------------------------------------------- b03
        with self.beat("b03") as b:
            self.play(FadeOut(card), *board.move_to_step(2),
                      board.t_step.animate.set_value(2), board.t_hazard.animate.set_value(FLOOD_RUN["hazard"][2]),
                      run_time=1.3)
            at(b, b.mark("leap") - 0.1)
            self.play(board.t_stress.animate.set_value(FLOOD_RUN["avg_stress"][2]), run_time=1.4)
            at(b, b.at_word("five", 2))
            nine = ["Marcus", "Elena", "Jake", "Aisha", "Victor"]
            badges = VGroup(*[badge9(board.token(n)) for n in nine])
            self.play(LaggedStart(*[FadeIn(bd, scale=0.4) for bd in badges], lag_ratio=0.25), run_time=1.5)
            self.add(badges)

            # ---- phase 2: emotion plane inset (bottom-left; the map is not dimmed, tokens stay clear)
            b.wait_until("plane")
            plane = VAPlane(side=2.5)
            plane.shift(np.array([-4.35, -2.07, 0.0]) - plane.axes.c2p(0, 0))
            self.play(Create(plane.grid), Create(plane.axes), FadeIn(plane.val_labels), FadeIn(plane.aro_labels),
                      run_time=0.8)
            rng = np.random.RandomState(7)
            names = list(VA.keys())
            start = {n: plane.c2p(*(rng.uniform(-0.12, 0.12, 2))) for n in names}
            dots = VGroup()
            for n in names:
                dots.add(Dot(start[n], radius=0.075, color=PROJ if n == "Sarah #9" else HOT).set_z_index(4))
            alpha = ValueTracker(0.0)
            for n, dot in zip(names, dots):
                target = plane.c2p(*VA[n])
                dot.add_updater(lambda m, s=start[n], t=target: m.move_to(
                    s + (t - s) * smooth(float(alpha.get_value()))))
            self.play(FadeIn(dots, scale=0.5), run_time=0.5)
            at(b, 7.9)
            self.play(alpha.animate.set_value(1.0), run_time=2.3, rate_func=linear)
            quad = Rectangle(width=plane.axes.c2p(0, 0)[0] - plane.axes.c2p(-1, 0)[0],
                             height=plane.axes.c2p(0, 1)[1] - plane.axes.c2p(0, 0)[1], stroke_width=0,
                             fill_color=HOT, fill_opacity=0.18)
            quad.move_to((plane.c2p(-1, 1) + plane.c2p(0, 0)) / 2)
            at(b, b.at_word("unpleasant"))
            ring9 = Circle(radius=0.16, stroke_color=PROJ, stroke_width=3).move_to(dots[names.index("Sarah #9")])
            self.play(FadeIn(quad), Create(ring9), run_time=0.7)
            at(b, b.at_word("activated") - 0.1)
            self.play(Indicate(plane.aro_labels[1]), run_time=0.7)
            inset = VGroup(plane, quad, ring9)

        # ---------------------------------------------------------------- b04
        with self.beat("b04") as b:
            self.play(FadeOut(inset), FadeOut(dots), FadeOut(badges),
                      *board.move_to_step(3), *board.hud_to_step(3), run_time=1.2)
            for bd in badges:
                bd.clear_updaters()
            dots.clear_updaters()
            at(b, b.mark("victor"))
            vic = board.token("Victor")
            ring = Circle(radius=0.31, stroke_color=PROJ, stroke_width=4)
            ring.add_updater(lambda m: m.move_to(vic.circle.get_center()))
            ring.move_to(vic.circle.get_center())
            self.play(Create(ring), run_time=0.7)
            at(b, b.at_word("sandbags") - 0.1)
            bags = VGroup(*[Square(side_length=0.3, stroke_color=DOC, stroke_width=2, fill_color=DOC,
                                   fill_opacity=0.85).move_to(p)
                            for p in ([1.7, 0.93, 0], [2.07, 0.93, 0], [1.885, 1.26, 0])])
            self.play(LaggedStart(*[FadeIn(s_, scale=0.5) for s_ in bags], lag_ratio=0.5), run_time=1.3)
            at(b, 5.9)
            self.play(*board.move_to_step(4), *board.hud_to_step(4), run_time=1.0)
            card2 = quote_card(["My apartment is gone, but",
                                "if I let them drown, I",
                                "deserve it more."], "Victor · thought · step 4")
            b.wait_until("thought")
            self.play(FadeIn(card2, shift=UP * 0.15), run_time=0.6)

        # ---------------------------------------------------------------- b05
        with self.beat("b05") as b:
            self.play(FadeOut(card2), *board.hud_to_step(5), run_time=0.9)
            b.wait_until("warn")
            banner = Chip("rescuers advised to exit immediately", color=HOT)
            banner.move_to([3.95, 2.4, 0])
            ptr = Arrow(banner.get_bottom() + LEFT * 0.5, g.boxes["bridge"].get_top() + RIGHT * 0.05,
                        buff=0.05, color=HOT, stroke_width=3, max_tip_length_to_length_ratio=0.3)
            self.play(FadeIn(banner, shift=DOWN * 0.15), GrowArrow(ptr),
                      Wiggle(g.nodes["bridge"], rotation_angle=0.04 * TAU), run_time=1.0)
            b.wait_until("stay")
            t_bridge = ValueTracker(4)
            cnt_lab = T("on the bridge:", size=26, color=INK)
            cnt_num = DecimalNumber(4, num_decimal_places=0, font_size=36, color=HOT)
            cnt_num.add_updater(lambda m: (m.set_value(t_bridge.get_value()), m.next_to(cnt_lab, RIGHT, buff=0.15)))
            cnt = VGroup(cnt_lab, cnt_num)
            cnt_lab.move_to([3.85 + cnt_lab.width / 2, 0.62, 0])
            cnt_num.next_to(cnt_lab, RIGHT, buff=0.15)
            self.play(*board.move_to_step(5), FadeIn(cnt, shift=UP * 0.1),
                      t_bridge.animate.set_value(6), run_time=1.4)
            at(b, b.at_word("Six"))
            self.play(Indicate(cnt_num), run_time=0.8)
            try:
                tm = b.at_word("Mei-Lin")
            except Exception:
                tm = b.at_word("May")
            at(b, tm)
            self.play(Indicate(board.token("Mei-Lin")), run_time=0.8)
            self.play(FadeOut(*self.mobjects), run_time=max(0.5, b.remaining()))
