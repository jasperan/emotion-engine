import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import *  # noqa: E402,F401,F403
from lib.components import _btext  # noqa: E402
from scenes._shared import *  # noqa: E402,F401,F403
from script import RUMOR_PAIRS  # noqa: E402


def to(b, t):
    """Hold until beat-time t (seconds from beat start)."""
    b.wait(max(0.0, t - b.elapsed()))


def lerp_col(c0, c1, a):
    return interpolate_color(ManimColor(c0), ManimColor(c1), float(np.clip(a, 0, 1)))


# ------------------------------------------------------------------ rumor card with swappable words
def fid_col(f):
    return PROJ if f >= 84 else (DOC if f >= 69 else HOT)


class WordCard(VGroup):
    """A framed multi-line sentence built from one mobject per word (so single words can swap).

    lines: list of list[str]. Attributes: frame, words (list per line of Mobject), s (scale factor).
    """

    SIZE = 26
    GAP = 0.17
    PITCH = 0.55

    def __init__(self, lines, hot=(), frame_words=None, color=DOC):
        super().__init__()
        self.s = 1.0
        self.texts = [list(l) for l in lines]
        self.words = []
        self.dys = []
        hot = set(hot)
        for li, line in enumerate(lines):
            row, dys = [], []
            for wi, w in enumerate(line):
                m, dy = _btext(w, self.SIZE, HOT if (li, wi) in hot else INK)
                row.append(m)
                dys.append(dy)
            self.words.append(row)
            self.dys.append(dys)
        frame_lines = frame_words or lines
        wmax = 0
        for line in frame_lines:
            tot = sum(_btext(w, self.SIZE)[0].width for w in line) + self.GAP * (len(line) - 1)
            wmax = max(wmax, tot)
        n = len(lines)
        self.frame = RoundedRectangle(corner_radius=0.14, width=wmax + 0.6,
                                      height=self.PITCH * n + 0.35, stroke_color=color,
                                      stroke_width=2.5, fill_color=PANEL, fill_opacity=1.0)
        self.add(self.frame)
        for li in range(n):
            self._place_line(li, self.frame.get_center())
            for m in self.words[li]:
                m.set_z_index(2)
                self.add(m)

    def _line_y(self, center, li):
        n = len(self.words)
        return center[1] + (n - 1) / 2 * self.PITCH * self.s - li * self.PITCH * self.s

    def _targets(self, li, center, widths):
        gap = self.GAP * self.s
        tot = sum(widths) + gap * (len(widths) - 1)
        x = center[0] - tot / 2
        out = []
        for w, dy in zip(widths, self.dys[li]):
            out.append(np.array([x + w / 2, self._line_y(center, li) + dy, 0.0]))
            x += w + gap
        return out

    def _place_line(self, li, center):
        widths = [m.width for m in self.words[li]]
        for m, p in zip(self.words[li], self._targets(li, center, widths)):
            m.move_to(p)

    def swap(self, li, wi, new_text, color=HOT):
        """Animations that replace word (li, wi) in place: FadeOut old, FadeIn new, neighbours slide."""
        center = self.frame.get_center()
        old = self.words[li][wi]
        new, dy = _btext(new_text, self.SIZE, color)
        new.scale(self.s)
        dy *= self.s
        new.set_z_index(2)
        self.words[li][wi] = new
        self.dys[li][wi] = dy
        widths = [m.width for m in self.words[li]]
        targets = self._targets(li, center, widths)
        new.move_to(targets[wi])
        anims = [FadeOut(old, shift=DOWN * 0.15), FadeIn(new, shift=DOWN * 0.15)]
        for j, m in enumerate(self.words[li]):
            if j != wi:
                anims.append(m.animate.move_to(targets[j]))
        self.add(new)
        self.remove(old)
        return anims


def pill_row_label(text, color, size=20):
    return T(text, size=size, color=color)


def math_chip(tex, color, size=26):
    m = Tx(tex, size=size, color=color)
    box = RoundedRectangle(corner_radius=0.2, width=m.width + 0.5, height=m.height + 0.34,
                           stroke_color=color, stroke_width=2.5, fill_color=color,
                           fill_opacity=0.1)
    m.move_to(box)
    return VGroup(box, m)


