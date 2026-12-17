"""Interfaz gráfica (tkinter): añade asignaturas y genera el horario."""
import contextlib
import copy
import io
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import export
import loader
from benchmark import run_benchmark
from models import Instance
from solver import solve

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "mis_datos.json"
COLORS = ["#cfe3ff", "#d6f5d6", "#ffe3c2", "#f3d4f7", "#fff3b0", "#c9f1ef", "#ffd1d1", "#e0dcff"]
BG, DARK, BLUE = "#f4f6fb", "#1f2a44", "#3b63e6"
FONT = "Segoe UI"


def empty():
    return Instance("Mi horario", ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"],
                    [f"{h:02d}:00" for h in range(9, 15)], {}, {}, {}, [], 2)


def add_subject(inst, name, teacher, group, hours, lab=False):
    """Añade una asignatura y crea el profesor, el grupo y las aulas que falten."""
    inst.teachers.setdefault(teacher, {"id": teacher, "nombre": teacher, "no_disponible": []})
    inst.groups.setdefault(group, {"id": group, "nombre": group, "alumnos": 30})
    kind = "laboratorio" if lab else "teoria"
    size = inst.groups[group]["alumnos"]
    n = 1
    while sum(r["tipo"] == kind and r["capacidad"] >= size for r in inst.rooms.values()) < len(inst.groups):
        room = f"{'Lab' if lab else 'Aula'} {n}"
        inst.rooms.setdefault(room, {"id": room, "nombre": room, "capacidad": max(60, size), "tipo": kind})
        n += 1
    inst.subjects.append({"id": f"{name} · {group}", "nombre": name, "grupo": group, "profesor": teacher,
                          "horas": hours, "tipo_aula": kind})


