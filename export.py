"""Salida por consola, CSV y HTML."""
import csv
from html import escape
from pathlib import Path

VIEWS = ("grupo", "profesor", "aula")


def _tables(sch, view, only=None):
    inst = sch.instance
    items = {"grupo": inst.groups, "profesor": inst.teachers, "aula": inst.rooms}[view]
    H = len(inst.hours)
    for key, item in items.items():
        if only and key not in only:
            continue
        cells = {}
        for t, s, r in sch.entries:
            if {"grupo": s["grupo"], "profesor": s["profesor"], "aula": r}[view] == key:
                cells[t] = f"{s['id']} ({s['grupo'] if view == 'aula' else r})"
        rows = [["Hora", *inst.days]] + [[h, *(cells.get(d * H + j, "-") for d in range(len(inst.days)))]
                                         for j, h in enumerate(inst.hours)]
        yield f"{view.title()}: {item.get('nombre', key)}", rows


def print_schedule(sch, view, only=None):
    for title, rows in _tables(sch, view, only):
        widths = [max(map(len, col)) for col in zip(*rows)]
        print(f"\n{title}")
        for row in rows:
            print(" | ".join(c.ljust(w) for c, w in zip(row, widths)))


def print_summary(sch):
    print(f"\nEstado: {sch.status} · nodos: {sch.nodes} · huecos: {sch.gaps} · {sch.seconds:.2f} s")
    for e in sch.issues:
        print(f"  - {e}")


def to_csv(sch, path):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    inst, H = sch.instance, len(sch.instance.hours)
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dia", "hora", "asignatura", "grupo", "profesor", "aula"])
        for t, s, r in sorted(sch.entries, key=lambda e: e[0]):
            w.writerow([inst.days[t // H], inst.hours[t % H], s["id"], s["grupo"], s["profesor"], r])
    return p


def to_html(sch, path, title="Horario"):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    out = [f"<!doctype html><meta charset='utf-8'><title>{escape(title)}</title><style>body{{font-family:sans-serif}}"
           f"table{{border-collapse:collapse}}td{{border:1px solid #999;padding:4px 10px}}</style><h1>{escape(title)}</h1>"]
    for view in VIEWS:
        for name, rows in _tables(sch, view):
            body = "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(f"<h2>{escape(name)}</h2><table>{body}</table>")
    p.write_text("".join(out), encoding="utf-8")
    return p
