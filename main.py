#!/usr/bin/env python3
"""
main.py — Generador de horarios académicos sin conflictos (línea de comandos).

Ejemplos:
    python main.py demo
    python main.py resolver data/ejemplo_pequeno.json --optimizar --html salida/horario.html
    python main.py resolver data/ejemplo_csv --ver profesor
    python main.py resolver data/ejemplo_mediano.json --modo voraz
    python main.py generar --grupos 6 --ocupacion 0.8 --semilla 7 --salida data/mi_instancia.json
    python main.py benchmark --rapido
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from horarios import export, generator, loader                   # noqa: E402
from horarios.solver import MODES, Status, solve                 # noqa: E402


def _show(schedule, view: str, only: list[str] | None) -> None:
    if schedule.complete and view != "ninguno":
        for v in (export.VIEWS if view == "todo" else (view,)):
            export.print_schedule(schedule, v, only)
    export.print_summary(schedule)


def cmd_resolver(args: argparse.Namespace) -> int:
    inst = loader.load(args.ruta)
    print(inst.summary())
    schedule = solve(inst, mode=args.modo, optimize=args.optimizar, max_nodes=args.max_nodos,
                     time_limit=args.tiempo, bnb_nodes=args.nodos_optimizacion, stability=args.estabilidad)
    _show(schedule, args.ver, args.solo)
    if schedule.complete:
        if args.csv:
            print(f"CSV  → {export.to_csv(schedule, args.csv)}")
        if args.html:
            print(f"HTML → {export.to_html(schedule, args.html, title=f'Horario · {inst.name}')}")
    return 0 if schedule.status in (Status.FACTIBLE, Status.OPTIMO) and not schedule.issues else 1


def cmd_generar(args: argparse.Namespace) -> int:
    inst = generator.generate(n_groups=args.grupos, days=args.dias, hours=args.horas, occupancy=args.ocupacion,
                              unavailability=args.indisponibilidad, lab_share=args.laboratorios,
                              max_per_day=args.max_dia or None, seed=args.semilla)
    out = Path(args.salida)
    if args.csv:
        loader.save_csv_folder(inst, out)
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        loader.save_json(inst, out)
    print(f"{inst.summary()}\nGuardada en {out}")
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    from horarios.benchmark import run_benchmark
    run_benchmark(quick=args.rapido, save=args.guardar)
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    path = ROOT / "data" / "ejemplo_pequeno.json"
    inst = loader.load(path)
    print(f"Demo con {path.name}: {inst.summary()}\n")
    schedule = solve(inst, optimize=True)
    _show(schedule, "grupo", None)
    out = ROOT / "salida"
    print(f"CSV  → {export.to_csv(schedule, out / 'demo.csv')}")
    print(f"HTML → {export.to_html(schedule, out / 'demo.html', title='Horario · ejemplo pequeño')}")
    return 0 if not schedule.issues else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Generador de horarios académicos (backtracking con poda, "
                                            "ramificación y poda y algoritmo húngaro).")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("resolver", help="Resuelve una instancia (.json o carpeta con CSV)")
    r.add_argument("ruta")
    r.add_argument("--modo", choices=list(MODES), default="backtracking",
                   help="backtracking (por defecto), voraz o simple (backtracking sin podas)")
    r.add_argument("--optimizar", action="store_true", help="Fase 2: ramificación y poda para minimizar huecos")
    r.add_argument("--ver", choices=[*export.VIEWS, "todo", "ninguno"], default="grupo")
    r.add_argument("--solo", nargs="*", help="Mostrar solo estos identificadores (p. ej. G1 P3)")
    r.add_argument("--csv", help="Exportar el horario a CSV")
    r.add_argument("--html", help="Exportar el horario a HTML")
    r.add_argument("--max-nodos", type=int, default=200_000)
    r.add_argument("--tiempo", type=float, default=20.0, help="Límite de tiempo de la fase 1 (s)")
    r.add_argument("--nodos-optimizacion", type=int, default=30_000)
    r.add_argument("--estabilidad", type=int, default=20, help="λ del húngaro (penalización por cambiar de aula)")
    r.set_defaults(func=cmd_resolver)

    g = sub.add_parser("generar", help="Genera una instancia aleatoria reproducible")
    g.add_argument("--grupos", type=int, default=4)
    g.add_argument("--dias", type=int, default=5)
    g.add_argument("--horas", type=int, default=6)
    g.add_argument("--ocupacion", type=float, default=0.7, help="ρ: fracción de franjas ocupadas por grupo")
    g.add_argument("--indisponibilidad", type=float, default=0.15)
    g.add_argument("--laboratorios", type=float, default=0.25)
    g.add_argument("--max-dia", type=int, default=2, help="Máx. horas de una asignatura al día (0 = sin tope)")
    g.add_argument("--semilla", type=int, default=0)
    g.add_argument("--salida", required=True, help="Fichero .json (o carpeta, con --csv)")
    g.add_argument("--csv", action="store_true", help="Guardar como carpeta de CSV")
    g.set_defaults(func=cmd_generar)

    b = sub.add_parser("benchmark", help="Análisis empírico (tablas para la memoria)")
    b.add_argument("--rapido", action="store_true")
    b.add_argument("--guardar", help="Guardar las tablas en un fichero Markdown")
    b.set_defaults(func=cmd_benchmark)

    d = sub.add_parser("demo", help="Resuelve el ejemplo pequeño y exporta CSV y HTML a salida/")
    d.set_defaults(func=cmd_demo)
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(errors="replace")             # consolas sin UTF-8
    except (AttributeError, ValueError):
        pass
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (loader.LoadError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