def example():
    inst = empty()
    for row in (("Matemáticas", "Ana", "Grupo A", 4), ("Física", "Luis", "Grupo A", 3),
                ("Programación", "Marta", "Grupo A", 4), ("Inglés", "John", "Grupo A", 2),
                ("Estadística", "Ana", "Grupo A", 3)):
        add_subject(inst, *row)
    return inst


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Mi horario")
        self.geometry("1150x680")
        self.minsize(900, 560)
        self.configure(bg=BG)
        self.schedule = None
        self.style()
        try:
            self.inst = loader.load(DATA) if DATA.exists() else example()
        except (loader.LoadError, OSError):
            DATA.replace(DATA.with_suffix(".bak"))
            self.inst = example()

        menu = tk.Menu(self)
        files = tk.Menu(menu, tearoff=False)
        files.add_command(label="Abrir JSON…", command=lambda: self.open(filedialog.askopenfilename(filetypes=[("JSON", "*.json")])))
        files.add_command(label="Abrir carpeta CSV…", command=lambda: self.open(filedialog.askdirectory()))
        files.add_command(label="Exportar a CSV…", command=lambda: self.export(export.to_csv, ".csv"))
        files.add_command(label="Exportar a HTML…", command=lambda: self.export(export.to_html, ".html"))
        files.add_command(label="Benchmark", command=self.benchmark)
        menu.add_cascade(label="Archivo", menu=files)
        self.config(menu=menu)

        tk.Label(self, text="  Generador de horarios  ·  cada clase dura 1 hora", bg=DARK, fg="white",
                 font=(FONT, 16, "bold"), anchor="w", pady=14).pack(fill="x")
        body = ttk.Frame(self, padding=12)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 12))
        self.vars = {}
        for i, label in enumerate(("Asignatura", "Profesor", "Grupo")):
            ttk.Label(left, text=label).grid(row=i, column=0, sticky="w", pady=2)
            self.vars[label] = tk.StringVar(value="Grupo A" if label == "Grupo" else "")
            ttk.Entry(left, textvariable=self.vars[label], width=24).grid(row=i, column=1, sticky="ew")
        self.hours = tk.StringVar(value="3")
        self.lab = tk.BooleanVar()
        ttk.Label(left, text="Horas/semana").grid(row=3, column=0, sticky="w")
        ttk.Spinbox(left, textvariable=self.hours, from_=1, to=20, width=6).grid(row=3, column=1, sticky="w", pady=2)
        ttk.Checkbutton(left, text="Necesita laboratorio", variable=self.lab).grid(row=4, column=1, sticky="w")
        ttk.Button(left, text="＋ Añadir asignatura", command=self.add).grid(row=5, column=0, columnspan=2, sticky="ew", pady=6)

        self.list = ttk.Treeview(left, columns=("a", "g", "h"), show="headings", height=10, selectmode="browse")
        for col, text, width in (("a", "Asignatura", 150), ("g", "Grupo", 90), ("h", "Horas", 50)):
            self.list.heading(col, text=text)
            self.list.column(col, width=width)
        self.list.grid(row=6, column=0, columnspan=2, sticky="nsew")
        left.rowconfigure(6, weight=1)
        ttk.Button(left, text="Quitar seleccionada", command=self.remove).grid(row=7, column=0, sticky="ew", pady=4)
        ttk.Button(left, text="Vaciar todo", command=self.clear).grid(row=7, column=1, sticky="ew", pady=4)
        ttk.Label(left, text="Horas de clase al día").grid(row=8, column=0, sticky="w")
        self.per_day = tk.StringVar(value=str(len(self.inst.hours)))
        ttk.Spinbox(left, textvariable=self.per_day, from_=1, to=12, width=6).grid(row=8, column=1, sticky="w")
        self.go = ttk.Button(left, text="GENERAR HORARIO", style="Go.TButton", command=self.generate)
        self.go.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        top = ttk.Frame(right)
        top.pack(fill="x")
        ttk.Label(top, text="Ver por").pack(side="left")
        self.view = tk.StringVar(value="grupo")
        self.item = tk.StringVar()
        views = ttk.Combobox(top, textvariable=self.view, values=export.VIEWS, state="readonly", width=10)
        views.pack(side="left", padx=6)
        views.bind("<<ComboboxSelected>>", lambda e: self.refresh_items())
        self.items = ttk.Combobox(top, textvariable=self.item, state="readonly", width=24)
        self.items.pack(side="left")
        self.items.bind("<<ComboboxSelected>>", lambda e: self.draw())
        self.canvas = tk.Canvas(right, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, pady=8)
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.status = ttk.Label(right, wraplength=700)
        self.status.pack(fill="x")

        self.refresh_list()
        self.after(100, self.generate)

    def style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=DARK, font=(FONT, 10))
        s.configure("TButton", padding=6)
        s.configure("Go.TButton", background=BLUE, foreground="white", font=(FONT, 12, "bold"), padding=10)
        s.map("Go.TButton", background=[("disabled", "#9aa8d6"), ("active", "#2a4bc0")])
        s.configure("Treeview", rowheight=26, background="white", fieldbackground="white")

    def refresh_list(self):
        self.list.delete(*self.list.get_children())
        for i, s in enumerate(self.inst.subjects):
            self.list.insert("", "end", iid=str(i), values=(s["nombre"] if "nombre" in s else s["id"], s["grupo"], s["horas"]))

    def changed(self):
        """Guarda los datos y descarta el horario anterior."""
        inst = self.inst
        inst.groups = {k: v for k, v in inst.groups.items() if any(s["grupo"] == k for s in inst.subjects)}
        inst.teachers = {k: v for k, v in inst.teachers.items() if any(s["profesor"] == k for s in inst.subjects)}
        self.schedule = None
        self.refresh_list()
        self.items["values"] = []
        self.item.set("")
        self.draw()
        try:
            loader.save_json(inst, DATA)
            self.status["text"] = "Cambios guardados. Pulsa GENERAR HORARIO."
        except OSError as e:
            self.status["text"] = f"No se pudieron guardar los datos: {e}"

    def add(self):
        name, teacher, group = (self.vars[k].get().strip() for k in ("Asignatura", "Profesor", "Grupo"))
        hours = self.hours.get().strip()
        if not (name and teacher and group and hours.isdecimal() and 1 <= int(hours) <= 20):
            return messagebox.showwarning("Faltan datos", "Rellena asignatura, profesor, grupo y horas (1 a 20).")
        if any(s["id"] == f"{name} · {group}" for s in self.inst.subjects):
            return messagebox.showwarning("Repetida", "Esa asignatura ya está en el grupo. Quítala para cambiarla.")
        add_subject(self.inst, name, teacher, group, int(hours), self.lab.get())
        self.vars["Asignatura"].set("")
        self.changed()

    def remove(self):
        if self.list.selection():
            del self.inst.subjects[int(self.list.selection()[0])]
            self.changed()

    def clear(self):
        if messagebox.askyesno("Vaciar", "¿Borrar todas las asignaturas?"):
            self.inst = empty()
            self.per_day.set("6")
            self.changed()

    def open(self, path):
        if not path:
            return
        try:
            self.inst = loader.load(path)
        except (loader.LoadError, OSError) as e:
            return messagebox.showerror("No se pudo abrir", str(e))
        self.per_day.set(str(len(self.inst.hours)))
        self.changed()
        self.generate()

    def background(self, message, work, done):
        result = {}

        def target():
            try:
                result["value"] = work()
            except Exception as e:
                result["error"] = e

        def check():
            if thread.is_alive():
                return self.after(100, check)
            self.go.state(["!disabled"])
            if "error" in result:
                self.status["text"] = f"Error: {result['error']}"
            else:
                done(result["value"])

        self.go.state(["disabled"])
        self.status["text"] = message
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        check()

    def generate(self):
        if self.go.instate(["disabled"]):
            return
        if not self.inst.subjects:
            self.status["text"] = "Añade al menos una asignatura."
            return
        n = self.per_day.get()
        if not (n.isdecimal() and 1 <= int(n) <= 12):
            return messagebox.showwarning("Horas al día", "Escribe un número de 1 a 12.")
        if int(n) != len(self.inst.hours):
            self.inst.hours = [f"{9 + i:02d}:00" for i in range(int(n))]
            self.changed()
        inst = copy.deepcopy(self.inst)
        self.schedule = None
        self.draw()

        def done(result):
            if inst != self.inst:
                self.status["text"] = "Has cambiado los datos. Vuelve a generar."
                return
            self.schedule = result
            if result.complete:
                self.status["text"] = f"✔ Horario generado sin conflictos. Huecos: {result.gaps}."
            else:
                self.status["text"] = "✖ No se ha generado: " + ("; ".join(result.issues[:4]) or result.status)
            self.refresh_items()

        self.background("Generando…", lambda: solve(inst, optimize=True), done)

    def refresh_items(self):
        if not self.schedule:
            return
        i = self.schedule.instance
        data = {"grupo": i.groups, "profesor": i.teachers, "aula": i.rooms}[self.view.get()]
        self.keys = list(data)
        self.items["values"] = [data[k].get("nombre", k) for k in self.keys]
        if self.keys:
            self.items.current(0)
        self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        sch = self.schedule
        if not (sch and sch.complete and self.items.current() >= 0):
            c.create_text(w / 2, h / 2, text="Aquí aparecerá tu horario", fill="#8a93a8", font=(FONT, 14))
            return
        inst, view = sch.instance, self.view.get()
        key, H = self.keys[self.items.current()], len(inst.hours)
        left, head = 60, 34
        cw, ch = (w - left) / len(inst.days), (h - head) / H
        for d, day in enumerate(inst.days):
            c.create_rectangle(left + d * cw, 0, left + (d + 1) * cw, head, fill=DARK, outline="white")
            c.create_text(left + (d + .5) * cw, head / 2, text=day, fill="white", font=(FONT, 10, "bold"))
        for j, hour in enumerate(inst.hours):
            c.create_text(left / 2, head + (j + .5) * ch, text=hour, fill=DARK)
            for d in range(len(inst.days)):
                c.create_rectangle(left + d * cw, head + j * ch, left + (d + 1) * cw, head + (j + 1) * ch, outline="#e3e7f0")
        names = [s["id"] for s in inst.subjects]
        for t, s, room in sch.entries:
            if {"grupo": s["grupo"], "profesor": s["profesor"], "aula": room}[view] != key:
                continue
            x, y = left + (t // H) * cw, head + (t % H) * ch
            c.create_rectangle(x + 3, y + 2, x + cw - 3, y + ch - 2, width=0, fill=COLORS[names.index(s["id"]) % len(COLORS)])
            extra = s["grupo"] if view != "grupo" else s["profesor"]
            text = f"{s.get('nombre', s['id'])}\n{extra} · {room}" if ch >= 40 else s.get("nombre", s["id"])
            c.create_text(x + cw / 2, y + ch / 2, text=text, width=cw - 10, justify="center", fill=DARK, font=(FONT, 9))

    def export(self, function, ext):
        if not (self.schedule and self.schedule.complete):
            return messagebox.showinfo("Sin horario", "Primero genera un horario.")
        path = filedialog.asksaveasfilename(defaultextension=ext, initialfile="horario" + ext)
        if path:
            try:
                function(self.schedule, path)
                self.status["text"] = f"Guardado en {path}"
            except OSError as e:
                messagebox.showerror("No se pudo guardar", str(e))

    def benchmark(self):
        def work():
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                run_benchmark(quick=True)
            return out.getvalue()

        if not self.go.instate(["disabled"]):
            self.background("Ejecutando el benchmark…", work, lambda t: messagebox.showinfo("Benchmark", t))


def run():
    App().mainloop()
