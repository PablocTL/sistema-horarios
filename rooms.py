"""Aulas: comprobación voraz y algoritmo húngaro."""


def fits(inst, subjects):
    """¿Caben a la vez? Voraz: la clase más grande toma primero un aula."""
    for kind in {s["tipo_aula"] for s in subjects}:
        need = sorted((inst.groups[s["grupo"]]["alumnos"] for s in subjects if s["tipo_aula"] == kind), reverse=True)
        have = sorted((r["capacidad"] for r in inst.rooms.values() if r["tipo"] == kind), reverse=True)
        if len(need) > len(have) or any(n > c for n, c in zip(need, have)):
            return False
    return True


def hungarian(cost):
    """Asignación de coste mínimo (filas <= columnas). Devuelve la columna de cada fila."""
    n, m = len(cost), len(cost[0])
    u, v, p, way = [0] * (n + 1), [0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minv, used = [float("inf")] * (m + 1), [False] * (m + 1)
        while p[j0]:
            used[j0] = True
            i0, delta = p[j0], float("inf")
            for j in range(1, m + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
        while j0:
            p[j0] = p[way[j0]]
            j0 = way[j0]
    res = [0] * n
    for j in range(1, m + 1):
        if p[j]:
            res[p[j] - 1] = j - 1
    return res


def assign(inst, slots, stability=20):
    """slots: {franja: [asignaturas]} -> [(franja, asignatura, id_aula)]."""
    ids, last, out = list(inst.rooms), {}, []
    for t in sorted(slots):
        def cost(s, r):
            room, size = inst.rooms[r], inst.groups[s["grupo"]]["alumnos"]
            if room["tipo"] != s["tipo_aula"] or room["capacidad"] < size:
                return 10**9
            return room["capacidad"] - size + stability * (last.get(s["id"], r) != r)
        cols = hungarian([[cost(s, r) for r in ids] for s in slots[t]])
        for s, c in zip(slots[t], cols):
            last[s["id"]] = ids[c]
            out.append((t, s, ids[c]))
    return out
