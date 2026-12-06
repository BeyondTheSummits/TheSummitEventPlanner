# The Summit Event Planner - V3 "Ascent" edition
#
# Same logic as V2: enter a budget and eight costs, then compare the total
# cost against the budget. New in V3: your budget is a mountain to climb.
#   - the FLAG on the trail is your budget
#   - the CLIMBER is your running total (it moves while you type)
#   - the SKYLINE shows each cost as a peak, so you can see what is biggest
#
# Keep this file in the SAME folder as summit_theme.py

import math
import tkinter as tk

import summit_theme as st

CURRENCY = "£"  # change to "$" or "" if you prefer

# (label shown on screen, internal key) - order matches the original program
COST_FIELDS = [
    ("Venue cost", "venue"),
    ("Staff cost", "staff"),
    ("Catering cost", "catering"),
    ("Entertainment cost", "entertainment"),
    ("Production cost", "production"),
    ("Logistics cost", "logistics"),
    ("Insurance cost", "insurance"),
    ("Other costs", "other"),
]
SHORT = {"venue": "Venue", "staff": "Staff", "catering": "Catering", "entertainment": "Fun",
         "production": "Prod.", "logistics": "Logistics", "insurance": "Insurance", "other": "Other"}
PEAK_COLOURS = [st.AURORA, st.SKYBLUE, st.VIOLET, st.ROSE, st.GLOW, st.EMBER, "#7ee787", st.ICE]

GOAL_T = 0.78          # where the budget flag sits along the trail (0 - 1)
MAX_PCT = 1.25         # how far past the budget the trail goes


def money(value):
    return f"{CURRENCY}{value:,.2f}"


def short_money(value):
    return f"{CURRENCY}{value:,.0f}" if float(value).is_integer() else f"{CURRENCY}{value:,.2f}"


class EventPlannerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        st.setup_fonts(self)
        self.title("The Summit Event Planner")
        st.setup_window(self, 1080, 720, 1000, 680)
        self.configure(bg=st.BG_DEEP)

        self.bg = st.Backdrop(self)
        self.bg.pack(fill="both", expand=True)
        self.bg.add_frame_callback(self._frame)
        self.bg.bind("<Configure>", lambda e: self.relayout and self.relayout(), add="+")

        self.live = []
        self.relayout = None
        self.viz = None
        self.sparks = None

        # numbers shown by the planner (the *_shown ones glide towards the real ones)
        self.total = 0.0
        self.budget = None
        self.pct = 0.0
        self.total_shown = 0.0
        self.pct_shown = 0.0
        self.peak_values = [0.0] * len(COST_FIELDS)
        self.peak_shown = [0.0] * len(COST_FIELDS)
        self.verdict = None

        self.show_welcome()

    # ---------- helpers ----------
    def clear(self):
        self.unbind("<Return>")
        self.bg.delete("screen")
        self.bg.set_beacon(None)
        for w in self.live:
            w.destroy()
        self.live = []
        self.viz = None
        self.sparks = None
        self.relayout = None

    def put(self, widget, **place):
        widget.place(**st.place_px(place))
        self.live.append(widget)
        return widget

    # ---------- welcome screen (replaces "Are you ready to start?") ----------
    def show_welcome(self):
        self.clear()
        self.bg.set_beacon(0.5, 120, 52)

        def draw_text():
            self.bg.delete("screen")
            cx = self.bg.winfo_width() / 2
            self.bg.create_text(cx, 226, text="T H E     S U M M I T", fill=st.AURORA,
                                font=st.ui(11, "bold"), tags="screen")
            self.bg.create_text(cx, 272, text="Event Planner", fill=st.TEXT,
                                font=st.display(34), tags="screen")
            self.bg.create_text(cx, 336, justify="center", fill=st.MUTED, font=st.ui(13), tags="screen",
                                text="Welcome to the event planning application.\n"
                                     "We will help you calculate your costs\nand compare them with your budget.")
        draw_text()
        self.relayout = draw_text
        panel = st.card(self.bg)
        self.put(panel, relx=0.5, y=420, anchor="n")
        st.rise(panel, dy=26, ms=380)
        tk.Label(panel, text="Are you ready to start the calculation?", font=st.ui(13, "bold"),
                 fg=st.GLOW, bg=st.PANEL).pack(padx=st.px(34), pady=(st.px(18), st.px(10)))
        row = tk.Frame(panel, bg=st.PANEL)
        row.pack(pady=(0, st.px(20)))
        st.GlowButton(row, "Yes, let's start", self.show_planner, width=190, height=46).pack(side="left", padx=st.px(6))
        st.GlowButton(row, "No", self.say_goodbye, width=100, height=46, kind="ghost").pack(side="left", padx=st.px(6))

    def say_goodbye(self):
        self.clear()
        self.bg.set_beacon(0.5, 250, 60)
        self.bg.create_text(self.bg.winfo_width() / 2, 400, text="You can always come back.",
                            fill=st.TEXT, font=st.display(22), tags="screen")
        self.after(1600, self.destroy)

    # ---------- main planner screen ----------
    def show_planner(self):
        self.clear()
        self.verdict = None
        self.total = self.total_shown = 0.0
        self.pct = self.pct_shown = 0.0
        self.budget = None
        self.peak_values = [0.0] * len(COST_FIELDS)
        self.peak_shown = [0.0] * len(COST_FIELDS)

        # --- left: the form ---
        left = st.card(self.bg)
        self.put(left, x=24, rely=0.04, width=420, relheight=0.92)
        body = tk.Frame(left, bg=st.PANEL)
        body.pack(fill="both", expand=True, padx=st.px(24), pady=st.px(18))
        tk.Label(body, text="Event Planner", font=st.display(20), fg=st.TEXT, bg=st.PANEL).pack(anchor="w")
        tk.Label(body, text="Enter your costs. If you don't have a specific cost, enter 0 (or leave it blank).",
                 font=st.ui(10), fg=st.MUTED, bg=st.PANEL, wraplength=st.px(370), justify="left").pack(anchor="w", pady=(st.px(2), st.px(12)))

        form = tk.Frame(body, bg=st.PANEL)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        self.vars = {}

        tk.Label(form, text="Your budget", font=st.ui(12, "bold"), fg=st.GLOW, bg=st.PANEL).grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.vars["budget"] = tk.StringVar()
        budget_entry = st.make_entry(form, self.vars["budget"], font=st.ui(15, "bold"))
        budget_entry.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(st.px(4), st.px(8)), ipady=st.px(6))
        tk.Frame(form, bg=st.LINE, height=st.px(1)).grid(row=2, column=0, columnspan=3, sticky="ew", pady=(st.px(2), st.px(8)))

        self.entries = [budget_entry]
        for i, (label, key) in enumerate(COST_FIELDS):
            r = 3 + i
            tk.Label(form, text="●", font=st.ui(9), fg=PEAK_COLOURS[i], bg=st.PANEL).grid(
                row=r, column=0, sticky="w", padx=(0, st.px(8)))
            tk.Label(form, text=label, font=st.ui(11), fg=st.TEXT, bg=st.PANEL).grid(
                row=r, column=1, sticky="w", pady=st.px(4))
            self.vars[key] = tk.StringVar()
            entry = st.make_entry(form, self.vars[key], width=14, justify="right")
            entry.grid(row=r, column=2, sticky="e", pady=st.px(4), ipady=st.px(4))
            self.entries.append(entry)
        for var in self.vars.values():
            var.trace_add("write", self.update_live)
        budget_entry.focus()

        buttons = tk.Frame(body, bg=st.PANEL)
        buttons.pack(side="bottom", fill="x", pady=(st.px(12), 0))
        st.GlowButton(buttons, "Calculate", self.calculate, width=130, height=44).pack(side="left")
        st.GlowButton(buttons, "Clear", self.clear_fields, width=90, height=44, kind="ghost").pack(side="left", padx=st.px(8))
        st.GlowButton(buttons, "Quit", self.destroy, width=80, height=44, kind="danger").pack(side="right")

        # --- right: the ascent trail + cost skyline ---
        self.viz = st.SCanvas(self.bg, bg=st.PANEL, highlightthickness=1, highlightbackground=st.LINE)
        self.put(self.viz, x=468, rely=0.04, relwidth=1, width=-(468 + 24), relheight=0.92)
        self.sparks = st.Sparks(self.viz)
        st.rise(left, dy=16, ms=300)
        st.rise(self.viz, dy=16, ms=300, delay=60)
        self.bind("<Return>", lambda event: self.calculate())
        self.update_live()

    # ---------- reading and validating numbers ----------
    @staticmethod
    def parse_amount(text):
        """Blank counts as 0. Raises ValueError for text or negative numbers."""
        text = text.strip().replace(",", "").lstrip(CURRENCY) if text.strip() else "0"
        value = float(text)
        if value < 0 or value != value or value in (float("inf"),):
            raise ValueError("negative")
        return value

    def update_live(self, *args):
        """Runs on every key press: refresh the running total, the trail and the peaks."""
        total = 0.0
        for i, (_, key) in enumerate(COST_FIELDS):
            try:
                value = self.parse_amount(self.vars[key].get())
            except ValueError:
                value = 0.0  # ignore half-typed or invalid values while typing
            self.peak_values[i] = value
            total += value
        self.total = total
        try:
            text = self.vars["budget"].get().strip()
            self.budget = self.parse_amount(text) if text else None
        except ValueError:
            self.budget = None
        if self.budget is None:
            self.pct = 0.0
        elif self.budget == 0:
            self.pct = 0.0 if total == 0 else MAX_PCT
        else:
            self.pct = min(MAX_PCT, total / self.budget)
        self.verdict = None  # an old verdict would be out of date

    def calculate(self):
        # Validate budget (required) and every cost field
        invalid = []
        values = {}

        budget_text = self.vars["budget"].get().strip()
        if not budget_text:
            invalid.append("Your budget (required)")
        else:
            try:
                values["budget"] = self.parse_amount(budget_text)
            except ValueError:
                invalid.append("Your budget")

        for label, key in COST_FIELDS:
            try:
                values[key] = self.parse_amount(self.vars[key].get())
            except ValueError:
                invalid.append(label)

        if invalid:
            self.verdict = ("Invalid input", st.DANGER,
                            "Please enter a number of 0 or more in: " + ", ".join(invalid) + ".")
            return

        # Calculations (same as the original)
        budget = round(values["budget"], 2)
        total_cost = round(sum(values[key] for _, key in COST_FIELDS), 2)

        if total_cost == budget:
            title, colour = "Exactly on budget", st.ICE
            detail = f"Your cost is exactly what your budget is.\nTotal cost: {money(total_cost)}"
        elif budget > total_cost:
            leftover = round(budget - total_cost, 2)
            title, colour = "Under budget", st.AURORA
            detail = (f"Your cost is under the budget.\nTotal cost: {money(total_cost)}\n"
                      f"You have {money(leftover)} remaining.")
        else:
            over = round(total_cost - budget, 2)
            title, colour = "Over budget", st.EMBER
            detail = (f"Your cost is over the budget.\nTotal cost: {money(total_cost)}\n"
                      f"You went over by {money(over)}.")

        self.verdict = (title, colour, detail)
        if total_cost <= budget and self.viz is not None:
            x, y, _ = self.trail_point(self.viz.winfo_width(), GOAL_T)
            self.sparks.burst(x, y - 10, 55)

    def clear_fields(self):
        for var in self.vars.values():
            var.set("")
        self.verdict = None
        self.entries[0].focus()

    # ---------- drawing the trail and skyline ----------
    def trail_geometry(self, w):
        return 46, w - 46, 232, 150   # x start, x end, y start, y end

    def trail_point(self, w, t):
        x0, x1, y0, y1 = self.trail_geometry(w)
        x = x0 + (x1 - x0) * t
        y = y0 - (y0 - y1) * t + 9 * math.sin(t * 13)
        return x, y, t

    @staticmethod
    def pct_to_t(pct):
        if pct <= 1:
            return GOAL_T * pct
        return GOAL_T + (pct - 1) * ((1 - GOAL_T) / (MAX_PCT - 1))

    def _frame(self, _bg, t):
        c = self.viz
        if c is None or not c.winfo_exists():
            return
        w, h = c.winfo_width(), c.winfo_height()
        if w < 200 or h < 300:
            return
        c.delete("all")

        # glide the shown numbers towards the real ones
        dt = self.bg.dt
        k_total, k_pct, k_peak = (1 - math.exp(-18 * dt), 1 - math.exp(-8 * dt), 1 - math.exp(-12 * dt))
        self.total_shown += (self.total - self.total_shown) * k_total
        if abs(self.total - self.total_shown) < max(0.005, abs(self.total) * 0.0005):
            self.total_shown = self.total
        self.pct_shown += (self.pct - self.pct_shown) * k_pct
        for i in range(len(self.peak_shown)):
            self.peak_shown[i] += (self.peak_values[i] - self.peak_shown[i]) * k_peak

        over = self.budget is not None and round(self.total, 2) > round(self.budget, 2)
        accent = st.EMBER if over else st.AURORA

        # ---- headline numbers ----
        col_w = (w - 60) / 3
        if self.budget is None:
            third_label, third_value, third_colour = "Remaining", "-", st.MUTED
        elif round(self.total, 2) == round(self.budget, 2):
            third_label, third_value, third_colour = "On budget", money(0), st.ICE
        elif over:
            third_label, third_value, third_colour = "Over by", money(self.total_shown - self.budget), st.EMBER
        else:
            third_label, third_value, third_colour = "Remaining", money(self.budget - self.total_shown), st.AURORA
        blocks = (("Running total", money(self.total_shown), st.TEXT),
                  ("Budget", money(self.budget) if self.budget is not None else "-", st.GLOW),
                  (third_label, third_value, third_colour))
        for i, (label, value, colour) in enumerate(blocks):
            x = 30 + col_w * i
            c.create_text(x, 28, text=label.upper(), anchor="w", fill=st.MUTED, font=st.ui(8, "bold"))
            c.create_text(x, 54, text=value, anchor="w", fill=colour, font=st.display(18))

        # ---- the ascent trail ----
        c.create_text(30, 100, text="ASCENT TRAIL", anchor="w", fill=st.MUTED, font=st.ui(8, "bold"))
        pct_text = "Enter a budget to start your climb" if self.budget is None else f"{self.pct_shown * 100:,.0f}% of budget used"
        c.create_text(w - 30, 100, text=pct_text, anchor="e", fill=accent if self.budget is not None else st.MUTED,
                      font=st.ui(9, "bold"))

        samples = 70
        pts = [self.trail_point(w, i / samples) for i in range(samples + 1)]
        gx, gy, _ = self.trail_point(w, GOAL_T)
        # storm zone beyond the budget
        sx = gx
        st.round_rect(c, sx, 112, w - 30, 252, r=10, fill=st.mix(st.PANEL, st.EMBER, 0.16), outline="")
        c.create_text((sx + w - 30) / 2, 244, text="OVER BUDGET", fill=st.mix(st.PANEL, st.EMBER, 0.6),
                      font=st.ui(7, "bold"))
        c.create_line(*[v for p in pts for v in p[:2]], fill=st.LINE, width=3, smooth=True, dash=(5, 5))
        t_now = self.pct_to_t(self.pct_shown)
        done = [p[:2] for p in pts if p[2] <= t_now]
        cx, cy, _ = self.trail_point(w, t_now)
        done.append((cx, cy))
        if len(done) > 1:
            c.create_line(*[v for p in done for v in p], fill=accent, width=4, smooth=True)
        # quarter marks
        for q in (0.25, 0.5, 0.75):
            qx, qy, _ = self.trail_point(w, GOAL_T * q)
            c.create_oval(qx - 3, qy - 3, qx + 3, qy + 3, fill=st.PANEL_HI, outline=st.LINE)
            c.create_text(qx, qy + 16, text=f"{int(q * 100)}%", fill=st.MUTED, font=st.ui(7))
        # base camp
        bx, by, _ = self.trail_point(w, 0)
        c.create_text(bx, by + 18, text="START", fill=st.MUTED, font=st.ui(7, "bold"))
        # the budget flag
        pulse = 0.5 + 0.5 * math.sin(t * 2.4)
        c.create_line(gx, gy, gx, gy - 38, fill=st.ICE, width=2)
        c.create_polygon(gx, gy - 38, gx + 24, gy - 30, gx, gy - 22, fill=st.GLOW, outline="")
        r = 9 + 3 * pulse
        c.create_oval(gx - r, gy - r, gx + r, gy + r, outline=st.mix(st.PANEL, st.GLOW, 0.5), width=2)
        c.create_oval(gx - 5, gy - 5, gx + 5, gy + 5, fill=st.GLOW, outline=st.ICE)
        c.create_text(gx, gy + 20, text="BUDGET", fill=st.GLOW, font=st.ui(8, "bold"))
        # the climber
        r = 10 + 3 * pulse
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=st.mix(st.PANEL, accent, 0.7), width=2)
        c.create_oval(cx - 6, cy - 6, cx + 6, cy + 6, fill=accent, outline=st.ICE)

        # ---- the cost skyline ----
        vh = 108                      # height of the verdict panel
        base = h - vh - 56
        top = 292
        c.create_text(30, 272, text="COST SKYLINE", anchor="w", fill=st.MUTED, font=st.ui(8, "bold"))
        c.create_line(30, base, w - 30, base, fill=st.LINE)
        n = len(COST_FIELDS)
        span = (w - 60) / n
        biggest = max(max(self.peak_shown), 1.0)
        avail = base - top - 22
        for i, (_, key) in enumerate(COST_FIELDS):
            value = self.peak_values[i]
            height = 7 + (self.peak_shown[i] / biggest) * avail if value > 0 else 7
            height = max(7, min(avail, height)) if value > 0 else 7
            x0 = 30 + span * i + 3
            x1 = x0 + span - 6
            mid = (x0 + x1) / 2
            colour = PEAK_COLOURS[i] if value > 0 else st.LINE
            c.create_polygon(x0 - 6, base, mid, base - height, x1 + 6, base,
                             fill=st.mix(st.PANEL, colour, 0.32 if value > 0 else 0.1),
                             outline=colour, width=2)
            if height > 56:
                c.create_polygon(mid, base - height, mid - 9, base - height + 17, mid - 3, base - height + 14,
                                 mid + 2, base - height + 19, mid + 9, base - height + 17, fill=st.ICE, outline="")
            if value > 0:
                c.create_text(mid, base - height - 11, text=short_money(value), fill=colour, font=st.ui(8, "bold"))
            c.create_text(mid, base + 14, text=SHORT[key], fill=st.MUTED, font=st.ui(8))

        # ---- the verdict panel ----
        py = h - vh - 14
        st.round_rect(c, 24, py, w - 24, h - 14, r=12, fill=st.FIELD, outline=st.LINE)
        if self.verdict:
            title, colour, detail = self.verdict
            c.create_rectangle(24, py + 10, 29, h - 24, fill=colour, outline="")
            c.create_text(48, py + 22, text=title, anchor="w", fill=colour, font=st.display(15))
            c.create_text(48, py + 44, text=detail, anchor="nw", fill=st.TEXT, font=st.ui(10), width=w - 100)
        else:
            c.create_text(48, py + vh / 2 - 6, anchor="w", fill=st.MUTED, font=st.ui(10), width=w - 100,
                          text="Press Calculate (or Enter) for the full verdict.\nThe trail and skyline update as you type.")
        self.sparks.step()


if __name__ == "__main__":
    EventPlannerApp().mainloop()
