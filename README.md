# Generador de horarios académicos

Práctica de **Estructura de Datos y Algoritmos** (2.º de Ingeniería Matemática).

El programa asigna a cada clase una **franja horaria** y un **aula** de modo que:

- un profesor no da dos clases a la vez;
- un grupo no tiene dos asignaturas a la misma hora;
- un aula no alberga dos clases a la vez;
- el aula tiene **capacidad** suficiente y es del **tipo** que pide la asignatura (teoría o laboratorio);
- se respetan las franjas en que cada profesor **no está disponible**;
- (opcional) una asignatura no supera un máximo de horas el mismo día.

Además, si se le pide, **minimiza los huecos** de los grupos y procura que cada asignatura use siempre la misma aula.

## Restricción algorítmica

La lógica de resolución usa **solo técnicas y estructuras vistas en clase** y la biblioteca estándar de Python:

| Técnica (sesión) | Dónde se usa |
|---|---|
| Backtracking: árbol de decisiones, validación gradual, retroceso (S15) | Asignación de franjas: `solver.py` |
| Ramificación y poda: poda por factibilidad y por cota (S16) | Comprobación anticipada y minimización de huecos: `solver.py` |
| Algoritmos voraces (S7, S16) | Orden de exploración, comprobación de aulas, reparto de profesores en el generador |
| Algoritmo húngaro (S18) | Asignación óptima de aulas en cada franja: `rooms.py` |
| Grafos con lista de adyacencia, O(V+E) (S4, S8, S13) | Grafo de conflictos entre clases: `conflict_graph.py` |
| Tablas hash `dict`/`set` O(1) (S17) y `heapq` (S8, S16) | Ocupación de profesores, grupos y aulas; generador |

No se usan PuLP, OR-Tools, SciPy ni metaheurísticas. La única dependencia externa, `rich`, solo dibuja tablas en la consola y es opcional.

## Instalación

Requiere Python 3.10 o superior.

```powershell
cd horarios-academicos
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

En Linux o macOS: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Uso

```powershell
# Demo: resuelve el ejemplo pequeño, lo muestra y exporta salida/demo.csv y salida/demo.html
.venv\Scripts\python main.py demo

# Resolver una instancia (JSON o carpeta de CSV), optimizando huecos y exportando
.venv\Scripts\python main.py resolver data/ejemplo_pequeno.json --optimizar --ver todo --html salida/horario.html --csv salida/horario.csv

# Otras vistas y filtros
.venv\Scripts\python main.py resolver data/ejemplo_csv --ver profesor --solo P1 P2

# Comparar con el voraz o con el backtracking sin podas
.venv\Scripts\python main.py resolver data/ejemplo_mediano.json --modo voraz
.venv\Scripts\python main.py resolver data/ejemplo_mediano.json --modo simple --max-nodos 50000

# Instancias imposibles
.venv\Scripts\python main.py resolver data/ejemplo_imposible.json             # lo detecta la prevalidación
.venv\Scripts\python main.py resolver data/ejemplo_imposible_busqueda.json    # lo demuestra el backtracking

# Generar instancias aleatorias reproducibles (ρ = ocupación de cada grupo)
.venv\Scripts\python main.py generar --grupos 8 --ocupacion 0.8 --semilla 3 --salida data/mia.json
.venv\Scripts\python main.py generar --grupos 4 --semilla 1 --csv --salida data/mia_csv

