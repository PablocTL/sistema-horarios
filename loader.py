"""Carga y guardado en JSON o en una carpeta de CSV."""
import csv
import json
from pathlib import Path

from models import Instance


class LoadError(Exception):
    pass


def from_dict(d, name):
    try:
        inst = Instance(name, d["calendario"]["dias"], d["calendario"]["horas"],
                        {x["id"]: x for x in d["profesores"]}, {x["id"]: x for x in d["grupos"]},
                        {x["id"]: x for x in d["aulas"]}, d["asignaturas"],
                        d.get("max_horas_dia_asignatura"))
        for s in inst.subjects:
            if s["profesor"] not in inst.teachers or s["grupo"] not in inst.groups:
                raise LoadError(f"{s['id']}: profesor o grupo desconocido")
            s["horas"] = int(s["horas"])
        return inst
    except (KeyError, TypeError, ValueError) as e:
        raise LoadError(f"Datos incorrectos o incompletos: {e}")


def load(path):
    p = Path(path)
    try:
        if not p.is_dir():
            return from_dict(json.loads(p.read_text(encoding="utf-8-sig")), p.stem)
        def read(n):
            with open(p / f"{n}.csv", encoding="utf-8-sig", newline="") as f:
                return [{k: v for k, v in r.items() if v} for r in csv.DictReader(f)]
        d = {n: read(n) for n in ("profesores", "grupos", "aulas", "asignaturas")}
        cal = read("calendario")[0]
        d["calendario"] = {k: cal[k].split(";") for k in ("dias", "horas")}
        for t in d["profesores"]:
            t["no_disponible"] = t["no_disponible"].split(";") if "no_disponible" in t else []
        for g in d["grupos"]:
            g["alumnos"] = int(g["alumnos"])
        for a in d["aulas"]:
            a["capacidad"] = int(a["capacidad"])
        for s in d["asignaturas"]:
            if "max_horas_dia" in s:
                s["max_horas_dia"] = int(s["max_horas_dia"])
        if "max_horas_dia_asignatura" in cal:
            d["max_horas_dia_asignatura"] = int(cal["max_horas_dia_asignatura"])
        return from_dict(d, p.name)
    except (json.JSONDecodeError, KeyError, IndexError, ValueError) as e:
        raise LoadError(f"No se pudo leer {p}: {e}")


def to_dict(i):
    return {"calendario": {"dias": i.days, "horas": i.hours}, "max_horas_dia_asignatura": i.max_day,
            "profesores": list(i.teachers.values()), "grupos": list(i.groups.values()),
            "aulas": list(i.rooms.values()), "asignaturas": i.subjects}


def save_json(inst, path):
    Path(path).write_text(json.dumps(to_dict(inst), ensure_ascii=False, indent=2), encoding="utf-8")


def save_csv_folder(inst, path):
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    d = to_dict(inst)
    cal = {"dias": ";".join(inst.days), "horas": ";".join(inst.hours),
           "max_horas_dia_asignatura": inst.max_day or ""}
    tables = {"calendario": [cal], **{n: d[n] for n in ("profesores", "grupos", "aulas", "asignaturas")}}
    for name, rows in tables.items():
        keys = list(dict.fromkeys(k for r in rows for k in r))
        with open(p / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows({k: ";".join(v) if isinstance(v, list) else v for k, v in r.items()} for r in rows)
