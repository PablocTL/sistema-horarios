"""Prevalidación, backtracking con poda, ramificación y poda y comprobador."""
import sys
import time

import rooms
from models import Schedule

MODES = ("backtracking", "voraz", "simple")


class Status:
    FACTIBLE, OPTIMO, INFACTIBLE = "FACTIBLE", "ÓPTIMO", "INFACTIBLE"
    SIN_SOLUCION, LIMITE = "SIN SOLUCIÓN", "LÍMITE ALCANZADO"


class Limit(Exception):
    pass


def prevalidate(inst):
    errors, load = [], {}
    for s in inst.subjects:
        for key in (("grupo", s["grupo"]), ("profesor", s["profesor"])):
            load[key] = load.get(key, 0) + s["horas"]
        if not rooms.fits(inst, [s]):
            errors.append(f"{s['id']}: no hay aula compatible")
        if s["horas"] > inst.cap(s) * len(inst.days):
            errors.append(f"{s['id']}: supera el tope diario")
    for (kind, key), h in load.items():
        free = inst.n_slots if kind == "grupo" else len(inst.available(key))
        if h > free:
            errors.append(f"{kind} {key}: necesita {h} franjas y tiene {free}")
    return errors


def gaps(inst, slots):
    """Huecos: franjas libres entre la primera y la última clase de cada día."""
    H, days = len(inst.hours), {}
    for t in slots:
        days.setdefault(t // H, []).append(t % H)
    return sum(max(v) - min(v) + 1 - len(v) for v in days.values())


def solve(inst, mode="backtracking", optimize=False, max_nodes=200_000, time_limit=20.0,
          bnb_nodes=30_000, stability=20):
    start = time.time()
    errors = prevalidate(inst)
    if errors:
        return Schedule(inst, Status.INFACTIBLE, issues=errors)
    cls = [s for s in inst.subjects for _ in range(s["horas"])]
    N, H = len(cls), len(inst.hours)
    sys.setrecursionlimit(max(1000, 3 * N + 100))
    # Grafo de conflictos (lista de adyacencia): mismo grupo o profesor
    adj = [[j for j, b in enumerate(cls) if j != i and
            (a["grupo"] == b["grupo"] or a["profesor"] == b["profesor"])] for i, a in enumerate(cls)]
    place, used, nodes = {}, {}, 0
    best, best_gaps = None, float("inf")

    def bound():
        g = {k: [[], 0] for k in inst.groups}
        for i, s in enumerate(cls):
            if i in place:
                g[s["grupo"]][0].append(place[i])
            else:
                g[s["grupo"]][1] += 1
        return sum(max(0, gaps(inst, p) - n) for p, n in g.values())

    def propagate(i, t, dom):
        s, new = cls[i], dict(dom)
        del new[i]
        same_day = sum(1 for j in place if cls[j] is s and place[j] // H == t // H)
        near = set(adj[i])
        for j, d in new.items():
            if j in near:
                d = d - {t}
            if cls[j] is s:  # ruptura de simetría y tope diario
                d = {x for x in d if x > t and (same_day < inst.cap(s) or x // H != t // H)}
            if t in d and not rooms.fits(inst, used[t] + [cls[j]]):
                d = d - {t}
            new[j] = d
        if mode != "simple":
            if not all(new.values()):
                return None
            for key in ("grupo", "profesor"):  # principio del palomar
                seen = {}
                for j, d in new.items():
                    u = seen.setdefault(cls[j][key], [set(), 0])
                    u[0] |= d
                    u[1] += 1
                if any(len(u) < n for u, n in seen.values()):
                    return None
        return new

    def search(dom, limit, optimizing):
        nonlocal nodes, best, best_gaps
        if optimizing and bound() >= best_gaps:
            return False
        if not dom:
            best = dict(place)
            best_gaps = bound()
            return not optimizing or best_gaps == 0
        firsts = {}
        for j in dom:
            firsts.setdefault(cls[j]["id"], j)
        i = min(firsts.values(), key=lambda j: (len(dom[j]), -len(adj[j])))
        order = sorted(dom[i], key=lambda t: (sum(t in dom[j] for j in adj[i] if j in dom), t))
        for t in order:
            nodes += 1
            if nodes > limit or time.time() - start > time_limit:
                raise Limit
            place[i] = t
            used.setdefault(t, []).append(cls[i])
            new = propagate(i, t, dom)
            done = new is not None and search(new, limit, optimizing)
            used[t].pop()
            del place[i]
            if done:
                return True
            if mode == "voraz":
                break
        return False

    dom = {i: {t for t in inst.available(s["profesor"])} for i, s in enumerate(cls)}
    try:
        search(dom, max_nodes, False)
        status = Status.FACTIBLE if best else (Status.SIN_SOLUCION if mode == "voraz" else Status.INFACTIBLE)
    except Limit:
        status = Status.LIMITE
    if best and optimize and mode != "voraz":
        place.clear()
        used.clear()
        first, nodes, start = nodes, 0, time.time()
        try:
            search(dom, bnb_nodes, True)
            status = Status.OPTIMO
        except Limit:
            pass
        nodes += first
    result = Schedule(inst, status, nodes=nodes, seconds=time.time() - start)
    if best:
        slots = {}
        for i, t in best.items():
            slots.setdefault(t, []).append(cls[i])
        result.entries = rooms.assign(inst, slots, stability)
        result.issues = validate(inst, result.entries)
        result.gaps = sum(gaps(inst, [t for t, s, _ in result.entries if s["grupo"] == g]) for g in inst.groups)
    return result


def validate(inst, entries):
    """Comprobador independiente, O(N)."""
    errors, seen, count = [], set(), {}
    for t, s, r in entries:
        for key in (("grupo", t, s["grupo"]), ("profesor", t, s["profesor"]), ("aula", t, r)):
            if key in seen:
                errors.append(f"conflicto de {key[0]} {key[2]}")
            seen.add(key)
        room = inst.rooms[r]
        if room["tipo"] != s["tipo_aula"] or room["capacidad"] < inst.groups[s["grupo"]]["alumnos"]:
            errors.append(f"aula {r} no válida para {s['id']}")
        if t not in inst.available(s["profesor"]):
            errors.append(f"{s['profesor']} no disponible")
        day = (s["id"], t // len(inst.hours))
        count[day] = count.get(day, 0) + 1
        count[s["id"]] = count.get(s["id"], 0) + 1
        if count[day] > inst.cap(s):
            errors.append(f"{s['id']} supera el tope diario")
    errors += [f"{s['id']}: horas incorrectas" for s in inst.subjects if count.get(s["id"], 0) != s["horas"]]
    return errors