# Análisis empírico (tablas de la memoria)
.venv\Scripts\python main.py benchmark --guardar docs/RESULTADOS_BENCHMARK.md
```

Estados posibles del resultado: `FACTIBLE` (horario válido), `ÓPTIMO` (además, mínimo de huecos demostrado), `INFACTIBLE` (demostrado que no existe horario), `SIN SOLUCIÓN` (el voraz se atascó, lo que no demuestra nada) y `LÍMITE ALCANZADO` (se agotó el presupuesto de nodos o de tiempo).

## Formato de los datos

**JSON** (`data/ejemplo_pequeno.json`):

```json
{
  "calendario": {"dias": ["Lunes", "Martes"], "horas": ["09:00", "10:00"]},
  "max_horas_dia_asignatura": 2,
  "profesores": [{"id": "P1", "nombre": "Marta Ortega", "no_disponible": ["Viernes", "13:00", "Lunes 09:00"]}],
  "grupos":     [{"id": "G1", "nombre": "2ºA", "alumnos": 45}],
  "aulas":      [{"id": "A101", "nombre": "Aula 1.01", "capacidad": 60, "tipo": "teoria"}],
  "asignaturas":[{"id": "EDA-A", "nombre": "Estructuras de Datos", "grupo": "G1", "profesor": "P1",
                  "horas": 4, "tipo_aula": "teoria", "max_horas_dia": 2}]
}
```

`no_disponible` admite un día entero (`"Viernes"`), una hora todos los días (`"13:00"`) o una franja concreta (`"Lunes 09:00"`). El tipo de aula es `teoria` o `laboratorio`.

**CSV**: una carpeta con `calendario.csv`, `profesores.csv`, `grupos.csv`, `aulas.csv` y `asignaturas.csv`, con las mismas columnas y las listas separadas por `;` (ver `data/ejemplo_csv/`).

## Estructura del repositorio

```
horarios-academicos/
├── main.py                    # CLI: demo, resolver, generar, benchmark
├── requirements.txt
├── src/horarios/
│   ├── models.py              # Calendario, Profesor, Grupo, Aula, Asignatura, Clase, Horario
│   ├── loader.py              # Carga y guardado en JSON y CSV
│   ├── generator.py           # Generador de instancias con ocupación ρ controlada
│   ├── conflict_graph.py      # Grafo de conflictos (lista de adyacencia)
│   ├── prevalidation.py       # Fase 0: condiciones necesarias (principio del palomar)
│   ├── solver.py              # Fases 1 y 2: backtracking con poda y ramificación y poda
│   ├── rooms.py               # Fase 3: criterio voraz de aulas y algoritmo húngaro
│   ├── validator.py           # Comprobador independiente del resultado
│   ├── export.py              # Consola, CSV y HTML
│   └── benchmark.py           # Experimentos del caso promedio
├── data/                      # Ejemplos: pequeño, mediano, CSV, imposibles
├── tests/                     # unittest (incluye comparación con fuerza bruta)
└── docs/
    ├── DISENO.md              # Modelo matemático y justificación de cada decisión
    ├── MEMORIA.md             # Borrador de la memoria técnica (1-3 páginas)
    ├── DEFENSA.md             # Guion de 5 minutos y preguntas del tribunal
    └── RESULTADOS_BENCHMARK.md
```

## Cómo funciona (resumen)

1. **Fase 0 · Prevalidación.** Condiciones necesarias en tiempo casi lineal (palomar): horas de cada grupo ≤ franjas, horas de cada profesor ≤ su disponibilidad, aula compatible para cada asignatura, tope diario y capacidad de aulas por tamaño. Si falla, explica qué recurso está sobrecargado.
2. **Fase 1 · Franjas por backtracking con poda.** Cada clase es una variable cuyo dominio son las franjas en que su profesor está disponible. Primero se explora la clase más restringida y, para ella, la franja que menos opciones quita a las demás (orden voraz). Al colocar una clase se eliminan de los dominios de las demás las franjas que ya no podrían usar (comprobación anticipada, con el principio del palomar por grupo, profesor y tipo de aula): si alguna se queda sin opciones, se poda. Las horas de una misma asignatura van en franjas crecientes (ruptura de simetría).
3. **Fase 2 · Calidad por ramificación y poda** (`--optimizar`). Recorre el mismo árbol minimizando los huecos de los grupos, con la cota inferior LB = Σ_g max(0, huecos_g − clases pendientes_g).
4. **Fase 3 · Aulas con el algoritmo húngaro.** Con las franjas fijadas, en cada franja se asignan aulas minimizando asientos vacíos + λ·(cambios de aula de la asignatura).
5. **Comprobador independiente.** Vuelve a verificar todas las restricciones del resultado en O(N).

## Validación

```powershell
.venv\Scripts\python -m unittest -v
```

Los tests comparan el solver con una **búsqueda por fuerza bruta** sobre 400 instancias diminutas: el backtracking encuentra horario exactamente cuando existe, y la ramificación y poda alcanza el mínimo exacto de huecos. También comprueban el algoritmo húngaro contra todas las permutaciones (y con la matriz de ejemplo de la sesión 18), el criterio voraz de aulas, la carga de JSON y CSV y que el comprobador detecta conflictos introducidos a propósito.

## Empaquetar en .zip

Desde la carpeta que contiene el proyecto (sin `.venv` ni `salida`):

```powershell
Compress-Archive -Path horarios-academicos\* -DestinationPath horarios-academicos.zip
```
