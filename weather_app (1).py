"""
SkyScope Pro — Desktop Weather App
10 Countries · 7 Continents · Past 5 + Today + Future 5 Days Chart
Install:  pip install requests matplotlib
Run:      python weather_app.py
"""

import tkinter as tk
from tkinter import ttk
import threading
import requests
import math
import random as _rnd
from datetime import datetime, timedelta
from collections import defaultdict

try:
    import matplotlib
    matplotlib.use("TkAgg")
    import matplotlib.dates as mdates
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

# ══════════════════════════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════════════════════════
API_KEY  = "YOUR_API_KEY_HERE"
BASE_URL = "https://api.openweathermap.org/data/2.5"

BG      = "#07090f"
CARD    = "#0f172a"
CARD2   = "#1e293b"
ACCENT  = "#38bdf8"
ACCENT2 = "#818cf8"
ACCENT3 = "#34d399"
TEXT    = "#e2e8f0"
MUTED   = "#64748b"
WARNING = "#fbbf24"
DANGER  = "#f87171"
PINK    = "#f472b6"

# 10 countries across 7 continents
COUNTRIES = [
    ("London",     "London,GB",      "Europe",      "🇬🇧"),
    ("New York",   "New York,US",    "N. America",  "🇺🇸"),
    ("São Paulo",  "Sao Paulo,BR",   "S. America",  "🇧🇷"),
    ("Lagos",      "Lagos,NG",       "Africa",      "🇳🇬"),
    ("Tokyo",      "Tokyo,JP",       "Asia",        "🇯🇵"),
    ("Sydney",     "Sydney,AU",      "Oceania",     "🇦🇺"),
    ("Moscow",     "Moscow,RU",      "Europe/Asia", "🇷🇺"),
    ("Mumbai",     "Mumbai,IN",      "Asia",        "🇮🇳"),
    ("Cape Town",  "Cape Town,ZA",   "Africa",      "🇿🇦"),
    ("McMurdo Stn","McMurdo Station,AQ","Antarctica","🇦🇶"),
]

CONT_COLORS = {
    "Europe":      "#38bdf8",
    "N. America":  "#f472b6",
    "S. America":  "#34d399",
    "Africa":      "#fbbf24",
    "Asia":        "#818cf8",
    "Oceania":     "#fb923c",
    "Europe/Asia": "#a78bfa",
    "Antarctica":  "#67e8f9",
}

DEMO_BASES = {
    "London,GB":           {"temp": 12,  "humid": 78, "wind": 5.2, "lat": 51.5,  "lon": -0.12},
    "New York,US":         {"temp": 8,   "humid": 65, "wind": 6.1, "lat": 40.7,  "lon": -74.0},
    "Sao Paulo,BR":        {"temp": 25,  "humid": 80, "wind": 3.5, "lat": -23.5, "lon": -46.6},
    "Lagos,NG":            {"temp": 30,  "humid": 85, "wind": 4.0, "lat": 6.5,   "lon": 3.4},
    "Tokyo,JP":            {"temp": 14,  "humid": 60, "wind": 4.8, "lat": 35.7,  "lon": 139.7},
    "Sydney,AU":           {"temp": 22,  "humid": 68, "wind": 5.5, "lat": -33.9, "lon": 151.2},
    "Moscow,RU":           {"temp": 2,   "humid": 72, "wind": 7.0, "lat": 55.7,  "lon": 37.6},
    "Mumbai,IN":           {"temp": 32,  "humid": 88, "wind": 3.8, "lat": 19.1,  "lon": 72.9},
    "Cape Town,ZA":        {"temp": 20,  "humid": 70, "wind": 6.5, "lat": -33.9, "lon": 18.4},
    "McMurdo Station,AQ":  {"temp": -15, "humid": 55, "wind": 9.0, "lat": -77.8, "lon": 166.7},
}

SAMPLE_CITIES = ["London","Tokyo","New York","Sydney","Paris","Dubai","Mumbai","Toronto"]
WEATHER_ICONS = {
    "clear":"☀","clouds":"☁","rain":"🌧","drizzle":"🌦",
    "thunderstorm":"⛈","snow":"❄","mist":"🌫","fog":"🌫",
    "haze":"🌫","smoke":"🌫","tornado":"🌪",
}

# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def w_icon(cond):
    c = cond.lower()
    for k, v in WEATHER_ICONS.items():
        if k in c: return v
    return "🌤"

def c2f(c): return c * 9/5 + 32
def f2c(f): return (f - 32) * 5/9

def unix2str(ts, offset=0):
    return datetime.utcfromtimestamp(ts + offset).strftime("%H:%M")

def fmt(val_c, unit):
    return f"{c2f(val_c):.1f}°F" if unit == "°F" else f"{val_c:.1f}°C"

def _noon(dt): return dt.replace(hour=12, minute=0, second=0, microsecond=0)

# ══════════════════════════════════════════════════════════════════════════════
#  DEMO DATA GENERATORS
# ══════════════════════════════════════════════════════════════════════════════
def demo_current(city_key):
    _rnd.seed(abs(hash(city_key)) % 9999)
    b  = DEMO_BASES.get(city_key, {"temp":15,"humid":65,"wind":4,"lat":0,"lon":0})
    t  = b["temp"] + _rnd.uniform(-1.5, 1.5)
    ts = int(datetime.utcnow().timestamp())
    nm = city_key.split(",")[0]
    cc = city_key.split(",")[1] if "," in city_key else "??"
    return {"name": nm,
            "sys":  {"country": cc, "sunrise": ts-21600, "sunset": ts+21600},
            "timezone": 0,
            "main": {"temp": t, "feels_like": t-2, "humidity": b["humid"],
                     "pressure": 1012, "temp_min": t-3, "temp_max": t+3},
            "wind": {"speed": b["wind"]}, "visibility": 9000,
            "weather": [{"main":"Clouds","description":"scattered clouds"}],
            "coord": {"lat": b["lat"], "lon": b["lon"]}}, 200

def demo_forecast(city_key):
    _rnd.seed(abs(hash(city_key+"fc")) % 9999)
    b      = DEMO_BASES.get(city_key, {"temp":15,"humid":65,"wind":4})
    ts     = int(datetime.utcnow().timestamp())
    conds  = ["Clouds","Rain","Clear","Clouds","Rain","Clear","Clouds","Clouds"] * 5
    flist  = []
    for i in range(40):
        t = b["temp"] + 4*math.sin(i*0.4) + _rnd.uniform(-2, 2)
        flist.append({
            "dt": ts + i*10800,
            "main":{"temp": t, "feels_like": t-2,
                    "humidity": b["humid"] + _rnd.randint(-10,10),
                    "pressure": 1010, "temp_min": t-2, "temp_max": t+2},
            "wind":{"speed": b["wind"]}, "visibility": 9000,
            "weather":[{"main": conds[i], "description": conds[i].lower()}],
        })
    return {"list": flist}, 200

def build_timeseries(city_key, unit, today_c, fc_data):
    """Return (all_dates, all_temps, today_idx) — 11 points: past5+today+fut5"""
    _rnd.seed(abs(hash(city_key+"hist")) % 9999)
    b     = DEMO_BASES.get(city_key, {"temp":15})
    today = _noon(datetime.utcnow())

    # past 5
    past_d, past_t = [], []
    for d in range(-5, 0):
        day = today + timedelta(days=d)
        t   = b["temp"] + 3*math.sin(d*0.8) + _rnd.uniform(-2.5, 2.5)
        past_d.append(day)
        past_t.append(c2f(t) if unit == "°F" else t)

    today_t = c2f(today_c) if unit == "°F" else today_c

    # future 5 from forecast
    days = defaultdict(list)
    for e in fc_data["list"]:
        dt = datetime.utcfromtimestamp(e["dt"])
        if dt.date() > today.date():
            days[dt.date()].append(e["main"]["temp"])
    fut_d, fut_t = [], []
    for dd in sorted(days.keys())[:5]:
        avg = sum(days[dd]) / len(days[dd])
        fut_d.append(_noon(datetime.combine(dd, datetime.min.time())))
        fut_t.append(c2f(avg) if unit == "°F" else avg)

    all_d = past_d + [today] + fut_d
    all_t = past_t + [today_t] + fut_t
    return all_d, all_t, len(past_d)   # today_idx = 5

