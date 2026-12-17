"""Instancias aleatorias reproducibles."""
import heapq
import random

from models import Instance


def generate(n_groups=4, days=5, hours=6, occupancy=0.7, unavailability=0.15, lab_share=0.25,
             max_per_day=2, seed=0):
    rng = random.Random(seed)
    names = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"][:days]
    hs = [f"{9 + i:02d}:00" for i in range(hours)]
    n_teachers = n_groups + 2
    teachers = {f"P{i}": {"id": f"P{i}", "nombre": f"Profesor {i}",
                          "no_disponible": [f"{d} {h}" for d in names for h in hs if rng.random() < unavailability]}
                for i in range(1, n_teachers + 1)}
    groups = {f"G{i}": {"id": f"G{i}", "nombre": f"Grupo {i}", "alumnos": rng.randint(20, 50)}
              for i in range(1, n_groups + 1)}
    n_rooms = max(2, round(n_groups * occupancy) + 1)
    rooms = {f"{p}{i}": {"id": f"{p}{i}", "nombre": f"{n} {i}", "capacidad": 60, "tipo": k}
             for p, n, k in (("A", "Aula", "teoria"), ("L", "Lab", "laboratorio")) for i in range(1, n_rooms + 1)}
    heap = [(0, i) for i in teachers]  # voraz: el profesor menos cargado
    heapq.heapify(heap)
    subjects = []
    for g in groups:
        left, k = round(occupancy * days * hours), 1
        while left > 0:
            h = min(left, rng.randint(2, 4))
            load, t = heapq.heappop(heap)
            heapq.heappush(heap, (load + h, t))
            subjects.append({"id": f"{g}-S{k}", "nombre": f"Asignatura {k}", "grupo": g, "profesor": t, "horas": h,
                             "tipo_aula": "laboratorio" if rng.random() < lab_share else "teoria"})
            left, k = left - h, k + 1
    return Instance(f"aleatoria_{seed}", names, hs, teachers, groups, rooms, subjects, max_per_day)