class S10_TrustRumor(NarratedScene):
    def construct(self):
        header = SectionHeader("Part 3 · The social fabric", "trust & rumors")

        # =====================================================================  b01 trust gauge
        GX0, GX1 = -2.9, 2.9

        def gx(v):
            return GX0 + (v - 1) / 9 * (GX1 - GX0)

        with self.beat("b01") as b:
            marcus = AgentToken("MT", "Marcus", ROW, radius=0.42).move_to([-4.9, 0, 0])
            bobby = AgentToken("BW", "Bobby", ROW, radius=0.42).move_to([4.9, 0, 0])
            link = Line([-4.4, 0, 0], [4.4, 0, 0], stroke_color=GRAPH, stroke_width=3,
                        stroke_opacity=0.7)
            self.play(FadeIn(header), FadeIn(marcus, shift=RIGHT * 0.3),
                      FadeIn(bobby, shift=LEFT * 0.3), Create(link), run_time=1.5)

            to(b, b.mark("trust"))
            track = Line([GX0, 0, 0], [GX1, 0, 0], stroke_color=MUTED, stroke_width=6)
            ticks = VGroup(*[Line([gx(v), -0.14, 0], [gx(v), 0.14, 0], stroke_color=MUTED,
                                  stroke_width=2.5) for v in range(1, 11)])
            tick_lbls = VGroup(*[T(str(v), 24, MUTED).move_to([gx(v), -0.5, 0]) for v in (1, 5, 10)])
            cap = T("trust", 30, INK).move_to([0, 1.5, 0])
            tr = ValueTracker(5)

            def needle():
                v = tr.get_value()
                x = gx(v)
                col = lerp_col(ROW, PROJ, (v - 5) / 2)
                tri = Triangle(fill_color=col, fill_opacity=1, stroke_width=0).scale(0.17)
                tri.rotate(PI).move_to([x, 0.27, 0])
                num = Integer(int(round(v)), font_size=34, color=col).move_to([x, 0.78, 0])
                return VGroup(tri, num)

            nd = always_redraw(needle)
            self.play(Create(track), FadeIn(ticks, lag_ratio=0.05), FadeIn(tick_lbls),
                      FadeIn(cap, shift=DOWN * 0.2), FadeIn(nd), run_time=1.3)
            self.play(Indicate(tick_lbls[1], color=HILITE), run_time=0.7)

            to(b, b.mark("signal"))
            self.play(tr.animate.set_value(7), run_time=0.9)
            brace = BraceBetweenPoints([gx(5), -0.75, 0], [gx(7), -0.75, 0], direction=DOWN,
                                       color=PROJ)
            plus2 = T("+2", 28, PROJ, weight=BOLD).next_to(brace, DOWN, buff=0.1)
            self.play(GrowFromCenter(brace), FadeIn(plus2, shift=UP * 0.15), run_time=0.7)

            to(b, b.at_word("told"))
            warm = Chip("Marcus is warming toward you", DOC, font_size=24)
            warm.move_to([6.4 - warm.width / 2, 1.75, 0])
            ptr = Line([4.9, warm.get_bottom()[1] - 0.02, 0], [4.9, 0.55, 0], stroke_color=DOC,
                       stroke_width=2.5)
            self.play(FadeIn(warm, shift=DOWN * 0.2, scale=0.9), Create(ptr), run_time=0.7)

            to(b, b.at_word("growing"))
            ghost_tri = Triangle(fill_color=HOT, fill_opacity=0.5, stroke_width=0).scale(0.17)
            ghost_tri.move_to([gx(3), -0.28, 0])
            distant = Chip("growing distant", HOT, font_size=22).move_to([4.9, -1.7, 0])
            distant.fade_to(0.8)
            gptr = Line([4.9, -1.38, 0], [4.9, -0.95, 0], stroke_color=HOT, stroke_width=2,
                        stroke_opacity=0.6)
            self.play(FadeIn(distant, shift=UP * 0.2), Create(gptr), FadeIn(ghost_tri),
                      run_time=0.7)
        stage1 = Group(marcus, bobby, link, track, ticks, tick_lbls, cap, nd, brace, plus2, warm,
                       ptr, ghost_tri, distant, gptr)

        # =====================================================================  b02 theory of mind
        with self.beat("b02") as b:
            self.play(FadeOut(stage1), run_time=0.6)
            nd.clear_updaters()
            aisha = AgentToken("AP", "Aisha", ROW, radius=0.36).move_to([-4.6, -1.4, 0])
            bob2 = AgentToken("BW", "Bobby", ROW, radius=0.36).move_to([-0.9, -1.4, 0])
            stranger = AgentToken("?", "stranger", MUTED, radius=0.36).move_to([3.2, -1.4, 0])
            watch = DashedLine(aisha.circle.get_right() + RIGHT * 0.08,
                               bob2.circle.get_left() + LEFT * 0.08, stroke_color=GRAPH,
                               stroke_width=3, dash_length=0.14)
            help_arrow = Arrow(bob2.circle.get_right() + RIGHT * 0.1,
                               stranger.circle.get_left() + LEFT * 0.1, buff=0,
                               stroke_width=5, color=PROJ, max_tip_length_to_length_ratio=0.15)
            help_chip = Chip("help", PROJ, font_size=22).move_to([1.15, -0.8, 0])
            self.play(FadeIn(aisha), FadeIn(bob2), FadeIn(stranger), Create(watch), run_time=1.0)
            self.play(Create(help_arrow), FadeIn(help_chip, shift=DOWN * 0.15), run_time=0.8)

            to(b, b.mark("belief"))
            bubble_t = T("Bobby helps others in trouble", 26, INK)
            bubble = RoundedRectangle(corner_radius=0.3, width=bubble_t.width + 0.6,
                                      height=bubble_t.height + 0.55, stroke_color=GRAPH,
                                      stroke_width=3, fill_color=GRAPH, fill_opacity=0.12)
            bubble.move_to([-2.0, 1.55, 0])
            bubble_t.move_to(bubble)
            tail = VGroup(Circle(radius=0.1, stroke_color=GRAPH, stroke_width=3).move_to(
                              [-4.55, 0.7, 0]),
                          Circle(radius=0.06, stroke_color=GRAPH, stroke_width=3).move_to(
                              [-4.6, 0.15, 0]))
            self.play(FadeIn(tail, lag_ratio=0.4), Create(bubble), Write(bubble_t),
                      run_time=1.6)

            to(b, b.at_word("help"))
            self.play(ShowPassingFlash(help_arrow.copy().set_color(HILITE), time_width=0.8),
                      Indicate(help_chip, color=HILITE), run_time=1.0)

            to(b, b.mark("conf"))
            conf = ValueTracker(0.45)
            bar_x0, bar_w = -3.6, 4.2
            frame = RoundedRectangle(corner_radius=0.05, width=bar_w, height=0.3,
                                     stroke_color=MUTED, stroke_width=2.5)
            frame.move_to([bar_x0 + bar_w / 2, 0.15, 0])

            def fill():
                w = max(0.01, bar_w * conf.get_value())
                r = Rectangle(width=w, height=0.3 - 0.06, stroke_width=0, fill_color=GRAPH,
                              fill_opacity=0.95)
                r.move_to([bar_x0 + w / 2, 0.15, 0])
                return r

            fill_m = always_redraw(fill)
            conf_lbl = T("confidence", 24, MUTED).move_to([bar_x0 + 0.6, 0.62, 0])
            conf_num = always_redraw(
                lambda: DecimalNumber(conf.get_value(), num_decimal_places=2, font_size=32,
                                      color=INK).next_to(frame, RIGHT, buff=0.25))
            self.play(Create(frame), FadeIn(fill_m), FadeIn(conf_lbl, shift=DOWN * 0.15),
                      FadeIn(conf_num), run_time=0.8)

            to(b, b.at_word("grows"))
            self.play(ShowPassingFlash(help_arrow.copy().set_color(HILITE), time_width=0.8),
                      Indicate(help_chip, color=HILITE), conf.animate.set_value(0.65), run_time=0.9)
            to(b, b.at_word("every") + 0.15)
            self.play(ShowPassingFlash(help_arrow.copy().set_color(HILITE), time_width=0.8),
                      Indicate(help_chip, color=HILITE), conf.animate.set_value(0.85), run_time=0.9)
        stage2 = Group(aisha, bob2, stranger, watch, help_arrow, help_chip, bubble, bubble_t, tail,
                       frame, fill_m, conf_lbl, conf_num)

        # =====================================================================  b03 rumor chain
        with self.beat("b03") as b:
            self.play(FadeOut(stage2), run_time=0.6)
            fill_m.clear_updaters()
            conf_num.clear_updaters()
            xs = [-4.7, -1.57, 1.57, 4.7]
            toks = [AgentToken(i, n, ROW, radius=0.32).move_to([x, -1.55, 0])
                    for x, (i, n) in zip(xs, [("MT", "Marcus"), ("ER", "Elena"), ("JM", "Jake"),
                                              ("VK", "Victor")])]
            links = [Arrow(toks[i].circle.get_right() + RIGHT * 0.1,
                           toks[i + 1].circle.get_left() + LEFT * 0.1, buff=0, stroke_width=3,
                           color=FAINT, max_tip_length_to_length_ratio=0.12) for i in range(3)]
            card = WordCard([["The", "bridge", "is", "safe,"], ["two", "people", "trapped"]],
                            frame_words=[["The", "street", "is", "dangerous,"],
                                         ["five", "people", "trapped"]])
            card.move_to([xs[0] + 0.4, 0.2, 0])

            fid = ValueTracker(100)
            fb_x0, fb_w = -2.3, 5.0
            fb_frame = RoundedRectangle(corner_radius=0.05, width=fb_w, height=0.3,
                                        stroke_color=MUTED, stroke_width=2.5).move_to(
                [fb_x0 + fb_w / 2, 2.1, 0])

            def fb_fill():
                f = fid.get_value()
                w = max(0.01, fb_w * f / 100)
                r = Rectangle(width=w, height=0.24, stroke_width=0,
                              fill_color=fid_col(f), fill_opacity=0.95)
                r.move_to([fb_x0 + w / 2, 2.1, 0])
                return r

            fb = always_redraw(fb_fill)
            fb_lbl = T("fidelity", 26, MUTED).next_to(fb_frame, LEFT, buff=0.3)
            fb_num = always_redraw(
                lambda: Integer(int(round(fid.get_value())), font_size=34,
                                color=fid_col(fid.get_value())
                                ).next_to(fb_frame, RIGHT, buff=0.3))
            fb_pct = always_redraw(lambda: T("%", 30, MUTED).next_to(fb_num, RIGHT, buff=0.05))

            self.play(LaggedStart(*[FadeIn(t, shift=UP * 0.2) for t in toks], lag_ratio=0.15),
                      FadeIn(Group(*links)), run_time=1.0)
            self.play(FadeIn(card, shift=UP * 0.2), Create(fb_frame), FadeIn(fb), FadeIn(fb_lbl),
                      FadeIn(fb_num), FadeIn(fb_pct), run_time=0.6)

            to(b, b.mark("hop"))
            hops = ValueTracker(0)
            hop_lbl = T("hops", 30, INK)
            hop_num = always_redraw(lambda: Integer(int(round(hops.get_value())), font_size=34,
                                                    color=HILITE).next_to(hop_lbl, RIGHT, buff=0.15))
            hop_grp = Group(hop_lbl).move_to([-5.15, 1.3, 0])
            ovl = math_chip(r"\text{overlap}\ \geq\ 0.5", DOC, size=28).move_to([1.4, 1.3, 0])
            self.play(card.animate.move_to([xs[1] + 0.4, 0.2, 0]),
                      hops.animate.set_value(1), fid.animate.set_value(85),
                      FadeIn(hop_lbl), FadeIn(hop_num), FadeIn(ovl, shift=DOWN * 0.15, scale=0.9),
                      run_time=0.9)
            to(b, b.at_word("half"))
            self.play(Indicate(ovl[1], color=HILITE), run_time=0.8)

            to(b, b.mark("fidelity"))
            cost = T("−15% per hop", 26, HOT).move_to([0.0, 1.3, 0]).align_to(ovl, LEFT)
            self.play(FadeOut(ovl, shift=UP * 0.1),
                      card.animate.move_to([xs[2] + 0.4, 0.2, 0]),
                      hops.animate.set_value(2), fid.animate.set_value(70),
                      run_time=0.9)
            self.play(FadeIn(cost, shift=DOWN * 0.15), run_time=0.4)
            self.play(card.animate.move_to([xs[3] - 0.4, 0.2, 0]),
                      hops.animate.set_value(3), fid.animate.set_value(55), run_time=0.9)
        stage3 = Group(*toks, *links, fb_frame, fb, fb_lbl, fb_num, fb_pct, hop_lbl, hop_num, cost)

        # =====================================================================  b04 distortion
        with self.beat("b04") as b:
            fb.clear_updaters(); fb_num.clear_updaters(); fb_pct.clear_updaters()
            hop_num.clear_updaters()
            s = 1.5
            self.play(FadeOut(stage3), card.animate.scale(s).move_to([0, 1.0, 0]), run_time=1.5)
            card.s = s
            to(b, b.mark("swap"))
            self.play(Indicate(card.words[0][1], color=HILITE), run_time=0.8)

            for (li, wi), (old, new), word in [((0, 1), RUMOR_PAIRS[0], "street"),
                                               ((0, 3), RUMOR_PAIRS[1], "dangerous"),
                                               ((1, 0), RUMOR_PAIRS[2], "five")]:
                to(b, b.at_word(word) - 0.15)
                text = new + ("," if (li, wi) == (0, 3) else "")
                self.play(*card.swap(li, wi, text, HOT), run_time=0.6)

            to(b, b.mark("hash"))
            lock_body = RoundedRectangle(corner_radius=0.04, width=0.34, height=0.26,
                                         stroke_color=DOC, stroke_width=2.5, fill_color=DOC,
                                         fill_opacity=0.9)
            shackle = Arc(radius=0.11, start_angle=0, angle=PI, stroke_color=DOC, stroke_width=3)
            shackle.next_to(lock_body, UP, buff=-0.02)
            lock = VGroup(lock_body, shackle)
            md_t = Mono("md5(seed)", 22, DOC)
            md_box = RoundedRectangle(corner_radius=0.2, width=md_t.width + lock.width + 0.9,
                                      height=0.6, stroke_color=DOC, stroke_width=2.5,
                                      fill_color=DOC, fill_opacity=0.1)
            md = VGroup(md_box, md_t, lock)
            md_t.move_to(md_box).shift(RIGHT * (lock.width / 2 + 0.05))
            lock.next_to(md_t, LEFT, buff=0.2)
            md.move_to([0, -1.7, 0])
            self.play(card.animate.shift(UP * 0.35), FadeIn(md, shift=UP * 0.2), run_time=0.8)

            # replay: ghost of original -> hash -> ghost of the identical result
            orig = WordCard([["The", "bridge", "is", "safe,"], ["two", "people", "trapped"]],
                            color=MUTED)
            orig.scale(0.7).move_to([-4.2, -1.7, 0])
            res = WordCard([["The", "street", "is", "dangerous,"], ["five", "people", "trapped"]],
                           hot={(0, 1), (0, 3), (1, 0)}, color=MUTED)
            res.scale(0.7).move_to([4.2, -1.7, 0])
            a1 = Arrow(orig.get_right() + RIGHT * 0.1, md.get_left() + LEFT * 0.1, buff=0,
                       stroke_width=3, color=MUTED, max_tip_length_to_length_ratio=0.18)
            a2 = Arrow(md.get_right() + RIGHT * 0.1, res.get_left() + LEFT * 0.1, buff=0,
                       stroke_width=3, color=MUTED, max_tip_length_to_length_ratio=0.18)
            self.play(FadeIn(orig, shift=RIGHT * 0.2), run_time=0.7)
            to(b, b.at_word("same"))
            self.play(Create(a1), run_time=0.5)
            self.play(Create(a2), FadeIn(res, shift=RIGHT * 0.2), run_time=0.7)
            to(b, b.at_word("mutates"))
            self.play(Circumscribe(card, color=PROJ), Circumscribe(res, color=PROJ),
                      run_time=1.1)
        stage4 = Group(card, md, orig, res, a1, a2)

        # =====================================================================  b05 negotiation
        with self.beat("b05") as b:
            self.play(FadeOut(stage4), run_time=0.6)
            mar = AgentToken("MT", "Marcus", ROW, radius=0.38).move_to([-5.6, 0.0, 0])
            offer_t = T("offer", 24, DOC)
            pend = Chip("pending", DOC, font_size=28).move_to([-2.9, 0, 0])
            offer_arrow = Arrow(mar.circle.get_right() + RIGHT * 0.1,
                                pend.get_left() + LEFT * 0.08, buff=0, stroke_width=4, color=DOC,
                                max_tip_length_to_length_ratio=0.25)
            offer_t.next_to(offer_arrow, UP, buff=0.12)
            self.play(FadeIn(mar, shift=RIGHT * 0.2), run_time=0.7)
            self.play(Create(offer_arrow), FadeIn(offer_t, shift=DOWN * 0.1), run_time=0.8)

            to(b, b.mark("propose"))
            self.play(FadeIn(pend, scale=0.9), run_time=0.5)
            ys = {"accepted": 1.9, "rejected": 0.65, "counter": -0.6, "expired": -1.85}
            cols = {"accepted": PROJ, "rejected": HOT, "counter": DOC, "expired": MUTED}
            outs, arrows = {}, {}
            for k in ys:
                outs[k] = Chip(k, cols[k], font_size=28).move_to([0.9, ys[k], 0])
                arrows[k] = Arrow(pend.get_right() + RIGHT * 0.06,
                                  outs[k].get_left() + LEFT * 0.06, buff=0, stroke_width=3.5,
                                  color=cols[k], max_tip_length_to_length_ratio=0.12)
            five = T("after 5 steps", 24, MUTED).next_to(outs["expired"], RIGHT, buff=0.3)
            for k, word in [("counter", "counter"), ("accepted", "accept"),
                            ("rejected", "reject"), ("expired", "expires")]:
                to(b, b.at_word(word) - 0.1)
                extra = []
                if k == "expired":
                    extra = [FadeIn(five, shift=LEFT * 0.15)]
                self.play(Create(arrows[k]), FadeIn(outs[k], shift=RIGHT * 0.2), *extra,
                          run_time=0.6)

            to(b, b.mark("agree"))
            ag_title = T("agreement", 26, PROJ, weight=BOLD)
            l1 = T("Marcus: carry the rope", 24, INK)
            l2 = T("Bobby: hold the boat", 24, INK)
            body = VGroup(ag_title, l1, l2).arrange(DOWN, buff=0.18, aligned_edge=LEFT)
            ag_box = RoundedRectangle(corner_radius=0.14, width=body.width + 0.6,
                                      height=body.height + 0.5, stroke_color=PROJ,
                                      stroke_width=3, fill_color=PANEL, fill_opacity=1.0)
            ag = VGroup(ag_box, body)
            body.move_to(ag_box)
            ag.move_to([6.35 - ag_box.width / 2, 1.9, 0])
            for m in (ag_title, l1, l2):
                m.set_z_index(3)
            ag_arrow = Arrow(outs["accepted"].get_right() + RIGHT * 0.06,
                             ag_box.get_left() + LEFT * 0.04, buff=0, stroke_width=4,
                             color=PROJ, max_tip_length_to_length_ratio=0.3)
            self.play(Indicate(outs["accepted"].label, color=HILITE),
                      GrowFromPoint(ag_box, outs["accepted"].get_right()), Create(ag_arrow),
                      run_time=0.9)
            self.play(Write(ag_title), run_time=0.5)
            self.play(FadeIn(l1, shift=RIGHT * 0.15), run_time=0.5)
            self.play(FadeIn(l2, shift=RIGHT * 0.15), run_time=0.5)
            to(b, b.duration - 0.8)
            self.play(FadeOut(*self.mobjects), run_time=0.7)
