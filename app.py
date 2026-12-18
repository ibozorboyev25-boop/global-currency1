"""Global Currency - Smart Exchange Platform (UI)."""
import threading
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import api, logic, store
from logic import fmt, NAMES

BG, PANEL, CARD, ACC, GREEN, RED, TXT, MUT = "#0b1220", "#0f172a", "#16213a", "#3b82f6", "#22c55e", "#ef4444", "#e5e7eb", "#94a3b8"
PAL = ["#2563eb", "#7c3aed", "#db2777", "#ea580c", "#059669", "#0891b2", "#ca8a04", "#4f46e5"]
NAV = [("Dashboard", "◈"), ("Converter", "⇄"), ("Currencies", "¤"), ("Statistics", "▤"),
       ("Favorites", "★"), ("Alerts", "◔"), ("Calculator", "▦")]
MAJOR = ["USD", "EUR", "RUB", "CNY", "UZS", "GBP", "JPY"]
PERIODS = {"7 kun": 7, "30 kun": 30, "90 kun": 90, "1 yil": 365}

def card(p): return ctk.CTkFrame(p, fg_color=CARD, corner_radius=14)
def title(p, t): return ctk.CTkLabel(p, text=t, font=ctk.CTkFont(size=15, weight="bold"), text_color=TXT)
def badge(p, code):
    return ctk.CTkLabel(p, text=logic.COUNTRY.get(code, code[:2]), width=34, height=24, corner_radius=6,
                        fg_color=PAL[sum(map(ord, code)) % len(PAL)], text_color="white",
                        font=ctk.CTkFont(size=11, weight="bold"))

class Chart(ctk.CTkFrame):
    def __init__(s, parent):
        super().__init__(parent, fg_color=CARD, corner_radius=14)
        s.tok = 0
        s.fig = Figure(figsize=(5, 3), dpi=100, facecolor=CARD)
        s.ax = s.fig.add_subplot(111)
        s.cv = FigureCanvasTkAgg(s.fig, master=s)
        s.cv.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
        s.msg("Yuklanmoqda…")
    def _reset(s):
        s.ax.clear(); s.ax.set_facecolor(CARD)
        for sp in s.ax.spines.values(): sp.set_color("#243352")
        s.ax.tick_params(colors=MUT, labelsize=8); s.ax.grid(color="#243352", lw=.5, alpha=.7)
    def msg(s, t):
        s._reset(); s.ax.axis("off")
        s.ax.text(.5, .5, t, color=MUT, ha="center", va="center", transform=s.ax.transAxes, wrap=True)
        s.cv.draw_idle()
    def plot(s, pts, name):
        s._reset()
        x = [datetime.strptime(d, "%Y-%m-%d") for d, _ in pts]; y = [v for _, v in pts]
        s.ax.plot(x, y, color=ACC, lw=2); s.ax.fill_between(x, y, min(y), color=ACC, alpha=.15)
        s.ax.set_title(name, color=TXT, fontsize=10, loc="left")
        s.fig.autofmt_xdate(); s.fig.tight_layout(); s.cv.draw_idle()

class Pair(ctk.CTkFrame):
    """Ikki valyuta tanlagich + almashtirish tugmasi."""
    def __init__(s, app, parent, cb, a="USD", b="EUR"):
        super().__init__(parent, fg_color="transparent"); s.cb = cb
        s.a = ctk.CTkComboBox(s, values=app.codes, width=105, state="readonly", command=lambda v: cb()); s.a.set(a)
        s.b = ctk.CTkComboBox(s, values=app.codes, width=105, state="readonly", command=lambda v: cb()); s.b.set(b)
        s.a.grid(row=0, column=0); s.b.grid(row=0, column=2)
        ctk.CTkButton(s, text="⇄", width=36, fg_color=PANEL, command=s.swap).grid(row=0, column=1, padx=6)
        app.pairs.append(s)
    def swap(s):
        x, y = s.a.get(), s.b.get(); s.a.set(y); s.b.set(x); s.cb()
    def set_codes(s, v): s.a.configure(values=v); s.b.configure(values=v)
    def get(s): return s.a.get(), s.b.get()

