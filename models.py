"""Datos del problema y del horario."""
from dataclasses import dataclass, field


@dataclass
class Instance:
    name: str
    days: list
    hours: list
    teachers: dict   # id -> {nombre, no_disponible}
    groups: dict     # id -> {nombre, alumnos}
    rooms: dict      # id -> {nombre, capacidad, tipo}
    subjects: list   # {id, nombre, grupo, profesor, horas, tipo_aula, max_horas_dia}
    max_day: int | None = None

    @property
    def n_slots(self):
        return len(self.days) * len(self.hours)

    def available(self, teacher):
        no = set(self.teachers[teacher].get("no_disponible", []))
        return {i * len(self.hours) + j
                for i, d in enumerate(self.days) for j, h in enumerate(self.hours)
                if not {d, h, f"{d} {h}"} & no}

    def cap(self, s):
        return s.get("max_horas_dia") or self.max_day or len(self.hours)

    def summary(self):
        return (f"{self.name}: {len(self.groups)} grupos, {len(self.teachers)} profesores, "
                f"{len(self.rooms)} aulas, {sum(s['horas'] for s in self.subjects)} clases")


@dataclass
class Schedule:
    instance: Instance
    status: str
    entries: list = field(default_factory=list)  # (franja, asignatura, aula)
    issues: list = field(default_factory=list)
    nodes: int = 0
    gaps: int = 0
    seconds: float = 0.0

    @property
    def complete(self):
        return len(self.entries) == sum(s["horas"] for s in self.instance.subjects) > 0
