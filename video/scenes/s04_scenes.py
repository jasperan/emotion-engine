import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from scenes._shared import *  # noqa: E402,F401,F403
from script import PERSONAS  # noqa: E402


def _initials(name):
    p = name.split()
    return (p[0][0] + p[-1][0]).upper()


def _at(b, t):
    """Hold until beat offset t (seconds)."""
    b.wait(max(0.0, t - b.elapsed()))


def _scene_ring(mobs, pad_w=0.8, pad_h=0.8, dy=0.0):
    """GRAPH dashed ellipse loosely wrapping a location group (box + tokens)."""
    g = VGroup(*mobs)
    ell = Ellipse(width=g.width + pad_w, height=g.height + pad_h)
    ell.move_to(g.get_center() + UP * dy)
    ring = DashedVMobject(ell, num_dashes=44, dashed_ratio=0.55)
    ring.set_stroke(GRAPH, 3.5)
    return ring


def _badge(n, color=HILITE):
    c = Circle(radius=0.2, stroke_color=color, stroke_width=2, fill_color=color, fill_opacity=1)
    t = T(str(n), size=24, color=BG, weight=BOLD).move_to(c)
    return VGroup(c, t)


def _bubble(text, w=1.8):
    box = RoundedRectangle(corner_radius=0.18, width=w, height=0.62, stroke_color=DOC,
                           stroke_width=2.5, fill_color=PANEL, fill_opacity=1)
    lab = T(text, size=22, color=DOC).move_to(box)
    lab.set_z_index(2)
    return VGroup(box, lab)