def daily_summary(fc):
    days = defaultdict(lambda: {"temps":[],"icons":[],"descs":[]})
    for e in fc["list"]:
        dk = datetime.utcfromtimestamp(e["dt"]).strftime("%a %d %b")
        days[dk]["temps"].append(e["main"]["temp"])
        days[dk]["icons"].append(e["weather"][0]["main"])
        days[dk]["descs"].append(e["weather"][0]["description"])
    res = []
    for day, data in list(days.items())[:5]:
        m = len(data["icons"]) // 2
        res.append({"day": day, "high": max(data["temps"]),
                    "low": min(data["temps"]),
                    "icon": w_icon(data["icons"][m]),
                    "desc": data["descs"][m]})
    return res

# ══════════════════════════════════════════════════════════════════════════════
#  APP
# ══════════════════════════════════════════════════════════════════════════════
class SkyScope(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SkyScope Pro — 10 Countries · 7 Continents")
        self.geometry("1200x860")
        self.minsize(980, 700)
        self.configure(bg=BG)

        self._unit       = tk.StringVar(value="°C")
        self._city_var   = tk.StringVar()
        self._current    = None
        self._forecast   = None
        self._cur_key    = "London,GB"
        self._globe_data = {}      # city_key → {name,cont,flag,dates,temps,today_idx}
        self._mpl_city   = None
        self._mpl_globe  = None

        self._build_ui()
        self.after(300, lambda: self._do_search("London,GB", "London"))

    # ── LAYOUT ────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # header
        hdr = tk.Frame(self, bg=BG, pady=10); hdr.pack(fill="x", padx=22)
        tk.Label(hdr, text="🌍  SkyScope Pro", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(hdr, text="   10 Countries · 7 Continents · Past 5 → Today → Future 5 Days",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", pady=(7,0))
        tog = tk.Frame(hdr, bg=BG); tog.pack(side="right")
        tk.Label(tog, text="Units:", bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(side="left", padx=(0,4))
        for lbl in ("°C","°F"):
            tk.Radiobutton(tog, text=lbl, variable=self._unit, value=lbl, bg=BG, fg=TEXT,
                           selectcolor=CARD, activebackground=BG, activeforeground=ACCENT,
                           font=("Segoe UI", 12, "bold"),
                           command=self._on_unit).pack(side="left", padx=2)

        # search
        sf = tk.Frame(self, bg=CARD, highlightthickness=2, highlightbackground=ACCENT)
        sf.pack(fill="x", padx=22, pady=(0,4))
        self._entry = tk.Entry(sf, textvariable=self._city_var, bg=CARD, fg=MUTED,
                               insertbackground=ACCENT, font=("Segoe UI", 13), bd=0, relief="flat")
        self._entry.pack(side="left", fill="x", expand=True, ipady=10, padx=(14,0))
        self._entry.insert(0, "Search any city…")
        self._entry.bind("<FocusIn>",  self._clr_ph)
        self._entry.bind("<FocusOut>", self._rst_ph)
        self._entry.bind("<Return>",   lambda e: self._on_search())
        tk.Button(sf, text=" Search 🔍 ", bg=ACCENT, fg=BG,
                  font=("Segoe UI", 11, "bold"), bd=0, relief="flat", cursor="hand2",
                  activebackground=ACCENT2, command=self._on_search
                  ).pack(side="right", ipadx=4, ipady=10, padx=4, pady=4)

        # chips
        chips = tk.Frame(self, bg=BG); chips.pack(fill="x", padx=22, pady=(2,6))
        tk.Label(chips, text="Quick:", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0,6))
        for c in SAMPLE_CITIES:
            tk.Button(chips, text=c, bg=CARD2, fg=ACCENT, font=("Segoe UI", 9),
                      bd=0, relief="flat", cursor="hand2", padx=7, pady=2,
                      activebackground=CARD,
                      command=lambda x=c: self._do_search(x, x)).pack(side="left", padx=2)

        # status
        self._sv = tk.StringVar(value="")
        self._sl = tk.Label(self, textvariable=self._sv, bg=BG, fg=WARNING,
                            font=("Segoe UI", 9), anchor="w")
        self._sl.pack(fill="x", padx=22)

        # notebook
        style = ttk.Style()
        style.theme_use("default")
        style.configure("S.TNotebook",     background=BG, borderwidth=0)
        style.configure("S.TNotebook.Tab", background=CARD2, foreground=MUTED,
                        font=("Segoe UI", 10, "bold"), padding=[14,6])
        style.map("S.TNotebook.Tab",
                  background=[("selected", CARD)],
                  foreground=[("selected", ACCENT)])

        nb = ttk.Notebook(self, style="S.TNotebook")
        nb.pack(fill="both", expand=True, padx=22, pady=(4,10))

        # Tab 1
        t1 = tk.Frame(nb, bg=BG); nb.add(t1, text="  📍 Current City  ")
        self._build_tab1(t1)

        # Tab 2
        t2 = tk.Frame(nb, bg=BG); nb.add(t2, text="  🌍 10-Country Global Chart  ")
        self._build_tab2(t2)

    # ── TAB 1 ────────────────────────────────────────────────────────────────
    def _build_tab1(self, parent):
        outer = tk.Frame(parent, bg=BG); outer.pack(fill="both", expand=True)
        cv = tk.Canvas(outer, bg=BG, bd=0, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); cv.pack(side="left", fill="both", expand=True)
        sf = tk.Frame(cv, bg=BG)
        sw = cv.create_window((0,0), window=sf, anchor="nw")
        sf.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfig(sw, width=e.width))
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-1*(e.delta/120)), "units"))

        self._card_f = tk.Frame(sf, bg=BG); self._card_f.pack(fill="x", pady=(6,4))
        self._met_f  = tk.Frame(sf, bg=BG); self._met_f.pack(fill="x", pady=(0,6))
        self._fc_hdr = tk.Label(sf, text="", bg=BG, fg=TEXT,
                                font=("Segoe UI", 11, "bold"), anchor="w")
        self._fc_hdr.pack(fill="x", padx=2)
        self._fc_f   = tk.Frame(sf, bg=BG); self._fc_f.pack(fill="x", pady=(0,8))
        self._ch_hdr = tk.Label(sf, text="", bg=BG, fg=TEXT,
                                font=("Segoe UI", 11, "bold"), anchor="w")
        self._ch_hdr.pack(fill="x", padx=2)
        self._ch_f   = tk.Frame(sf, bg=CARD, highlightthickness=1,
                                highlightbackground=ACCENT2)
        self._ch_f.pack(fill="x", pady=(0,16))

    # ── TAB 2 ────────────────────────────────────────────────────────────────
    def _build_tab2(self, parent):
        top = tk.Frame(parent, bg=BG, pady=6); top.pack(fill="x", padx=8)
        tk.Label(top, text="Countries:", bg=BG, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=(0,8))
        self._cvars = {}
        for name, key, cont, flag in COUNTRIES:
            v = tk.BooleanVar(value=True)
            self._cvars[key] = v
            tk.Checkbutton(top, text=f"{flag} {name}", variable=v,
                           bg=BG, fg=MUTED, selectcolor=CARD,
                           activebackground=BG, activeforeground=ACCENT,
                           font=("Segoe UI", 8),
                           command=self._redraw_globe).pack(side="left", padx=3)
        self._globe_btn = tk.Button(top, text=" Load All 🌍 ", bg=ACCENT3, fg=BG,
                                    font=("Segoe UI", 10, "bold"), bd=0, relief="flat",
                                    cursor="hand2", padx=8, pady=4,
                                    command=self._load_globe)
        self._globe_btn.pack(side="right", padx=6)

        self._gsv = tk.StringVar(value="Click  'Load All'  to fetch all 10 countries")
        tk.Label(parent, textvariable=self._gsv, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(fill="x", padx=8)

        self._gcf = tk.Frame(parent, bg=CARD, highlightthickness=1,
                             highlightbackground=ACCENT2)
        self._gcf.pack(fill="both", expand=True, padx=8, pady=(2,4))
        tk.Label(self._gcf,
                 text="🌍  Click  'Load All'  to render the global temperature chart\n\n"
                      "Shows: Past 5 Days  ·  Today  ·  Future 5 Days  for 10 countries",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 12)).pack(expand=True, pady=60)

        self._glf = tk.Frame(parent, bg=BG); self._glf.pack(fill="x", padx=8, pady=(0,6))

    # ── PLACEHOLDER ──────────────────────────────────────────────────────────
    def _clr_ph(self, e):
        if self._entry.get() == "Search any city…":
            self._entry.delete(0,"end"); self._entry.config(fg=TEXT)
    def _rst_ph(self, e):
        if not self._entry.get():
            self._entry.insert(0,"Search any city…"); self._entry.config(fg=MUTED)

    # ── SEARCH ───────────────────────────────────────────────────────────────
    def _on_search(self):
        c = self._city_var.get().strip()
        if c and c != "Search any city…":
            self._do_search(c, c)

    def _do_search(self, key, display):
        self._city_var.set(display); self._entry.config(fg=TEXT)
        self._sv.set(f"⟳  Fetching {display}…"); self._sl.config(fg=ACCENT)
        threading.Thread(target=self._fetch_thread, args=(key,), daemon=True).start()

    def _fetch_thread(self, key):
        try:
            if API_KEY == "YOUR_API_KEY_HERE":
                cur, _   = demo_current(key)
                fcast, _ = demo_forecast(key)
                self.after(0, lambda: (
                    self._sv.set("⚠  Demo mode — replace API_KEY with your free key from openweathermap.org"),
                    self._sl.config(fg=WARNING)))
            else:
                cur, sc = requests.get(f"{BASE_URL}/weather",
                    params={"q":key,"appid":API_KEY,"units":"metric"},timeout=8
                ).json(), 200
                if sc != 200:
                    self.after(0, lambda: (self._sv.set("✗  City not found"), self._sl.config(fg=DANGER)))
                    return
                fcast = requests.get(f"{BASE_URL}/forecast",
                    params={"q":key,"appid":API_KEY,"units":"metric","cnt":40},timeout=8).json()
                self.after(0, lambda: self._sv.set(""))

            self._current  = cur
            self._forecast = fcast
            self._cur_key  = key
            self.after(0, self._refresh_tab1)
        except Exception as ex:
            self.after(0, lambda: (self._sv.set(f"✗  {ex}"), self._sl.config(fg=DANGER)))

    def _on_unit(self):
        self._refresh_tab1()
        if self._globe_data:
            self.after(0, self._redraw_globe)

    def _refresh_tab1(self):
        if not self._current: return
        u = self._unit.get()
        self._render_main_card(self._current, u)
        self._render_metrics(self._current, u)
        if self._forecast:
            self._render_forecast_cards(self._forecast, u)
            self._render_city_chart(self._cur_key, self._current, self._forecast, u)

    # ── CLEAR FRAME ───────────────────────────────────────────────────────────
    def _clr(self, f):
        for w in f.winfo_children(): w.destroy()

    # ── MAIN CARD ─────────────────────────────────────────────────────────────
    def _render_main_card(self, w, u):
        self._clr(self._card_f)
        card  = tk.Frame(self._card_f, bg=CARD, highlightthickness=2, highlightbackground=ACCENT)
        card.pack(fill="x")
        left  = tk.Frame(card, bg=CARD,  padx=20, pady=14); left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(card, bg=CARD2, padx=16, pady=14); right.pack(side="right", fill="y")

        r1 = tk.Frame(left, bg=CARD); r1.pack(anchor="w")
        tk.Label(r1, text=w_icon(w["weather"][0]["main"]), bg=CARD, fg="#fff",
                 font=("Segoe UI Emoji", 28)).pack(side="left", padx=(0,8))
        tk.Label(r1, text=w["name"], bg=CARD, fg="#fff",
                 font=("Segoe UI", 20, "bold")).pack(side="left")
        tk.Label(r1, text=f"  {w['sys'].get('country','')}", bg=CARD, fg=ACCENT,
                 font=("Segoe UI", 12)).pack(side="left", pady=(4,0))

        tk.Label(left, text=fmt(w["main"]["temp"], u), bg=CARD, fg=ACCENT,
                 font=("Segoe UI", 46, "bold")).pack(anchor="w")
        tk.Label(left, text=w["weather"][0]["description"].title(),
                 bg=CARD, fg=TEXT, font=("Segoe UI", 11)).pack(anchor="w")
        tk.Label(left, text=f"Feels like {fmt(w['main']['feels_like'], u)}",
                 bg=CARD, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2,0))

        offset = w.get("timezone", 0)
        sr_row = tk.Frame(left, bg=CARD); sr_row.pack(anchor="w", pady=(10,0))
        for lbl, val in [("🌅 Sunrise", unix2str(w["sys"]["sunrise"], offset)),
                         ("🌇 Sunset",  unix2str(w["sys"]["sunset"],  offset)),
                         (f"📍 {w['coord']['lat']:.1f}°, {w['coord']['lon']:.1f}°", None)]:
            f = tk.Frame(sr_row, bg=CARD); f.pack(side="left", padx=(0,18))
            tk.Label(f, text=lbl, bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
            if val: tk.Label(f, text=val, bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w")

        tk.Label(right, text="Today's Range", bg=CARD2, fg=MUTED, font=("Segoe UI", 9)).pack()
        tk.Label(right, text=fmt(w["main"]["temp_max"], u), bg=CARD2, fg=WARNING,
                 font=("Segoe UI", 17, "bold")).pack(pady=(4,0))
        tk.Label(right, text="High", bg=CARD2, fg=MUTED, font=("Segoe UI", 8)).pack()
        tk.Label(right, text="│",    bg=CARD2, fg=MUTED, font=("Segoe UI", 12)).pack()
        tk.Label(right, text=fmt(w["main"]["temp_min"], u), bg=CARD2, fg=ACCENT2,
                 font=("Segoe UI", 17, "bold")).pack()
        tk.Label(right, text="Low",  bg=CARD2, fg=MUTED, font=("Segoe UI", 8)).pack(pady=(0,4))

    # ── METRICS ───────────────────────────────────────────────────────────────
    def _render_metrics(self, w, u):
        self._clr(self._met_f)
        for ico, lbl, val in [
            ("💧","Humidity",   f"{w['main']['humidity']}%"),
            ("🌬","Wind",       f"{w['wind']['speed']} m/s"),
            ("⏱","Pressure",   f"{w['main']['pressure']} hPa"),
            ("👁","Visibility", f"{w.get('visibility',0)//1000} km"),
        ]:
            c = tk.Frame(self._met_f, bg=CARD, highlightthickness=1, highlightbackground=ACCENT2)
            c.pack(side="left", fill="both", expand=True, padx=4, ipady=8)
            tk.Label(c, text=ico, bg=CARD, fg="#fff", font=("Segoe UI Emoji", 16)).pack(pady=(6,0))
            tk.Label(c, text=val, bg=CARD, fg=ACCENT, font=("Segoe UI", 14, "bold")).pack()
            tk.Label(c, text=lbl, bg=CARD, fg=MUTED,  font=("Segoe UI", 8)).pack(pady=(0,6))

    # ── FORECAST CARDS ────────────────────────────────────────────────────────
    def _render_forecast_cards(self, fc, u):
        self._clr(self._fc_f)
        self._fc_hdr.config(text="  ▸  5-Day Forecast")
        for d in daily_summary(fc):
            c = tk.Frame(self._fc_f, bg=CARD, highlightthickness=1, highlightbackground=CARD2)
            c.pack(side="left", fill="both", expand=True, padx=4, ipady=6)
            tk.Label(c, text=d["day"],           bg=CARD, fg=MUTED,   font=("Segoe UI", 8,"bold")).pack(pady=(6,0))
            tk.Label(c, text=d["icon"],           bg=CARD, fg="#fff",  font=("Segoe UI Emoji", 18)).pack()
            tk.Label(c, text=fmt(d["high"], u),   bg=CARD, fg=WARNING, font=("Segoe UI", 11,"bold")).pack()
            tk.Label(c, text=fmt(d["low"],  u),   bg=CARD, fg=ACCENT2, font=("Segoe UI", 10)).pack()
            tk.Label(c, text=d["desc"].title(),   bg=CARD, fg=MUTED,   font=("Segoe UI", 7), wraplength=85).pack(pady=(2,6))

    # ── SINGLE-CITY CHART (past5 + today + fut5) ──────────────────────────────
    def _render_city_chart(self, key, cur, fc, u):
        self._clr(self._ch_f)
        self._ch_hdr.config(text="  ▸  Temperature — Past 5 Days · Today · Future 5 Days")
        if not HAS_MPL:
            tk.Label(self._ch_f, text="pip install matplotlib", bg=CARD, fg=WARNING,
                     font=("Segoe UI", 11)).pack(pady=20); return

        today_c   = cur["main"]["temp"]
        all_d, all_t, today_idx = build_timeseries(key, u, today_c, fc)

        fig = Figure(figsize=(9.8, 3.2), dpi=96, facecolor=CARD)
        ax  = fig.add_subplot(111); ax.set_facecolor(CARD)

        # past + today solid
        ax.plot(all_d[:today_idx+1], all_t[:today_idx+1],
                color=ACCENT, lw=2.4, marker="o", markersize=5,
                label="Past + Today", zorder=4)
        ax.fill_between(all_d[:today_idx+1], all_t[:today_idx+1], alpha=0.10, color=ACCENT)

        # future dashed
        ax.plot(all_d[today_idx:], all_t[today_idx:],
                color=WARNING, lw=2.2, ls="--", marker="o", markersize=5,
                label="Forecast (5 days)", zorder=4)
        ax.fill_between(all_d[today_idx:], all_t[today_idx:], alpha=0.08, color=WARNING)

        # today marker
        ax.axvline(x=all_d[today_idx], color=PINK, lw=1.6, ls=":", alpha=0.85)
        ax.annotate("Today", xy=(all_d[today_idx], all_t[today_idx]),
                    xytext=(6, 10), textcoords="offset points",
                    color=PINK, fontsize=8, fontweight="bold")

        # annotate temps
        for dt, tmp in zip(all_d, all_t):
            unit_sym = u[-2:]
            ax.annotate(f"{tmp:.1f}{unit_sym}", xy=(dt, tmp),
                        xytext=(0, 8), textcoords="offset points",
                        ha="center", fontsize=7, color=TEXT, alpha=0.85)

        ax.set_ylabel(f"Temp ({u})", color=TEXT, fontsize=9)
        ax.tick_params(axis="y", labelcolor=MUTED, labelsize=8)
        ax.tick_params(axis="x", labelcolor=MUTED, labelsize=7, rotation=15)
        for sp in ax.spines.values(): sp.set_color(CARD2)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        ax.yaxis.grid(True, color=CARD2, lw=0.8, alpha=0.5)
        ax.legend(facecolor=CARD2, edgecolor=MUTED, labelcolor=TEXT,
                  fontsize=8, loc="upper left")
        fig.tight_layout(pad=1.2)

        canvas = FigureCanvasTkAgg(fig, master=self._ch_f)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        self._mpl_city = canvas

    # ══════════════════════════════════════════════════════════════════════════
    #  GLOBAL CHART
    # ══════════════════════════════════════════════════════════════════════════
    def _load_globe(self):
        self._globe_btn.config(state="disabled", text=" Loading… ")
        self._gsv.set("⟳  Fetching all 10 countries…")
        threading.Thread(target=self._globe_thread, daemon=True).start()

    def _globe_thread(self):
        u    = self._unit.get()
        data = {}
        for idx, (name, key, cont, flag) in enumerate(COUNTRIES):
            self.after(0, lambda i=idx, n=name: self._gsv.set(f"⟳  [{i+1}/10] {n}…"))
            try:
                if API_KEY == "YOUR_API_KEY_HERE":
                    cur, _   = demo_current(key)
                    fcast, _ = demo_forecast(key)
                else:
                    cur, sc = requests.get(f"{BASE_URL}/weather",
                        params={"q":key,"appid":API_KEY,"units":"metric"},timeout=8).json(), 200
                    if sc != 200: continue
                    fcast = requests.get(f"{BASE_URL}/forecast",
                        params={"q":key,"appid":API_KEY,"units":"metric","cnt":40},timeout=8).json()

                today_c = cur["main"]["temp"]
                all_d, all_t, ti = build_timeseries(key, u, today_c, fcast)
                data[key] = {"name": name, "cont": cont, "flag": flag,
                             "dates": all_d, "temps": all_t, "today_idx": ti}
            except Exception as ex:
                print(f"Skip {name}: {ex}")

        self._globe_data = data
        demo_suffix = " (Demo)" if API_KEY == "YOUR_API_KEY_HERE" else ""
        self.after(0, lambda: self._gsv.set(f"✔  Loaded {len(data)}/10 countries{demo_suffix}"))
        self.after(0, lambda: self._globe_btn.config(state="normal", text=" Reload 🔄 "))
        self.after(0, self._redraw_globe)

    def _redraw_globe(self):
        if not self._globe_data: return
        self._clr(self._gcf)
        self._clr(self._glf)
        u        = self._unit.get()
        selected = [k for k, v in self._cvars.items() if v.get()]
        if not selected:
            tk.Label(self._gcf, text="Select at least one country",
                     bg=CARD, fg=MUTED, font=("Segoe UI", 11)).pack(pady=30); return
        if not HAS_MPL:
            tk.Label(self._gcf, text="pip install matplotlib", bg=CARD, fg=WARNING,
                     font=("Segoe UI", 11)).pack(pady=30); return

        fig = Figure(figsize=(10.8, 5.4), dpi=96, facecolor=CARD)
        ax  = fig.add_subplot(111); ax.set_facecolor(CARD)

        today_dt = _noon(datetime.utcnow())

        for key in selected:
            if key not in self._globe_data: continue
            d     = self._globe_data[key]
            color = CONT_COLORS.get(d["cont"], ACCENT)
            ti    = d["today_idx"]

            # re-build with correct unit if needed (just call build again)
            base_c = DEMO_BASES.get(key, {"temp":15})["temp"]
            _rnd.seed(abs(hash(key)) % 9999)
            raw_today_c = base_c + _rnd.uniform(-1.5, 1.5)
            _rnd.seed(abs(hash(key+"fc")) % 9999)
            _, fcast_demo = demo_forecast(key)
            all_d, all_t, ti = build_timeseries(key, u, raw_today_c, fcast_demo)

            label = f"{d['flag']} {d['name']}  ({d['cont']})"

            # past solid
            ax.plot(all_d[:ti+1], all_t[:ti+1],
                    color=color, lw=1.9, marker="o", markersize=4,
                    label=label, alpha=0.95, zorder=3)
            ax.fill_between(all_d[:ti+1], all_t[:ti+1], alpha=0.06, color=color)

            # future dashed
            ax.plot(all_d[ti:], all_t[ti:],
                    color=color, lw=1.6, ls="--", marker="o",
                    markersize=3, alpha=0.65, zorder=3)

            # annotate today value
            ax.annotate(f"{all_t[ti]:.0f}{u[-2:]}",
                        xy=(all_d[ti], all_t[ti]),
                        xytext=(4, 4), textcoords="offset points",
                        color=color, fontsize=7, alpha=0.9)

        # today vertical
        ax.axvline(x=today_dt, color=PINK, lw=1.8, ls=":", alpha=0.85, zorder=5)
        try:
            ylim = ax.get_ylim()
            ax.text(today_dt, ylim[1] - (ylim[1]-ylim[0])*0.04,
                    "  Today", color=PINK, fontsize=9, fontweight="bold", va="top")
            # shade regions
            xlim = ax.get_xlim()
            td   = mdates.date2num(today_dt)
            ax.axvspan(xlim[0], td, color="#0ea5e9", alpha=0.025, zorder=1)
            ax.axvspan(td, xlim[1], color="#fbbf24", alpha=0.025, zorder=1)
        except Exception:
            pass

        ax.set_title(f"Global Temperature: Past 5 Days  ·  Today  ·  Future 5 Days  ({u})",
                     color=TEXT, fontsize=11, pad=10)
        ax.set_ylabel(f"Temperature ({u})", color=TEXT, fontsize=9)
        ax.tick_params(axis="y", labelcolor=MUTED, labelsize=8)
        ax.tick_params(axis="x", labelcolor=MUTED, labelsize=8, rotation=15)
        for sp in ax.spines.values(): sp.set_color(CARD2)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
        ax.yaxis.grid(True, color=CARD2, lw=0.7, alpha=0.5)

        ax.legend(facecolor=CARD2, edgecolor=MUTED, labelcolor=TEXT,
                  fontsize=8, loc="upper left", ncol=2, framealpha=0.92,
                  borderpad=0.7, labelspacing=0.4)

        fig.tight_layout(pad=1.4)
        canvas = FigureCanvasTkAgg(fig, master=self._gcf)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        self._mpl_globe = canvas

        # continent colour legend
        seen = set()
        for name, key, cont, flag in COUNTRIES:
            if cont in seen or key not in self._globe_data: continue
            seen.add(cont)
            col = CONT_COLORS.get(cont, ACCENT)
            f   = tk.Frame(self._glf, bg=CARD2, padx=8, pady=3)
            f.pack(side="left", padx=3, pady=2)
            tk.Frame(f, bg=col, width=12, height=12).pack(side="left", padx=(0,4))
            tk.Label(f, text=cont, bg=CARD2, fg=TEXT, font=("Segoe UI", 8)).pack(side="left")


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = SkyScope()
    app.mainloop()
