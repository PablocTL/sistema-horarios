"""Compara los tres modos sobre instancias aleatorias."""
from pathlib import Path

from generator import generate
from solver import MODES, solve


def run_benchmark(quick=False, save=None):
    lines = ["| ρ | modo | resueltas | nodos (media) | s (media) |", "|---|---|---|---|---|"]
    print("\n".join(lines))
    n = 3 if quick else 10
    for rho in (0.5, 0.7, 0.85):
        for mode in MODES:
            res = [solve(generate(occupancy=rho, seed=s), mode=mode, max_nodes=20_000, time_limit=5)
                   for s in range(n)]
            lines.append(f"| {rho} | {mode} | {sum(r.complete for r in res)}/{n} | "
                         f"{sum(r.nodes for r in res) / n:.0f} | {sum(r.seconds for r in res) / n:.3f} |")
            print(lines[-1])
    if save:
        Path(save).parent.mkdir(parents=True, exist_ok=True)
        Path(save).write_text("\n".join(lines), encoding="utf-8")
