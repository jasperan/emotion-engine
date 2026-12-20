import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import PERSONAS  # noqa: E402

MINUS = "\u2212"


def wt(b, t):
    """Hold until beat-relative time t (seconds)."""
    b.wait(max(0.0, t - b.elapsed()))


def pl(scene, b, t_end, *anims, **kw):
    """Play anims so they finish at beat-relative time t_end."""
    scene.play(*anims, run_time=max(0.2, t_end - b.elapsed()), **kw)


def halo(label):
    label.set_stroke(BLACK, width=6, background=True)
    return label


class S09_Opinions(NarratedScene):
    def construct(self):
        play_chapter_card(self, "Part 3", "The social fabric")
        hdr = SectionHeader("Part 3 · The social fabric", "opinions")

        # shared number line state (illustrative stances for Victor / Bobby)
        line = NumberLine(x_range=[-1, 1, 0.5], length=10, color=GRAPH, stroke_width=4,
                          include_ticks=True, tick_size=0.12).move_to([0, -0.3, 0])
        tick_lbls = VGroup(*[
            T(s, size=22, color=MUTED).next_to(line.n2p(v), DOWN, buff=0.22)
            for v, s in ((-1, MINUS + "1"), (0, "0"), (1, "+1"))])
        Lx, Sx = ValueTracker(-0.4), ValueTracker(0.8)

        def person(tracker, name):
            def f():
                d = Dot(line.n2p(tracker.get_value()), radius=0.17, color=ROW).set_z_index(4)
                lab = T(name, size=24, color=ROW).next_to(d, UP, buff=0.18)
                return VGroup(d, lab)
            return always_redraw(f)

        listener, speaker = person(Lx, "Victor"), person(Sx, "Bobby")

        def topic_label(txt):
            return T(txt, size=30, color=GRAPH).next_to(line.n2p(-1), UP, buff=0.55,
                                                        aligned_edge=LEFT)

        topic = topic_label("evacuation")

        # ------------------------------------------------------------------ b01
        with self.beat("b01") as b:
            self.play(FadeIn(hdr), Create(line), run_time=1.6)
            self.play(FadeIn(tick_lbls, shift=UP * 0.1), run_time=0.4)
            b.wait_until("stance")
            self.play(FadeIn(listener, shift=DOWN * 0.4), FadeIn(speaker, shift=DOWN * 0.4),
                      FadeIn(topic, shift=RIGHT * 0.2), run_time=0.8)
            wt(b, b.at_word("minus"))
            self.play(Indicate(tick_lbls[0], color=HILITE), run_time=0.6)
            wt(b, b.at_word("plus"))
            self.play(Indicate(tick_lbls[2], color=HILITE), run_time=0.6)
            wt(b, b.at_word("evacuation"))
            self.play(Indicate(topic, color=HILITE), run_time=0.7)
            for word, txt in (("bridge", "bridge"), ("leadership", "leadership")):
                wt(b, b.at_word(word) - 0.1)
                new = topic_label(txt)
                self.play(FadeOut(topic, run_time=0.25))
                self.play(FadeIn(new, shift=RIGHT * 0.15), run_time=0.3)
                topic = new
            wt(b, b.mark("topics") - 0.55)
            new = topic_label("evacuation")
            self.play(FadeOut(topic, run_time=0.25))
            self.play(FadeIn(new), run_time=0.3)
            topic = new
            b.wait_until("topics")
            words = VGroup(*[T(w, size=30, color=DOC) for w in
                             "We need to evacuate across the bridge now".split()])
            words.arrange(RIGHT, buff=0.22).move_to([0, 2.25, 0])
            self.play(FadeIn(words, shift=DOWN * 0.2), run_time=0.5)
            w_ev, w_br = words[3], words[6]
            self.play(Indicate(w_ev, color=HILITE), Indicate(w_br, color=HILITE), run_time=0.7)
            chip_ev = Chip("evacuation", GRAPH, font_size=24).move_to([w_ev.get_x() - 1.3, 1.2, 0])
            chip_br = Chip("bridge", GRAPH, font_size=24).move_to([w_br.get_x() + 1.0, 1.2, 0])
            arr_ev = Arrow(w_ev.get_bottom(), chip_ev.get_top(), buff=0.08, color=GRAPH,
                           stroke_width=3, tip_length=0.15)
            arr_br = Arrow(w_br.get_bottom(), chip_br.get_top(), buff=0.08, color=GRAPH,
                           stroke_width=3, tip_length=0.15)
            pl(self, b, b.duration - 0.2, GrowArrow(arr_ev), GrowArrow(arr_br),
               FadeIn(chip_ev, shift=DOWN * 0.2), FadeIn(chip_br, shift=DOWN * 0.2))

        # ------------------------------------------------------------------ b02
        def X(x):
            return line.n2p(x)

        # factor chip row (built once; first 7 elements shown now, 'distance' later)
        FS = 24
        shift_t = T("shift =", size=26, color=INK)
        c_gap = Chip("gap", GRAPH, font_size=FS)
        c_rate = Chip("\u00d7 0.15", GRAPH, font_size=FS)
        c_inf = Chip("\u00d7 influence", GRAPH, font_size=FS)
        c_tr = Chip("\u00d7 trust", GRAPH, font_size=FS)
        c_op = Chip("\u00d7 openness", GRAPH, font_size=FS)
        c_sp = Chip("\u00d7 speed", GRAPH, font_size=FS)
        c_di = Chip("\u00d7 distance", GRAPH, font_size=FS)
        row1 = VGroup(shift_t, c_gap, c_rate, c_inf, c_tr).arrange(RIGHT, buff=0.3)
        row2 = VGroup(c_op, c_sp, c_di).arrange(RIGHT, buff=0.3)
        row1.move_to([0, 2.4, 0])
        row2.move_to([0, 1.7, 0])
        row2.shift(RIGHT * ((c_di.width + 0.3) / 2))  # row of (op, speed) centred; distance joins later
        row2_shift = (c_di.width + 0.3) / 2
        row = VGroup(row1, row2)
        print(f"[S09] factor rows widths {row1.width:.2f} / {row2.width:.2f}")

        with self.beat("b02") as b:
            self.play(FadeOut(VGroup(words, chip_ev, chip_br, arr_ev, arr_br)), run_time=0.7)
            self.play(Indicate(listener[1], color=HILITE), run_time=0.6)
            b.wait_until("toward")
            push = Arrow(X(-0.4) + RIGHT * 0.25 + UP * 0.9, X(0.8) + LEFT * 0.25 + UP * 0.9,
                         buff=0, color=GRAPH, stroke_width=6, tip_length=0.25)
            self.play(GrowArrow(push), run_time=1.0)
            wt(b, b.at_word("speaker's"))
            bl = Line(X(-0.4) + DOWN * 0.85, X(0.8) + DOWN * 0.85)
            brace = Brace(bl, DOWN, color=HILITE)
            gap_lbl = T("gap = 1.2", size=28, color=HILITE).next_to(brace, DOWN, buff=0.12)
            self.play(GrowFromCenter(brace), FadeIn(gap_lbl, shift=UP * 0.15), run_time=0.8)
            wt(b, b.at_word("shift"))
            self.play(Write(shift_t), run_time=0.5)
            chips = [(b.at_word("gap"), c_gap), (b.at_word("base"), c_rate),
                     (b.at_word("speaker's", 2), c_inf), (b.at_word("trust"), c_tr),
                     (b.at_word("listener's", 2), c_op), (b.at_word("reaction"), c_sp)]
            for i, (t_at, c) in enumerate(chips):
                wt(b, t_at)
                extra = [Indicate(gap_lbl, color=YELLOW)] if i == 0 else []
                self.play(FadeIn(c, shift=DOWN * 0.25), *extra, run_time=0.45)

        # ------------------------------------------------------------------ b03
        with self.beat("b03") as b:
            topic_grp = VGroup(line, tick_lbls, topic)
            self.play(FadeOut(VGroup(push, brace, gap_lbl)),
                      topic_grp.animate.shift(UP * 0.5),
                      VGroup(c_op, c_sp).animate.shift(LEFT * row2_shift),
                      FadeIn(c_di.shift(LEFT * row2_shift), shift=DOWN * 0.25), run_time=0.9)

            axes = Axes(x_range=[0, 2, 0.5], y_range=[0.6, 1.0, 0.1], x_length=4.4, y_length=1.5,
                        tips=False, axis_config={"color": MUTED, "stroke_width": 2,
                                                 "include_ticks": False}).move_to([-2.0, -2.0, 0])
            curve = axes.plot(lambda g: 1 - 0.15 * g, x_range=[0, 2], color=GRAPH, stroke_width=5)
            ylab = VGroup(T("1.0", size=20, color=MUTED).next_to(axes.c2p(0, 1.0), LEFT, buff=0.12),
                          T("0.7", size=20, color=MUTED).next_to(axes.c2p(0, 0.7), LEFT, buff=0.12))
            xlab = VGroup(T("0", size=20, color=MUTED).next_to(axes.c2p(0, 0.6), DOWN, buff=0.12),
                          T("2", size=20, color=MUTED).next_to(axes.c2p(2, 0.6), DOWN, buff=0.12),
                          T("gap", size=20, color=MUTED).next_to(axes.c2p(1, 0.6), DOWN, buff=0.12))
            plot_title = Tx(r"1-0.15\,|\text{gap}|", size=30, color=GRAPH).next_to(
                axes, UP, buff=0.2).align_to(axes, LEFT)
            g = ValueTracker(0.0)
            mk = always_redraw(lambda: Dot(axes.c2p(g.get_value(), 1 - 0.15 * g.get_value()),
                                           radius=0.1, color=HILITE).set_z_index(5))
            mk_val = always_redraw(lambda: DecimalNumber(1 - 0.15 * g.get_value(), num_decimal_places=2,
                                                         font_size=24, color=HILITE).next_to(
                mk, UR, buff=0.12))
            wt(b, 1.0)
            self.play(Create(axes), FadeIn(ylab), FadeIn(xlab), run_time=1.2)
            self.play(Create(curve), FadeIn(plot_title, shift=UP * 0.1), run_time=1.2)
            self.play(FadeIn(mk), FadeIn(mk_val), run_time=0.3)
            pl(self, b, b.mark("clamp") - 0.2, g.animate.set_value(1.2))
            b.wait_until("clamp")
            cap = Chip("cap \u00b10.3", HOT, font_size=FS + 2).move_to([3.7, -1.35, 0])
            ign = Chip("ignore < 0.001", MUTED, font_size=FS + 2).move_to([3.7, -2.3, 0])
            self.play(Lx.animate.set_value(-0.3), run_time=0.9)
            wt(b, b.at_word("capped") - 0.1)
            self.play(FadeIn(cap, shift=LEFT * 0.25), run_time=0.5)
            wt(b, b.at_word("thousandth") - 0.1)
            self.play(FadeIn(ign, shift=LEFT * 0.25), run_time=0.5)
            self.play(Indicate(cap.label, color=HILITE), run_time=0.7)

        # ------------------------------------------------------------------ b04
        SD = [0.52, 0.44, 0.33, 0.22, 0.14, 0.11, 0.09]
        with self.beat("b04") as b:
            self.play(FadeOut(VGroup(topic_grp, listener, speaker, row, axes, curve, ylab, xlab,
                                     plot_title, mk, mk_val, cap, ign)), run_time=0.5)
            line2 = NumberLine(x_range=[-1, 1, 0.5], length=10, color=GRAPH, stroke_width=4,
                               include_ticks=True, tick_size=0.12).move_to([0, 1.35, 0])
            tl2 = VGroup(*[T(s_, size=22, color=MUTED).next_to(line2.n2p(v), DOWN, buff=0.2)
                           for v, s_ in ((-1, MINUS + "1"), (0, "0"), (1, "+1"))])
            z = np.linspace(-1, 1, 10)
            z = (z + np.array([0.1, -0.15, 0.2, -0.05, 0.12, -0.1, 0.05, -0.2, 0.15, -0.08]) * 0.6)
            z = (z - z.mean()) / z.std()
            tt = ValueTracker(0.0)

            def sd():
                return float(np.interp(tt.get_value(), range(len(SD)), SD))

            dots = always_redraw(lambda: VGroup(*[
                Dot(line2.n2p(0.1 + sd() * zi), radius=0.1, color=GRAPH) for zi in z]))
            ax = Axes(x_range=[0, 6, 1], y_range=[0, 0.6, 0.1], x_length=7.5, y_length=2.5,
                      tips=False, axis_config={"color": MUTED, "stroke_width": 2,
                                               "include_ticks": False}).move_to([0.4, -1.5, 0])
            xl = VGroup(*[T(str(i), size=20, color=MUTED).next_to(ax.c2p(i, 0), DOWN, buff=0.12)
                          for i in range(0, 7)])
            xt = T("step", size=22, color=MUTED).next_to(ax.c2p(6, 0), RIGHT, buff=0.2)
            yt = T("std dev", size=22, color=MUTED).next_to(ax.c2p(0, 0.6), UP, buff=0.15).align_to(ax.c2p(0, 0.6), LEFT)
            yl = VGroup(*[T(s_, size=20, color=MUTED).next_to(ax.c2p(0, v), LEFT, buff=0.12)
                          for v, s_ in ((0, "0"), (0.3, "0.3"), (0.6, "0.6"))])
            thr = DashedLine(ax.c2p(0, 0.15), ax.c2p(6, 0.15), color=HILITE, dash_length=0.12,
                             stroke_width=3)
            thr_l = T("0.15", size=22, color=HILITE).next_to(ax.c2p(0, 0.15), LEFT, buff=0.12)

            def series():
                t = max(tt.get_value(), 0.001)
                pts = [ax.c2p(i, SD[i]) for i in range(len(SD)) if i < t] + [ax.c2p(t, sd())]
                m = VMobject(stroke_color=GRAPH, stroke_width=5)
                m.set_points_as_corners(pts if len(pts) > 1 else pts * 2)
                head = Dot(pts[-1], radius=0.09, color=GRAPH)
                return VGroup(m, head)

            chart_line = always_redraw(series)
            self.play(Create(line2), FadeIn(tl2), FadeIn(dots, lag_ratio=0.1), run_time=0.8)
            b.wait_until("tracker")
            self.play(Create(ax), FadeIn(xl), FadeIn(xt), FadeIn(yt), FadeIn(yl), run_time=1.3)
            self.play(Create(thr), FadeIn(thr_l, shift=RIGHT * 0.1), run_time=0.8)
            self.add(chart_line)
            b.wait_until("tip")
            t_cross = b.at_word("tipping")
            cross_t = 3 + (0.22 - 0.15) / (0.22 - 0.14)
            self.play(tt.animate.set_value(cross_t), run_time=max(0.5, t_cross - b.elapsed()),
                      rate_func=linear)
            stamp = Stamp("TIPPING POINT", PROJ, size=LABEL + 4).move_to(ax.c2p(4.5, 0.4))
            self.play(FadeIn(stamp, scale=1.4), Flash(Dot(ax.c2p(cross_t, 0.15)), color=PROJ,
                                                      flash_radius=0.35), run_time=0.5)
            pl(self, b, b.duration - 0.35, tt.animate.set_value(6), rate_func=linear)

        # ------------------------------------------------------------------ b05
        with self.beat("b05") as b:
            self.play(FadeOut(VGroup(line2, tl2, dots, ax, xl, xt, yt, yl, thr, thr_l, stamp,
                                     chart_line)), run_time=0.6)
            names = ["Bobby Williams", "Sarah Chen", "Elena Rodriguez", "Marcus Thompson",
                     "Victor Kozlov", "Aisha Patel", "Jake Miller", "Mei-Lin Wu"]
            angles = [90, 45, 0, -45, -90, -135, 180, 135]
            center = np.array([0, -0.15, 0])
            toks, labs = {}, {}
            for nm, ang in zip(names, angles):
                first = nm.split()[0]
                ini = "".join(w[0] for w in nm.replace("-", " ").split()[:2])
                pos = center + np.array([4.6 * np.cos(np.radians(ang)), 2.15 * np.sin(np.radians(ang)), 0])
                tk = AgentToken(ini, None, accent=ROW, radius=0.4).move_to(pos)
                out = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0])
                dirn = out / np.linalg.norm(out)
                lab = T(first, size=20, color=MUTED).next_to(tk.circle.get_center() + dirn * 0.34,
                                                             dirn, buff=0.12)
                toks[first], labs[first] = tk, lab
            edges = [("Bobby", "Elena"), ("Bobby", "Marcus"), ("Bobby", "Victor"),
                     ("Bobby", "Aisha"), ("Bobby", "Jake"), ("Bobby", "Mei-Lin"),
                     ("Sarah", "Victor"), ("Sarah", "Elena"), ("Aisha", "Victor"),
                     ("Jake", "Mei-Lin"), ("Marcus", "Elena")]
            arrows = {}
            for a_, b_ in edges:
                arrows[(a_, b_)] = Arrow(toks[a_].circle.get_center(), toks[b_].circle.get_center(),
                                         buff=0.46, color=GRAPH, stroke_width=3, tip_length=0.18,
                                         max_tip_length_to_length_ratio=0.25).set_z_index(1)
            self.play(LaggedStart(*[FadeIn(VGroup(toks[k], labs[k]), scale=0.6) for k in toks],
                                  lag_ratio=0.12), run_time=1.2)
            pl(self, b, b.mark("spreader") - 0.1,
               LaggedStart(*[Create(a) for a in arrows.values()], lag_ratio=0.15))
            b.wait_until("spreader")
            bobby = toks["Bobby"]
            ring = Circle(radius=0.62, stroke_color=HILITE, stroke_width=4).move_to(
                bobby.circle.get_center())
            sp_lbl = T("super-spreader", size=24, color=HILITE).next_to(ring, RIGHT, buff=0.2)
            self.play(bobby.animate.scale(1.4), labs["Bobby"].animate.shift(UP * 0.15),
                      Create(ring), FadeIn(sp_lbl, shift=LEFT * 0.2), run_time=0.8)
            out_arrows = [a for (a_, _), a in arrows.items() if a_ == "Bobby"]
            self.play(*[ShowPassingFlash(a.copy().set_color(HILITE), time_width=0.6)
                        for a in out_arrows], run_time=1.2)
            self.play(Indicate(sp_lbl, color=HILITE), run_time=0.7)
            b.wait_until("anchor")
            vic = toks["Victor"]
            anchor = Chip("anchor", ROW, font_size=24).next_to(vic, RIGHT, buff=0.35)
            self.play(FadeIn(anchor, shift=LEFT * 0.25), Indicate(vic.initials, color=HILITE),
                      run_time=0.7)
            in_arrows = [a for (_, b_), a in arrows.items() if b_ == "Victor"]
            self.play(*[ShowPassingFlash(a.copy().set_color(ROW), time_width=0.6)
                        for a in in_arrows], run_time=1.0)
            wt(b, b.duration - 0.6)
            self.play(FadeOut(*self.mobjects), run_time=0.6)
