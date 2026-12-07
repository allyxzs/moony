"""Moony — calendário lunar e diário local de observação do céu."""
from __future__ import annotations

import math
import sqlite3
import tkinter as tk
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

VERSION = "1.0.0"
SYNODIC_MONTH = 29.530588853
NEW_MOON_EPOCH = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
COLORS = {
    "bg": "#111522", "panel": "#191e30", "panel2": "#20263a", "line": "#30374c",
    "ink": "#f2f0ff", "muted": "#9da3ba", "lavender": "#c9b9ff", "moon": "#eee8d7",
    "moon_shadow": "#34394d", "gold": "#f4ca7a", "blue": "#8fb7e8", "green": "#91c5b5",
}
PHASE_NAMES = ["Lua Nova", "Lua Crescente", "Quarto Crescente", "Lua Gibosa Crescente", "Lua Cheia", "Lua Gibosa Minguante", "Quarto Minguante", "Lua Minguante"]
KEY_PHASES = [(0.0, "Lua Nova"), (0.25, "Quarto Crescente"), (0.5, "Lua Cheia"), (0.75, "Quarto Minguante")]
MONTHS_PT = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
MONTHS_ABBR_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def lunar_age(moment: datetime) -> float:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    days = (moment.astimezone(timezone.utc) - NEW_MOON_EPOCH).total_seconds() / 86400
    return days % SYNODIC_MONTH


def phase_fraction(moment: datetime) -> float:
    return lunar_age(moment) / SYNODIC_MONTH


def phase_name(phase: float) -> str:
    if phase < 0.025 or phase >= 0.975: return PHASE_NAMES[0]
    if phase < 0.22: return PHASE_NAMES[1]
    if phase < 0.28: return PHASE_NAMES[2]
    if phase < 0.47: return PHASE_NAMES[3]
    if phase < 0.53: return PHASE_NAMES[4]
    if phase < 0.72: return PHASE_NAMES[5]
    if phase < 0.78: return PHASE_NAMES[6]
    return PHASE_NAMES[7]


def illumination(phase: float) -> float:
    return (1 - math.cos(2 * math.pi * phase)) / 2


def next_lunar_events(moment: datetime, amount: int = 2):
    """Return upcoming quarter phases from a mean synodic-cycle model."""
    if moment.tzinfo is None: moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc)
    elapsed = (moment - NEW_MOON_EPOCH).total_seconds() / 86400
    lunation = math.floor(elapsed / SYNODIC_MONTH)
    candidates = []
    for cycle in range(lunation - 1, lunation + 3):
        for fraction, name in KEY_PHASES:
            event_day = cycle * SYNODIC_MONTH + fraction * SYNODIC_MONTH
            when = NEW_MOON_EPOCH + timedelta(days=event_day)
            if when > moment:
                candidates.append((when, name))
    return sorted(candidates, key=lambda item: item[0])[:amount]


def draw_moon(canvas: tk.Canvas, cx: float, cy: float, radius: float, phase: float,
              lit: str = COLORS["moon"], shadow: str = COLORS["moon_shadow"], outline: str = ""):
    """Draw the projected illuminated portion as a sampled terminator polygon."""
    x0, y0, x1, y1 = cx-radius, cy-radius, cx+radius, cy+radius
    canvas.create_oval(x0, y0, x1, y1, fill=shadow, outline=outline or shadow, width=1)
    phase %= 1
    steps = max(16, int(radius * 2))
    ys = [-radius + 2 * radius * i / steps for i in range(steps + 1)]
    # The edge path follows one limb; the reverse path closes the illuminated crescent.
    if phase <= 0.5:
        edge_points = [(cx + math.sqrt(max(0, radius*radius-y*y)), cy+y) for y in ys]
        term_points = [(cx + math.sqrt(max(0, radius*radius-y*y))*math.cos(2*math.pi*phase), cy+y) for y in reversed(ys)]
    else:
        edge_points = [(cx - math.sqrt(max(0, radius*radius-y*y)), cy+y) for y in reversed(ys)]
        term_points = [(cx - math.sqrt(max(0, radius*radius-y*y))*math.cos(2*math.pi*phase), cy+y) for y in ys]
    polygon = [coord for point in edge_points + term_points for coord in point]
    canvas.create_polygon(*polygon, fill=lit, outline="", smooth=True)


class MoonyApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"Moony · Calendário lunar  {VERSION}")
        self.root.geometry("1280x850")
        self.root.minsize(1050, 720)
        self.root.configure(bg=COLORS["bg"])
        self.selected_date = date.today()
        self.calendar_year = self.selected_date.year
        self.calendar_month = self.selected_date.month
        self.db_path = Path.home() / ".moony" / "observations.sqlite3"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._configure_style()
        self._build()
        self.render()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS observations (id INTEGER PRIMARY KEY, observed_on TEXT NOT NULL, note TEXT NOT NULL, conditions TEXT NOT NULL DEFAULT 'Não informado', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")

    def _configure_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Moony.Treeview", background=COLORS["panel"], fieldbackground=COLORS["panel"], foreground=COLORS["ink"], rowheight=31, borderwidth=0, font=("TkDefaultFont", 9))
        style.configure("Moony.Treeview.Heading", background=COLORS["panel"], foreground=COLORS["muted"], relief="flat", font=("TkDefaultFont", 8, "bold"), padding=(8, 8))
        style.map("Moony.Treeview", background=[("selected", "#34304b")], foreground=[("selected", COLORS["ink"])])
        style.configure("Moony.Vertical.TScrollbar", background=COLORS["panel2"], troughcolor=COLORS["bg"], bordercolor=COLORS["bg"], arrowcolor=COLORS["muted"])

    def _build(self):
        top = tk.Frame(self.root, bg=COLORS["bg"], height=83); top.pack(fill="x", padx=28); top.pack_propagate(False)
        brand = tk.Frame(top, bg=COLORS["bg"]); brand.pack(side="left", pady=16)
        logo = tk.Canvas(brand, width=48, height=48, bg=COLORS["bg"], highlightthickness=0); logo.pack(side="left", padx=(0, 12))
        draw_moon(logo, 24, 24, 16, 0.37, lit="#eee8d7", shadow=COLORS["bg"])
        tk.Label(brand, text="moony", bg=COLORS["bg"], fg=COLORS["ink"], font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        tk.Label(brand, text="LUNAR OBSERVATORY", bg=COLORS["bg"], fg=COLORS["lavender"], font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        self.today_button = self._button(top, "Hoje  ↗", self.go_today, accent=True); self.today_button.pack(side="right", pady=23)
        tk.Label(top, text="Uma janela tranquila para o céu da noite.", bg=COLORS["bg"], fg=COLORS["muted"], font=("TkDefaultFont", 10)).pack(side="right", padx=20)

        main = tk.Frame(self.root, bg=COLORS["bg"]); main.pack(fill="both", expand=True, padx=28, pady=(7, 22))
        hero_row = tk.Frame(main, bg=COLORS["bg"]); hero_row.pack(fill="x")
        self.hero = tk.Frame(hero_row, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightthickness=1, height=255); self.hero.pack(side="left", fill="both", expand=True, padx=(0, 12)); self.hero.pack_propagate(False)
        self.events = tk.Frame(hero_row, bg=COLORS["panel"], width=320, highlightbackground=COLORS["line"], highlightthickness=1, height=255); self.events.pack(side="left", fill="y"); self.events.pack_propagate(False)

        lower = tk.Frame(main, bg=COLORS["bg"]); lower.pack(fill="both", expand=True, pady=(14, 0))
        self.calendar = tk.Frame(lower, bg=COLORS["panel"], highlightbackground=COLORS["line"], highlightthickness=1); self.calendar.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.journal = tk.Frame(lower, bg=COLORS["panel"], width=360, highlightbackground=COLORS["line"], highlightthickness=1); self.journal.pack(side="left", fill="y"); self.journal.pack_propagate(False)

        footer = tk.Frame(self.root, bg=COLORS["bg"], height=28); footer.pack(fill="x", side="bottom", padx=30); footer.pack_propagate(False)
        tk.Label(footer, text="☾  Cálculo lunar aproximado · ciclo sinódico médio de 29,53 dias", bg=COLORS["bg"], fg=COLORS["muted"], font=("TkDefaultFont", 8)).pack(side="left")
        tk.Label(footer, text="Seus registros ficam neste dispositivo.", bg=COLORS["bg"], fg=COLORS["muted"], font=("TkDefaultFont", 8)).pack(side="right")

    def _button(self, parent, text, command, accent=False):
        return tk.Button(parent, text=text, command=command, bg=COLORS["lavender"] if accent else COLORS["panel2"], fg="#191827" if accent else COLORS["ink"], activebackground="#d8ccff" if accent else "#2b3248", activeforeground=COLORS["ink"], relief="flat", bd=0, padx=14, pady=9, font=("TkDefaultFont", 9, "bold" if accent else "normal"), cursor="hand2")

    def _render_hero(self):
        for w in self.hero.winfo_children(): w.destroy()
        p = phase_fraction(datetime.combine(self.selected_date, datetime.min.time(), timezone.utc) + timedelta(hours=12))
        age = lunar_age(datetime.combine(self.selected_date, datetime.min.time(), timezone.utc) + timedelta(hours=12))
        illum = illumination(p)
        art = tk.Canvas(self.hero, width=235, height=220, bg=COLORS["panel"], highlightthickness=0); art.pack(side="left", padx=(20, 0), pady=14)
        # Star specks lend atmosphere without compromising contrast.
        for x,y,size in [(22,30,2),(187,34,2),(53,172,2),(205,147,1),(161,198,2),(34,126,1)]: art.create_oval(x-size,y-size,x+size,y+size,fill="#777d9b",outline="")
        draw_moon(art, 116, 104, 72, p, outline="#c4c0b3")
        content = tk.Frame(self.hero, bg=COLORS["panel"]); content.pack(side="left", fill="both", expand=True, padx=20, pady=29)
        day_label=f"{self.selected_date.day:02d} {MONTHS_ABBR_PT[self.selected_date.month-1]} {self.selected_date.year}".upper()
        tk.Label(content, text="FASE DA LUA  ·  " + day_label, bg=COLORS["panel"], fg=COLORS["lavender"], font=("TkDefaultFont", 8, "bold")).pack(anchor="w")
        tk.Label(content, text=phase_name(p), bg=COLORS["panel"], fg=COLORS["ink"], font=("TkDefaultFont", 25, "bold")).pack(anchor="w", pady=(12, 2))
        waxing = p < 0.5
        tk.Label(content, text=("A luz está crescendo" if waxing else "A luz está diminuindo") + " no céu.", bg=COLORS["panel"], fg=COLORS["muted"], font=("TkDefaultFont", 10)).pack(anchor="w")
        stats = tk.Frame(content, bg=COLORS["panel"]); stats.pack(anchor="w", pady=(23, 0))
        for label,value in [("ILUMINAÇÃO",f"{illum*100:.0f}%"),("IDADE LUNAR",f"{age:.1f} dias")]:
            box=tk.Frame(stats,bg=COLORS["panel2"],padx=15,pady=10);box.pack(side="left",padx=(0,9))
            tk.Label(box,text=label,bg=COLORS["panel2"],fg=COLORS["muted"],font=("TkDefaultFont",7,"bold")).pack(anchor="w")
            tk.Label(box,text=value,bg=COLORS["panel2"],fg=COLORS["ink"],font=("TkDefaultFont",14,"bold")).pack(anchor="w",pady=(3,0))

    def _render_events(self):
        for w in self.events.winfo_children(): w.destroy()
        tk.Label(self.events,text="PRÓXIMOS MARCOS",bg=COLORS["panel"],fg=COLORS["lavender"],font=("TkDefaultFont",8,"bold")).pack(anchor="w",padx=20,pady=(20,12))
        moment=datetime.combine(self.selected_date,datetime.min.time(),timezone.utc)+timedelta(hours=12)
        for when,name in next_lunar_events(moment,2):
            row=tk.Frame(self.events,bg=COLORS["panel2"],padx=12,pady=10);row.pack(fill="x",padx=17,pady=5)
            icon=tk.Canvas(row,width=32,height=32,bg=COLORS["panel2"],highlightthickness=0);icon.pack(side="left",padx=(0,10))
            phase=0.5 if name=="Lua Cheia" else 0 if name=="Lua Nova" else 0.25 if name=="Quarto Crescente" else 0.75
            draw_moon(icon,16,16,12,phase,lit=COLORS["gold"],shadow="#41465a")
            info=tk.Frame(row,bg=COLORS["panel2"]);info.pack(side="left",fill="x",expand=True)
            tk.Label(info,text=name,bg=COLORS["panel2"],fg=COLORS["ink"],font=("TkDefaultFont",9,"bold")).pack(anchor="w")
            tk.Label(info,text=f"{when.day:02d} {MONTHS_ABBR_PT[when.month-1]} · {when:%H:%M} UTC",bg=COLORS["panel2"],fg=COLORS["muted"],font=("TkDefaultFont",8)).pack(anchor="w",pady=(3,0))
        tk.Label(self.events,text="Estimativa baseada no ciclo lunar médio.",bg=COLORS["panel"],fg=COLORS["muted"],font=("TkDefaultFont",8),wraplength=260).pack(anchor="w",padx=20,pady=(9,0))

    def _render_calendar(self):
        for w in self.calendar.winfo_children(): w.destroy()
        header=tk.Frame(self.calendar,bg=COLORS["panel"]);header.pack(fill="x",padx=17,pady=(15,10))
        self._button(header,"‹",lambda:self.shift_month(-1)).pack(side="left")
        title=tk.Label(header,text=f"{MONTHS_PT[self.calendar_month-1].capitalize()} {self.calendar_year}",bg=COLORS["panel"],fg=COLORS["ink"],font=("TkDefaultFont",13,"bold"));title.pack(side="left",expand=True)
        self._button(header,"›",lambda:self.shift_month(1)).pack(side="right")
        grid=tk.Frame(self.calendar,bg=COLORS["panel"]);grid.pack(fill="both",expand=True,padx=14,pady=(0,10))
        for col,dayname in enumerate(["SEG","TER","QUA","QUI","SEX","SÁB","DOM"]):
            tk.Label(grid,text=dayname,bg=COLORS["panel"],fg=COLORS["muted"],font=("TkDefaultFont",7,"bold")).grid(row=0,column=col,sticky="nsew",pady=(0,6))
            grid.grid_columnconfigure(col,weight=1)
        first=date(self.calendar_year,self.calendar_month,1);start=first.weekday()
        next_month=date(self.calendar_year+(self.calendar_month==12),self.calendar_month%12+1,1)
        days=(next_month-first).days
        for day in range(1,days+1):
            d=date(self.calendar_year,self.calendar_month,day);row=1+(start+day-1)//7;col=(start+day-1)%7
            selected=d==self.selected_date;today=d==date.today()
            bg="#34304b" if selected else COLORS["panel2"] if today else COLORS["panel"]
            cell=tk.Frame(grid,bg=bg,highlightbackground=COLORS["lavender"] if selected else COLORS["line"] if today else COLORS["panel"],highlightthickness=1,padx=3,pady=2,cursor="hand2")
            cell.grid(row=row,column=col,sticky="nsew",padx=3,pady=3,ipady=1)
            tk.Label(cell,text=str(day),bg=bg,fg=COLORS["ink"] if selected or today else COLORS["muted"],font=("TkDefaultFont",8,"bold" if selected or today else "normal")).pack(anchor="w")
            mini=tk.Canvas(cell,width=25,height=24,bg=bg,highlightthickness=0);mini.pack(anchor="center")
            p=phase_fraction(datetime(d.year,d.month,d.day,12,tzinfo=timezone.utc));draw_moon(mini,12,11,8,p,lit=COLORS["moon"],shadow="#444a61")
            for widget in (cell,*cell.winfo_children()): widget.bind("<Button-1>",lambda _e,day=d:self.select_date(day))
            grid.grid_rowconfigure(row,weight=1)
        tk.Label(self.calendar,text="● hoje     ◉ data selecionada     Fase calculada para o meio-dia UTC",bg=COLORS["panel"],fg=COLORS["muted"],font=("TkDefaultFont",7)).pack(anchor="w",padx=20,pady=(0,12))

    def _render_journal(self):
        for w in self.journal.winfo_children(): w.destroy()
        head=tk.Frame(self.journal,bg=COLORS["panel"]);head.pack(fill="x",padx=17,pady=(16,10))
        tk.Label(head,text="CADERNO DE OBSERVAÇÃO",bg=COLORS["panel"],fg=COLORS["lavender"],font=("TkDefaultFont",8,"bold")).pack(side="left")
        self._button(head,"＋ Nota",self.add_observation,accent=True).pack(side="right")
        tk.Label(self.journal,text="Guarde um detalhe que não quer esquecer.",bg=COLORS["panel"],fg=COLORS["muted"],font=("TkDefaultFont",8),wraplength=320).pack(anchor="w",padx=18,pady=(0,8))
        listbox=tk.Frame(self.journal,bg=COLORS["panel"]);listbox.pack(fill="both",expand=True,padx=14,pady=(0,12))
        with sqlite3.connect(self.db_path) as db:
            notes=db.execute("SELECT id, observed_on, note, conditions FROM observations ORDER BY observed_on DESC, id DESC LIMIT 6").fetchall()
        if not notes:
            empty=tk.Frame(listbox,bg=COLORS["panel2"],padx=14,pady=18);empty.pack(fill="x",pady=5)
            tk.Label(empty,text="☾",bg=COLORS["panel2"],fg=COLORS["lavender"],font=("TkDefaultFont",24)).pack(anchor="w")
            tk.Label(empty,text="Seu caderno começa com a próxima noite clara.",bg=COLORS["panel2"],fg=COLORS["muted"],font=("TkDefaultFont",9),wraplength=270,justify="left").pack(anchor="w",pady=(4,0))
        for note_id,day,text,conditions in notes:
            card=tk.Frame(listbox,bg=COLORS["panel2"],padx=12,pady=9);card.pack(fill="x",pady=4)
            line=tk.Frame(card,bg=COLORS["panel2"]);line.pack(fill="x")
            try:
                parsed=datetime.strptime(day,"%Y-%m-%d");pretty=f"{parsed.day:02d} {MONTHS_ABBR_PT[parsed.month-1]} {parsed.year}"
            except ValueError: pretty=day
            tk.Label(line,text=pretty,bg=COLORS["panel2"],fg=COLORS["gold"],font=("TkDefaultFont",8,"bold")).pack(side="left")
            tk.Label(line,text=conditions,bg=COLORS["panel2"],fg=COLORS["muted"],font=("TkDefaultFont",7)).pack(side="right")
            tk.Label(card,text=text,bg=COLORS["panel2"],fg=COLORS["ink"],font=("TkDefaultFont",9),wraplength=300,justify="left").pack(anchor="w",pady=(6,0))
            card.bind("<Double-Button-1>",lambda _e,nid=note_id:self.delete_observation(nid))

    def render(self):
        self._render_hero();self._render_events();self._render_calendar();self._render_journal()

    def select_date(self, day: date):
        self.selected_date=day;self.calendar_year=day.year;self.calendar_month=day.month;self.render()
    def shift_month(self, delta: int):
        month=self.calendar_month+delta;year=self.calendar_year
        if month<1: month=12;year-=1
        if month>12: month=1;year+=1
        self.calendar_year=year;self.calendar_month=month
        import calendar
        self.selected_date=date(year,month,min(self.selected_date.day,calendar.monthrange(year,month)[1]))
        self.render()
    def go_today(self): self.select_date(date.today())

    def add_observation(self):
        note=simpledialog.askstring("Nova observação lunar",f"O que você observou em {self.selected_date.strftime('%d/%m/%Y')}?",parent=self.root)
        if not note or not note.strip(): return
        conditions=simpledialog.askstring("Condições do céu", "Como estava o céu? (ex.: limpo, parcialmente nublado)", initialvalue="Limpo",parent=self.root)
        with sqlite3.connect(self.db_path) as db:
            db.execute("INSERT INTO observations (observed_on,note,conditions) VALUES (?,?,?)",(self.selected_date.isoformat(),note.strip(),(conditions or "Não informado").strip()))
        self._render_journal()

    def delete_observation(self, note_id: int):
        if not messagebox.askyesno("Remover registro?","Esta anotação será removida do caderno local.",parent=self.root):return
        with sqlite3.connect(self.db_path) as db: db.execute("DELETE FROM observations WHERE id=?",(note_id,))
        self._render_journal()


def main():
    root=tk.Tk();MoonyApp(root);root.mainloop()


if __name__ == "__main__": main()