class S04_Scenes(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 1 · The machine", "scenes")

        # ------------------------------------------------------------------ the map + tokens
        fm = FloodMap(label_size=22)
        fm.shift(DOWN * 0.6)

        order = {
            "shelter": ["Sarah Chen", "Elena Rodriguez", "Aisha Patel"],
            "street": ["Marcus Thompson", "Bobby Williams"],
            "rooftop": ["Jake Miller", "Mei-Lin Wu"],
            "bridge": ["Victor Kozlov"],
        }
        for loc, names in order.items():
            assert all(PERSONAS[n]["loc"] == loc for n in names)
        toks = {}
        for loc, names in order.items():
            side = UP if loc == "rooftop" else DOWN
            for i, n in enumerate(names):
                t = AgentToken(_initials(n), n.split()[0], accent=ROW)
                pos = fm.slot(loc, i, len(names), side, gap=0.95 if len(names) == 3 else 1.25,
                              buff=1.0 if side is UP else 0.7)
                t.shift(pos - t.circle.get_center())
                toks[n] = t
        tok = {n.split()[0]: t for n, t in toks.items()}

        rings = {}
        rings["shelter"] = _scene_ring([tok["Sarah"], tok["Elena"], tok["Aisha"]], pad_w=0.8, pad_h=0.45)
        rings["street"] = _scene_ring([tok["Marcus"], tok["Bobby"]], pad_w=0.9, pad_h=0.45)
        rings["rooftop"] = _scene_ring([tok["Jake"], tok["Mei-Lin"]], pad_w=0.9, pad_h=0.45)
        rings["bridge"] = _scene_ring([tok["Victor"]], pad_w=0.9, pad_h=0.45)

        # ================================================================== b01
        with self.beat("b01") as b:
            self.play(FadeIn(header, shift=DOWN * 0.2),
                      FadeIn(fm.edge_group),
                      LaggedStart(*[FadeIn(n, scale=0.9) for n in fm.node_group], lag_ratio=0.12),
                      run_time=1.4)
            self.play(LaggedStart(*[FadeIn(t, shift=UP * 0.15) for t in toks.values()], lag_ratio=0.15),
                      run_time=2.2)
            b.wait_until("scene")
            self.play(Create(rings["shelter"]), run_time=0.9)
            b.wait(b.until_word("street"))
            self.play(Create(rings["street"]), FadeIn(rings["rooftop"]), FadeIn(rings["bridge"]),
                      run_time=0.7)

        # ================================================================== b02
        shelter_node = fm.nodes["shelter"]
        shelter_toks = [tok["Sarah"], tok["Elena"], tok["Aisha"]]
        keep = {id(m) for m in [shelter_node, rings["shelter"], *shelter_toks]}
        others = [m for m in [fm.edge_group, *[n for k, n in fm.nodes.items() if k != "shelter"],
                              *[t for t in toks.values() if id(t) not in keep],
                              rings["street"], rings["rooftop"], rings["bridge"]]]

        def place(t, pos, s):
            c = t.circle.get_center()
            return t.animate.scale(s, about_point=c).shift(pos - c)

        TOK_X = [-2.6, 0.0, 2.6]
        TOK_Y = -0.4
        with self.beat("b02") as b:
            self.play(FadeOut(*others),
                      rings["shelter"].animate.stretch_to_fit_width(9.2).stretch_to_fit_height(5.4)
                      .move_to([0, -0.3, 0]),
                      shelter_node.animate.scale(1.3).move_to([0, 1.8, 0]),
                      *[place(t, np.array([x, TOK_Y, 0]), 1.5) for t, x in zip(shelter_toks, TOK_X)],
                      run_time=0.75)
            # initiator
            b.wait_until("initiator")
            e_labels = []
            for t, e in zip(shelter_toks, (6, 5, 3)):
                lab = T(f"E {e}", size=26, color=MUTED).next_to(t.name_mob, DOWN, buff=0.12)
                e_labels.append(lab)
            ring1 = Circle(radius=0.6, stroke_color=HILITE, stroke_width=4).move_to(tok["Sarah"].circle)
            badge1 = _badge(1).move_to(tok["Sarah"].circle.get_center() + np.array([0.6, 0.6, 0]))
            self.play(LaggedStart(*[FadeIn(l, shift=UP * 0.1) for l in e_labels], lag_ratio=0.2),
                      Create(ring1), FadeIn(badge1, scale=0.6), run_time=0.9)
            # first speaker's bubble
            bubbles = [_bubble("Follow me."), _bubble("I can help."), _bubble("Okay.")]
            for bub, x in zip(bubbles, TOK_X):
                bub.move_to([x, 0.85, 0])
            _at(b, 2.1)
            self.play(FadeIn(bubbles[0], shift=UP * 0.2, scale=0.8), run_time=0.5)
            # the order of speakers in the 'extraverted' sentence: highlight E 6 as the max
            _at(b, b.at_word("others"))
            self.play(Indicate(e_labels[0], color=HILITE), run_time=0.7)
            # cap
            b.wait_until("cap")
            badge2 = _badge(2).move_to(tok["Elena"].circle.get_center() + np.array([0.6, 0.6, 0]))
            badge3 = _badge(3).move_to(tok["Aisha"].circle.get_center() + np.array([0.6, 0.6, 0]))
            cap_chip = Chip("max 3 turns", MUTED, font_size=SMALL).move_to([0, -2.35, 0])
            arrows = []
            for i in range(2):
                a = Arrow(bubbles[i].get_right(), bubbles[i + 1].get_left(), buff=0.06,
                          stroke_width=4, color=DOC, max_tip_length_to_length_ratio=0.5)
                arrows.append(a)
            self.play(FadeIn(badge2, scale=0.6), FadeIn(badge3, scale=0.6),
                      FadeIn(cap_chip, shift=UP * 0.15), run_time=0.7)
            self.play(FadeIn(bubbles[1], shift=UP * 0.2, scale=0.8), Create(arrows[0]), run_time=0.6)
            _at(b, b.at_word("hears") - 0.5)
            self.play(FadeIn(bubbles[2], shift=UP * 0.2, scale=0.8), Create(arrows[1]), run_time=0.6)
            _at(b, b.at_word("hears"))
            self.play(ShowPassingFlash(arrows[0].copy().set_color(HILITE), time_width=0.6),
                      ShowPassingFlash(arrows[1].copy().set_color(HILITE), time_width=0.6),
                      run_time=1.0)

        # ================================================================== b03
        DUR = [("shelter", 3.0), ("street", 2.0), ("rooftop", 2.5), ("bridge", 1.0)]
        S = 0.5
        ROWS_Y = [1.1, 0.35, -0.4, -1.15]
        X0L, X0R = -5.05, 1.55
        AX_Y = -1.6

        def row_labels(xr):
            return VGroup(*[T(n, size=22, color=MUTED).next_to([xr - 0.15, y, 0], LEFT, buff=0.0)
                            for (n, _), y in zip(DUR, ROWS_Y)])

        def axis(x0):
            ax = Arrow([x0, AX_Y, 0], [x0 + 4.6, AX_Y, 0], buff=0, stroke_width=3, color=MUTED,
                       max_tip_length_to_length_ratio=0.05, tip_length=0.18)
            lab = T("time", size=22, color=MUTED).next_to(ax.get_start(), LEFT, buff=0.15)
            return VGroup(ax, lab)

        def bar(x, y, w):
            r = Rectangle(width=max(w, 0.001), height=0.42, stroke_width=0, fill_color=ROW,
                          fill_opacity=0.95)
            r.move_to([x + max(w, 0.001) / 2, y, 0])
            return r

        lbl_l, lbl_r = row_labels(X0L), row_labels(X0R)
        ax_l, ax_r = axis(X0L), axis(X0R)
        divider = Line([0, 2.3, 0], [0, -2.6, 0], stroke_color=FAINT, stroke_width=2)
        tL, tR = ValueTracker(0), ValueTracker(0)
        bars_l = VGroup(*[always_redraw(lambda d=d, y=y: bar(X0L, y, min(tL.get_value(), d) * S))
                          for (_, d), y in zip(DUR, ROWS_Y)])
        offs = np.cumsum([0] + [d for _, d in DUR])[:-1]
        bars_r = VGroup(*[always_redraw(
            lambda d=d, y=y, o=o: bar(X0R + o * S, y, max(0.0, min(tR.get_value() - o, d)) * S))
            for (_, d), y, o in zip(DUR, ROWS_Y, offs)])

        with self.beat("b03") as b:
            self.play(FadeOut(*[m for m in self.mobjects if m is not header]),
                      LaggedStart(Create(ax_l), Create(ax_r), FadeIn(divider), lag_ratio=0.3),
                      run_time=1.0)
            self.play(LaggedStart(FadeIn(lbl_l, shift=RIGHT * 0.2), FadeIn(lbl_r, shift=RIGHT * 0.2),
                                  lag_ratio=0.4), run_time=1.0)
            self.add(bars_l, bars_r)
            b.wait_until("parallel")
            title_l = T("vLLM", size=HEADING, color=PROJ).move_to([-3.9, 2.15, 0])
            self.play(FadeIn(title_l, shift=DOWN * 0.15),
                      tL.animate.set_value(3.0).set_rate_func(linear), run_time=1.2)
            # wall-clock brace for vLLM
            bl = Line([X0L, AX_Y - 0.05, 0], [X0L + 3.0 * S, AX_Y - 0.05, 0])
            brace_l = Brace(bl, DOWN, buff=0.12, color=PROJ)
            wc_l = T("wall clock", size=22, color=PROJ).next_to(brace_l, DOWN, buff=0.1)
            self.play(GrowFromCenter(brace_l), FadeIn(wc_l, shift=UP * 0.1), run_time=0.7)
            _at(b, b.at_word("batched"))
            chip = Chip("GPU batch", PROJ, font_size=SMALL).next_to(title_l, RIGHT, buff=0.35)
            self.play(FadeIn(chip, shift=LEFT * 0.15), run_time=0.6)
            b.wait_until("seq")
            title_r = T("Ollama", size=HEADING, color=DOC).move_to([3.6, 2.15, 0])
            self.play(FadeIn(title_r, shift=DOWN * 0.15),
                      tR.animate.set_value(8.5).set_rate_func(linear), run_time=1.5)
            br = Line([X0R, AX_Y - 0.05, 0], [X0R + 8.5 * S, AX_Y - 0.05, 0])
            brace_r = Brace(br, DOWN, buff=0.12, color=DOC)
            wc_r = T("wall clock", size=22, color=DOC).next_to(brace_r, DOWN, buff=0.1)
            cap = T("same work, longer wall clock", size=26, color=MUTED, slant=ITALIC).move_to([0, -3.1, 0])
            self.play(GrowFromCenter(brace_r), FadeIn(wc_r, shift=UP * 0.1),
                      FadeIn(cap, shift=UP * 0.1), run_time=0.45)

        # ================================================================== b04
        STEP_X = [-3.0, 0.7, 4.4]
        top_y, bot_y = 1.15, -1.7

        def timeline(y):
            line = Arrow([-4.2, y, 0], [5.7, y, 0], buff=0, stroke_width=3, color=MUTED,
                         tip_length=0.18, max_tip_length_to_length_ratio=0.05)
            ticks = VGroup(*[Line([x, y - 0.12, 0], [x, y + 0.12, 0], stroke_color=MUTED, stroke_width=3)
                             for x in STEP_X])
            labs = VGroup(*[T(f"step {i + 1}", size=22, color=MUTED).move_to([x, y - 0.42, 0])
                            for i, x in enumerate(STEP_X)])
            return VGroup(line, ticks, labs)

        tl_top, tl_bot = timeline(top_y), timeline(bot_y)
        lab_without = T("without", size=26, color=INK).move_to([-5.4, top_y + 0.6, 0])
        lab_with = VGroup(T("with", size=26, color=INK), T("reaction round", size=26, color=INK)
                          ).arrange(DOWN, buff=0.08, aligned_edge=LEFT).move_to([-5.0, bot_y + 0.75, 0])
        lab_with.align_to([-6.2, 0, 0], LEFT)
        lab_without.align_to([-6.2, 0, 0], LEFT)
        # chips
        p_top = Chip("proposal", DOC, font_size=SMALL).move_to([STEP_X[0], top_y + 0.6, 0])
        a_top = Chip("answer", PROJ, font_size=SMALL).move_to([STEP_X[2], top_y + 0.6, 0])
        arc = CurvedArrow(p_top.get_top() + UP * 0.05, a_top.get_top() + UP * 0.05, angle=-TAU / 9,
                          color=DOC, stroke_width=4, tip_length=0.2)
        p_bot = Chip("proposal", DOC, font_size=SMALL).move_to([STEP_X[0], bot_y + 1.5, 0])
        a_bot = Chip("answer", PROJ, font_size=SMALL).move_to([STEP_X[0], bot_y + 0.5, 0])
        down = Arrow(p_bot.get_bottom(), a_bot.get_top(), buff=0.05, stroke_width=4, color=PROJ,
                     tip_length=0.15, max_tip_length_to_length_ratio=0.6)
        verbs = ["speak", "accept", "reject", "counter", "help", "wait"]
        vchips = [Chip(v, MUTED, font_size=SMALL) for v in verbs]
        VGroup(*vchips).arrange(RIGHT, buff=0.2).move_to([0, -2.9, 0])

        with self.beat("b04") as b:
            self.play(FadeOut(*[m for m in self.mobjects if m is not header]), run_time=0.7)
            self.play(Create(tl_top[0]), Create(tl_bot[0]), run_time=0.9)
            self.play(FadeIn(tl_top[1]), FadeIn(tl_bot[1]),
                      LaggedStart(*[FadeIn(l, shift=UP * 0.1) for l in [*tl_top[2], *tl_bot[2]]],
                                  lag_ratio=0.1), run_time=1.0)
            b.wait_until("without")
            self.play(FadeIn(lab_without, shift=RIGHT * 0.2), FadeIn(p_top, shift=DOWN * 0.15), run_time=0.6)
            self.play(Create(arc), run_time=1.2)
            self.play(FadeIn(a_top, scale=0.7), Flash(a_top.get_center(), color=PROJ, flash_radius=0.5),
                      run_time=0.6)
            b.wait_until("with")
            self.play(FadeIn(lab_with, shift=RIGHT * 0.2), FadeIn(p_bot, shift=DOWN * 0.15), run_time=0.6)
            self.play(FadeIn(a_bot, scale=0.7), Create(down), run_time=0.6)
            self.play(Flash(a_bot.get_center(), color=PROJ, flash_radius=0.5), run_time=0.5)
            for chip_, w in zip(vchips, verbs):
                _at(b, b.at_word(w) - 0.1)
                self.play(FadeIn(chip_, shift=UP * 0.15), run_time=0.4)
        self.play(FadeOut(*self.mobjects), run_time=0.6)
