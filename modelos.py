from dataclasses import dataclass
from typing import Optional

Franja = tuple[int, int]  # (día, sesión)

@dataclass
class Profesor:
    id: str
    nombre: str
    asignaturas_que_puede_impartir: set[str]
    disponibilidad: Optional[set[Franja]] = None

    def esta_disponible(self, dia: int, sesion: int) -> bool:
        return self.disponibilidad is None or (dia, sesion) in self.disponibilidad

@dataclass
class Asignatura:
    id: str
    nombre: str
    grupo_id: str
    sesiones_semanales: int
    tipo_aula_necesaria: str = "normal"

    def __post_init__(self):
        if self.sesiones_semanales < 0:
            raise ValueError("Las sesiones semanales no pueden ser negativas.")

@dataclass
class Grupo:
    id: str
    nombre: str
    nivel: str
    numero_alumnos: int

    def __post_init__(self):
        if self.numero_alumnos <= 0:
            raise ValueError("El número de alumnos debe ser mayor que cero.")

@dataclass
class Aula:
    id: str
    nombre: str
    capacidad: int
    tipo: str = "normal"
    disponibilidad: Optional[set[Franja]] = None

    def __post_init__(self):
        if self.capacidad <= 0:
            raise ValueError("La capacidad del aula debe ser mayor que cero.")

    def esta_disponible(self, dia: int, sesion: int) -> bool:
        return self.disponibilidad is None or (dia, sesion) in self.disponibilidad

@dataclass
class Asignacion:
    grupo_id: str
    asignatura_id: str
    profesor_id: str
    aula_id: str
    dia: int
    sesion: int

    def __post_init__(self):
        if not 0 <= self.dia <= 4:
            raise ValueError("El día debe estar entre 0 (lunes) y 4 (viernes).")
        if not 0 <= self.sesion <= 5:
            raise ValueError("La sesión debe estar entre 0 y 5.")

    @property
    def franja(self) -> Franja:
        return (self.dia, self.sesion)
