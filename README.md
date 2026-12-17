# Generador de horarios académicos

Versión con todos los archivos en una sola carpeta. Requiere Python 3.10 o superior y no necesita instalar nada.

Para abrir la interfaz basta con ejecutar `main.py` (botón ▶ o `python main.py`). La consola sigue disponible:

```
python main.py demo
python main.py resolver ejemplo_pequeno.json --optimizar --ver todo --html salida/horario.html
python main.py generar --grupos 6 --semilla 3 --salida mia.json
python main.py benchmark --rapido
python -m unittest -v
```

En Windows se puede usar `py` en lugar de `python`.

## Archivos
- `main.py`: línea de comandos.
- `models.py`, `loader.py`: datos, JSON y CSV.
- `solver.py`: prevalidación, grafo de conflictos, backtracking con poda, ramificación y poda y comprobador.
- `rooms.py`: comprobación voraz de aulas y algoritmo húngaro.
- `generator.py`, `export.py`, `benchmark.py`, `test_horarios.py`.
- `gui.py`: interfaz gráfica.