class App(ctk.CTk):
    def __init__(s):
        super().__init__()
        ctk.set_appearance_mode("dark")
        s.title("Global Currency · Smart Exchange"); s.geometry("1180x760"); s.minsize(720, 600)
        s.configure(fg_color=BG)
        s.data = store.load(); s.rates = {}; s.updated = "—"; s.codes = list(MAJOR)
        s.pairs = []; s.compact = None; s.pages = {}; s.navbtn = {}; s.current = "Dashboard"
        s.grid_columnconfigure(1, weight=1); s.grid_rowconfigure(0, weight=1)
        s.build_shell()
        for name, fn in (("Dashboard", s.build_dashboard), ("Converter", s.build_converter),
                         ("Currencies", s.build_currencies), ("Statistics", s.build_stats),
                         ("Favorites", s.build_favorites), ("Alerts", s.build_alerts),
                         ("Calculator", s.build_calc)):
            fn()
        s.show("Dashboard"); s.bind("<Configure>", s.on_resize); s.load(); s.auto()

    # ---------- qobiq ----------
    def build_shell(s):
        s.sb = ctk.CTkFrame(s, width=210, fg_color=PANEL, corner_radius=0)
        s.sb.grid(row=0, column=0, sticky="ns"); s.sb.grid_propagate(False)
        s.logo = ctk.CTkLabel(s.sb, text="◆ GlobalFX", font=ctk.CTkFont(size=20, weight="bold"), text_color=ACC)
        s.logo.pack(pady=(24, 22), padx=16, anchor="w")
        for n, ic in NAV:
            b = ctk.CTkButton(s.sb, text=f"{ic}   {n}", anchor="w", height=42, corner_radius=10,
                              fg_color="transparent", hover_color=CARD, text_color=TXT, command=lambda n=n: s.show(n))
            b.pack(fill="x", padx=10, pady=2); s.navbtn[n] = b
        main = ctk.CTkFrame(s, fg_color="transparent"); main.grid(row=0, column=1, sticky="nsew", padx=14, pady=12)
        main.grid_columnconfigure(0, weight=1); main.grid_rowconfigure(1, weight=1)
        top = ctk.CTkFrame(main, fg_color="transparent"); top.grid(row=0, column=0, sticky="ew")
        s.h1 = ctk.CTkLabel(top, text="Dashboard", font=ctk.CTkFont(size=24, weight="bold")); s.h1.pack(side="left")
        ctk.CTkButton(top, text="⟳ Yangilash", width=110, command=lambda: s.load(True)).pack(side="right")
        s.upd = ctk.CTkLabel(top, text="", text_color=MUT); s.upd.pack(side="right", padx=12)
        s.status = ctk.CTkLabel(main, text="", anchor="w", text_color=MUT); s.status.grid(row=2, column=0, sticky="ew")
        s.box = ctk.CTkFrame(main, fg_color="transparent"); s.box.grid(row=1, column=0, sticky="nsew", pady=8)
        s.box.grid_columnconfigure(0, weight=1); s.box.grid_rowconfigure(0, weight=1)

    def page(s, name):
        f = ctk.CTkFrame(s.box, fg_color="transparent"); f.grid(row=0, column=0, sticky="nsew"); s.pages[name] = f
        return f
    def show(s, name):
        s.current = name; s.pages[name].tkraise(); s.h1.configure(text=name)
        for n, b in s.navbtn.items(): b.configure(fg_color=ACC if n == name else "transparent")
    def on_resize(s, e):
        if e.widget is not s: return
        c = e.width < 900
        if c == s.compact: return
        s.compact = c; s.sb.configure(width=64 if c else 210)
        s.logo.configure(text="◆" if c else "◆ GlobalFX")
        for (n, ic) in NAV: s.navbtn[n].configure(text=ic if c else f"{ic}   {n}", anchor="center" if c else "w")

    # ---------- ma'lumot yuklash ----------
    def load(s, force=False):
        s.status.configure(text="Yangilanmoqda…", text_color=MUT)
        def work():
            try: r = api.latest(force)
            except api.ApiError as e: s.after(0, lambda: s.fail(str(e))); return
            s.after(0, lambda: s.ok(r))
        threading.Thread(target=work, daemon=True).start()
    def auto(s): s.load(); s.after(300000, s.auto) if False else s.after(300000, s.load_loop)
    def load_loop(s): s.load(); s.after(300000, s.load_loop)
    def fail(s, msg):
        extra = " Oxirgi saqlangan kurslar ko'rsatilmoqda." if s.rates else ""
        s.status.configure(text=f"⚠ {msg}{extra}", text_color=RED)
        if s.current == "Dashboard" and not s.rates: s.dchart.msg(msg)
    def ok(s, r):
        s.rates = r["rates"]; s.updated = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        s.upd.configure(text=f"Oxirgi yangilanish: {s.updated}"); s.status.configure(text="")
        s.codes = sorted(s.rates)
        for p in s.pairs: p.set_codes(s.codes)
        s.cur_base.configure(values=s.codes)
        s.refresh_cards(); s.quick(); s.convert(); s.cur_rows(); s.fav_all(); s.check_alerts()
        s.draw_dash(); s.draw_stats()

    def rate(s, a, b):
        try: return logic.cross(s.rates, a, b)
        except (KeyError, ZeroDivisionError): return None

    def chart_load(s, chart, a, b, days, done=None):
        chart.tok += 1; tok = chart.tok; chart.msg("Yuklanmoqda…")
        def work():
            try: pts = api.history(a, b, days)
            except api.ApiError as e:
                s.after(0, lambda: tok == chart.tok and chart.msg(str(e))); return
            def fin():
                if tok != chart.tok: return
                chart.plot(pts, f"{a}/{b}")
                if done: done(pts)
            s.after(0, fin)
        threading.Thread(target=work, daemon=True).start()

    # ---------- Dashboard ----------
    def build_dashboard(s):
        f = s.page("Dashboard"); f.grid_columnconfigure((0, 1), weight=1); f.grid_rowconfigure(2, weight=1)
        cards = ctk.CTkFrame(f, fg_color="transparent"); cards.grid(row=0, column=0, columnspan=2, sticky="ew")
        cards.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="c"); s.card_lbl = {}
        for i, c in enumerate(("EUR", "RUB", "CNY", "UZS")):
            k = card(cards); k.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
            badge(k, c).pack(anchor="w", padx=14, pady=(12, 0))
            ctk.CTkLabel(k, text=f"1 USD → {c}", text_color=MUT).pack(anchor="w", padx=14)
            s.card_lbl[c] = ctk.CTkLabel(k, text="—", font=ctk.CTkFont(size=20, weight="bold"))
            s.card_lbl[c].pack(anchor="w", padx=14, pady=(0, 12))
        q = card(f); q.grid(row=1, column=0, padx=5, pady=5, sticky="nsew")
        title(q, "Tezkor konvertor").pack(anchor="w", padx=16, pady=(14, 6))
        s.q_amt = tk.StringVar(value="100"); s.q_amt.trace_add("write", lambda *a: s.quick())
        ctk.CTkEntry(q, textvariable=s.q_amt, height=38).pack(fill="x", padx=16)
        s.q_pair = Pair(s, q, s.on_dash_pair); s.q_pair.pack(anchor="w", padx=16, pady=8)
        s.q_res = ctk.CTkLabel(q, text="—", font=ctk.CTkFont(size=20, weight="bold"), text_color=GREEN)
        s.q_res.pack(anchor="w", padx=16, pady=(0, 14))
        fv = card(f); fv.grid(row=1, column=1, padx=5, pady=5, sticky="nsew")
        title(fv, "Sevimli valyutalar").pack(anchor="w", padx=16, pady=(14, 6))
        s.fav_dash = ctk.CTkFrame(fv, fg_color="transparent"); s.fav_dash.pack(fill="both", expand=True, padx=8, pady=(0, 10))
        ch = ctk.CTkFrame(f, fg_color="transparent"); ch.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)
        ch.grid_columnconfigure(0, weight=1); ch.grid_rowconfigure(1, weight=1)
        hd = ctk.CTkFrame(ch, fg_color="transparent"); hd.grid(row=0, column=0, sticky="ew")
        title(hd, "Kurs o'zgarishi grafigi").pack(side="left")
        s.d_per = ctk.CTkSegmentedButton(hd, values=list(PERIODS), command=lambda v: s.draw_dash()); s.d_per.set("30 kun")
        s.d_per.pack(side="right")
        s.dchart = Chart(ch); s.dchart.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
    def refresh_cards(s):
        for c, l in s.card_lbl.items():
            r = s.rate("USD", c); l.configure(text=fmt(r) if r else "—")
    def on_dash_pair(s): s.quick(); s.draw_dash()
    def draw_dash(s):
        a, b = s.q_pair.get(); s.chart_load(s.dchart, a, b, PERIODS[s.d_per.get()])
    def quick(s):
        a, b = s.q_pair.get()
        try:
            v = logic.parse_amount(s.q_amt.get()); r = s.rate(a, b)
            s.q_res.configure(text=f"{fmt(v)} {a} = {fmt(v * r)} {b}" if r else "—", text_color=GREEN)
        except ValueError:
            s.q_res.configure(text="Summani to'g'ri kiriting", text_color=RED)

    # ---------- Converter ----------
    def build_converter(s):
        f = s.page("Converter"); c = card(f); c.pack(fill="x", padx=5, pady=5)
        title(c, "Valyuta konvertori").pack(anchor="w", padx=18, pady=(16, 8))
        s.c_amt = tk.StringVar(value="1000"); s.c_amt.trace_add("write", lambda *a: s.convert())
        ctk.CTkEntry(c, textvariable=s.c_amt, height=46, font=ctk.CTkFont(size=20)).pack(fill="x", padx=18)
        s.c_pair = Pair(s, c, s.convert); s.c_pair.pack(anchor="w", padx=18, pady=10)
        s.c_res = ctk.CTkLabel(c, text="—", font=ctk.CTkFont(size=28, weight="bold"), text_color=GREEN, wraplength=700)
        s.c_res.pack(anchor="w", padx=18)
        s.c_info = ctk.CTkLabel(c, text="", text_color=MUT, justify="left", anchor="w"); s.c_info.pack(anchor="w", padx=18, pady=8)
        s.sp_lbl = ctk.CTkLabel(c, text=""); s.sp_lbl.pack(anchor="w", padx=18)
        sl = ctk.CTkSlider(c, from_=0, to=10, number_of_steps=40, command=s.set_spread)
        sl.set(s.data["spread"]); sl.pack(fill="x", padx=18, pady=(0, 6)); s.set_spread(s.data["spread"], False)
        ctk.CTkLabel(c, text="API kursi — o'rta bozor kursi. Bank/ayirboshlash shoxobchasi sotib olish va sotish orasida "
                     "farq (spread) qo'yadi; uni shu yerda o'zingiz sozlang.", text_color=MUT, wraplength=700,
                     justify="left").pack(anchor="w", padx=18, pady=(0, 16))
    def set_spread(s, v, save=True):
        s.data["spread"] = round(float(v), 2); s.sp_lbl.configure(text=f"Bank ustamasi (spread): {s.data['spread']:.2f}%")
        if save: store.save(s.data); s.convert()
    def convert(s):
        if not s.rates: s.c_res.configure(text="Kurslar yuklanmoqda…", text_color=MUT); return
        a, b = s.c_pair.get()
        try: v = logic.parse_amount(s.c_amt.get())
        except ValueError:
            s.c_res.configure(text="Summani to'g'ri kiriting", text_color=RED); s.c_info.configure(text=""); return
        r = logic.convert(v, a, b, s.rates, s.data["spread"])
        s.c_res.configure(text=f"{fmt(v)} {a} = {fmt(r['mid_total'])} {b}", text_color=GREEN)
        s.c_info.configure(text=(f"O'rta bozor kursi:  1 {a} = {fmt(r['mid'])} {b}\n"
            f"Bank sotib oladi: {fmt(r['buy'])}   |   sotadi: {fmt(r['sell'])}  ({b})\n"
            f"Shoxobchada taxminan olasiz:  {fmt(r['bank_total'])} {b}  (farq {fmt(r['bank_total'] - r['mid_total'])} {b})"))

    # ---------- Currencies ----------
    def build_currencies(s):
        f = s.page("Currencies"); f.grid_columnconfigure(0, weight=1); f.grid_rowconfigure(1, weight=1)
        bar = ctk.CTkFrame(f, fg_color="transparent"); bar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        s.search = tk.StringVar(); s.search.trace_add("write", lambda *a: s.cur_rows())
        ctk.CTkEntry(bar, textvariable=s.search, placeholder_text="Qidirish (USD, euro…)", width=220).pack(side="left")
        s.sort = ctk.CTkOptionMenu(bar, values=["Kod A→Z", "Kod Z→A", "Kurs ↑", "Kurs ↓"], width=110, command=lambda v: s.cur_rows())
        s.sort.pack(side="left", padx=8)
        s.cur_base = ctk.CTkComboBox(bar, values=s.codes, width=100, state="readonly", command=lambda v: s.cur_rows()); s.cur_base.set("USD")
        s.cur_base.pack(side="left"); ctk.CTkLabel(bar, text="asos", text_color=MUT).pack(side="left", padx=4)
        s.cur_list = ctk.CTkScrollableFrame(f, fg_color=CARD, corner_radius=14); s.cur_list.grid(row=1, column=0, sticky="nsew")
    def cur_rows(s):
        for w in s.cur_list.winfo_children(): w.destroy()
        if not s.rates: ctk.CTkLabel(s.cur_list, text="Kurslar yuklanmoqda…", text_color=MUT).pack(pady=20); return
        base = s.cur_base.get(); q = s.search.get().strip().lower()
        items = [(c, s.rate(base, c)) for c in s.rates if not q or q in c.lower() or q in NAMES.get(c, "").lower()]
        srt = s.sort.get()
        items.sort(key=lambda x: x[0] if srt.startswith("Kod") else x[1], reverse=srt in ("Kod Z→A", "Kurs ↓"))
        for c, r in items[:80]:
            row = ctk.CTkFrame(s.cur_list, fg_color="transparent"); row.pack(fill="x", pady=2)
            badge(row, c).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=f"{c}   {NAMES.get(c, '')}", anchor="w").pack(side="left")
            fav = c in s.data["favorites"]
            ctk.CTkButton(row, text="★" if fav else "☆", width=32, fg_color="transparent", hover_color=PANEL,
                          text_color="#facc15" if fav else MUT, command=lambda c=c: s.toggle_fav(c)).pack(side="right", padx=6)
            ctk.CTkLabel(row, text=f"1 {base} = {fmt(r)}").pack(side="right", padx=10)
        if len(items) > 80: ctk.CTkLabel(s.cur_list, text=f"…yana {len(items) - 80} ta. Qidiruvdan foydalaning.", text_color=MUT).pack(pady=8)
        if not items: ctk.CTkLabel(s.cur_list, text="Hech narsa topilmadi.", text_color=MUT).pack(pady=20)

    # ---------- Statistics ----------
    def build_stats(s):
        f = s.page("Statistics"); f.grid_columnconfigure(0, weight=1); f.grid_rowconfigure(2, weight=1)
        bar = ctk.CTkFrame(f, fg_color="transparent"); bar.grid(row=0, column=0, sticky="ew")
        s.s_pair = Pair(s, bar, s.draw_stats, "USD", "EUR"); s.s_pair.pack(side="left")
        s.s_per = ctk.CTkSegmentedButton(bar, values=list(PERIODS), command=lambda v: s.draw_stats()); s.s_per.set("90 kun"); s.s_per.pack(side="right")
        s.s_cards = ctk.CTkFrame(f, fg_color="transparent"); s.s_cards.grid(row=1, column=0, sticky="ew", pady=6)
        s.s_cards.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="s"); s.s_lbl = {}
        for i, k in enumerate(("Min", "Max", "O'rtacha", "O'zgarish")):
            c = card(s.s_cards); c.grid(row=0, column=i, padx=5, sticky="ew")
            ctk.CTkLabel(c, text=k, text_color=MUT).pack(anchor="w", padx=12, pady=(10, 0))
            s.s_lbl[k] = ctk.CTkLabel(c, text="—", font=ctk.CTkFont(size=17, weight="bold")); s.s_lbl[k].pack(anchor="w", padx=12, pady=(0, 10))
        s.schart = Chart(f); s.schart.grid(row=2, column=0, sticky="nsew")
    def draw_stats(s):
        a, b = s.s_pair.get()
        for l in s.s_lbl.values(): l.configure(text="—", text_color=TXT)
        def done(pts):
            st = logic.stats(pts)
            s.s_lbl["Min"].configure(text=fmt(st["min"])); s.s_lbl["Max"].configure(text=fmt(st["max"]))
            s.s_lbl["O'rtacha"].configure(text=fmt(st["avg"]))
            s.s_lbl["O'zgarish"].configure(text=f"{st['change']:+.2f}%", text_color=GREEN if st["change"] >= 0 else RED)
        s.chart_load(s.schart, a, b, PERIODS[s.s_per.get()], done)

    # ---------- Favorites ----------
    def build_favorites(s):
        f = s.page("Favorites"); k = card(f); k.pack(fill="both", expand=True, padx=5, pady=5)
        s.fav_page = ctk.CTkScrollableFrame(k, fg_color="transparent"); s.fav_page.pack(fill="both", expand=True, padx=8, pady=8)
    def toggle_fav(s, c):
        fv = s.data["favorites"]; fv.remove(c) if c in fv else fv.append(c)
        store.save(s.data); s.fav_all(); s.cur_rows()
    def fav_all(s): s.fav_rows(s.fav_dash, False); s.fav_rows(s.fav_page, True)
    def fav_rows(s, frame, removable):
        for w in frame.winfo_children(): w.destroy()
        if not s.data["favorites"]:
            ctk.CTkLabel(frame, text="Sevimli valyuta yo'q.\nCurrencies bo'limida ★ ni bosing.", text_color=MUT).pack(pady=20); return
        for c in s.data["favorites"]:
            r = s.rate("USD", c); row = ctk.CTkFrame(frame, fg_color="transparent"); row.pack(fill="x", pady=3)
            badge(row, c).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=f"{c}  {NAMES.get(c, '')}", anchor="w").pack(side="left")
            if removable: ctk.CTkButton(row, text="✕", width=30, fg_color="transparent", hover_color=RED, command=lambda c=c: s.toggle_fav(c)).pack(side="right", padx=6)
            ctk.CTkLabel(row, text=f"1 USD = {fmt(r)}" if r else "—").pack(side="right", padx=10)

    # ---------- Alerts ----------
    def build_alerts(s):
        f = s.page("Alerts"); c = card(f); c.pack(fill="x", padx=5, pady=5)
        title(c, "Yangi ogohlantirish").pack(anchor="w", padx=16, pady=(14, 6))
        row = ctk.CTkFrame(c, fg_color="transparent"); row.pack(anchor="w", padx=16, pady=(0, 6))
        s.a_pair = Pair(s, row, lambda: None, "USD", "UZS"); s.a_pair.pack(side="left")
        s.a_op = ctk.CTkOptionMenu(row, values=["≥", "≤"], width=60); s.a_op.pack(side="left", padx=8)
        s.a_val = ctk.CTkEntry(row, width=120, placeholder_text="Kurs"); s.a_val.pack(side="left")
        ctk.CTkButton(row, text="Qo'shish", width=90, command=s.add_alert).pack(side="left", padx=8)
        s.a_err = ctk.CTkLabel(c, text="", text_color=RED); s.a_err.pack(anchor="w", padx=16, pady=(0, 10))
        s.a_list = ctk.CTkScrollableFrame(f, fg_color=CARD, corner_radius=14); s.a_list.pack(fill="both", expand=True, padx=5, pady=5)
        s.alert_rows()
    def add_alert(s):
        a, b = s.a_pair.get()
        try: v = logic.parse_amount(s.a_val.get()); assert v > 0 and a != b
        except (ValueError, AssertionError):
            s.a_err.configure(text="Musbat kurs kiriting va ikki xil valyuta tanlang."); return
        s.a_err.configure(text=""); s.data["alerts"].append({"a": a, "b": b, "op": s.a_op.get(), "v": v, "done": False})
        s.a_val.delete(0, "end"); store.save(s.data); s.alert_rows(); s.check_alerts()
    def del_alert(s, i): s.data["alerts"].pop(i); store.save(s.data); s.alert_rows()
    def alert_rows(s):
        for w in s.a_list.winfo_children(): w.destroy()
        if not s.data["alerts"]: ctk.CTkLabel(s.a_list, text="Ogohlantirishlar yo'q.", text_color=MUT).pack(pady=20)
        for i, al in enumerate(s.data["alerts"]):
            row = ctk.CTkFrame(s.a_list, fg_color="transparent"); row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=("✓ " if al["done"] else "◔ ") + f"1 {al['a']} {al['op']} {fmt(al['v'])} {al['b']}",
                         text_color=GREEN if al["done"] else TXT).pack(side="left", padx=10)
            ctk.CTkButton(row, text="✕", width=30, fg_color="transparent", hover_color=RED, command=lambda i=i: s.del_alert(i)).pack(side="right", padx=6)
    def check_alerts(s):
        hit = False
        for al in s.data["alerts"]:
            r = s.rate(al["a"], al["b"])
            if al["done"] or r is None: continue
            if (al["op"] == "≥" and r >= al["v"]) or (al["op"] == "≤" and r <= al["v"]):
                al["done"] = hit = True
                messagebox.showinfo("Ogohlantirish", f"1 {al['a']} = {fmt(r)} {al['b']}\nShart bajarildi: {al['op']} {fmt(al['v'])}")
        if hit: store.save(s.data)
        s.alert_rows()

    # ---------- Calculator ----------
    def build_calc(s):
        f = s.page("Calculator"); c = card(f); c.pack(padx=5, pady=5, anchor="n")
        s.k_var = tk.StringVar()
        ctk.CTkEntry(c, textvariable=s.k_var, height=52, width=320, font=ctk.CTkFont(size=22), justify="right").grid(row=0, column=0, columnspan=4, padx=14, pady=14)
        s.k_var.trace_add("write", lambda *a: None)
        keys = ["C", "⌫", "%", "÷", "7", "8", "9", "×", "4", "5", "6", "-", "1", "2", "3", "+", "0", ".", "(", ")"]
        for i, k in enumerate(keys):
            op = k in "÷×-+%"
            ctk.CTkButton(c, text=k, width=70, height=48, fg_color=ACC if op else PANEL, command=lambda k=k: s.key(k)).grid(row=1 + i // 4, column=i % 4, padx=4, pady=4)
        ctk.CTkButton(c, text="=", height=48, fg_color=GREEN, command=lambda: s.key("=")).grid(row=6, column=0, columnspan=4, sticky="ew", padx=8, pady=(4, 14))
    def key(s, k):
        v = s.k_var.get()
        if k == "C": s.k_var.set("")
        elif k == "⌫": s.k_var.set(v[:-1])
        elif k == "=":
            try:
                r = logic.calc_eval(v); s.k_var.set(f"{r:.10g}")
            except (ValueError, SyntaxError, ZeroDivisionError): s.k_var.set("Xato")
        else: s.k_var.set(("" if v == "Xato" else v) + k)

if __name__ == "__main__":
    App().mainloop()
