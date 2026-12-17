import itertools
import random
import unittest

from loader import from_dict
from rooms import hungarian
from solver import gaps, solve


def tiny(seed):
    r = random.Random(seed)
    return from_dict({"calendario": {"dias": ["L", "M"], "horas": ["1", "2", "3"]},
        "profesores": [{"id": p, "no_disponible": [f"{d} {h}" for d in "LM" for h in "123" if r.random() < .5]} for p in "PQ"],
        "grupos": [{"id": g, "alumnos": 10} for g in "GH"],
        "aulas": [{"id": "A", "capacidad": 20, "tipo": "teoria"}],
        "asignaturas": [{"id": str(i), "grupo": r.choice("GH"), "profesor": r.choice("PQ"), "horas": 1,
                         "tipo_aula": "teoria"} for i in range(4)]}, "t")


class Test(unittest.TestCase):
    def test_fuerza_bruta(self):
        for seed in range(200):
            inst = tiny(seed)
            # Una sola aula: todas las clases van en franjas distintas
            sols = [c for c in itertools.permutations(range(6), 4)
                    if all(t in inst.available(s["profesor"]) for t, s in zip(c, inst.subjects))]
            res = solve(inst, optimize=True)
            self.assertEqual(res.complete, bool(sols), seed)
            if sols:
                best = min(sum(gaps(inst, [t for t, s in zip(c, inst.subjects) if s["grupo"] == g]) for g in "GH")
                           for c in sols)
                self.assertEqual((res.gaps, res.issues), (best, []), seed)

    def test_hungaro(self):
        r = random.Random(1)
        for _ in range(100):
            m = [[r.randint(0, 20) for _ in range(4)] for _ in range(3)]
            best = min(sum(m[i][j] for i, j in enumerate(p)) for p in itertools.permutations(range(4), 3))
            self.assertEqual(sum(m[i][j] for i, j in enumerate(hungarian(m))), best)


if __name__ == "__main__":
    unittest.main()
