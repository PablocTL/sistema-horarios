from dataclasses import dataclass
from typing import Optional

Franja = tuple[int, int]  # (día, sesión)

def _validar_franja(dia: int, sesion: int) -> None:
    if type(dia) is not int or type(sesion) is not int:
        raise ValueError("El día y la sesión deben ser enteros.")
    if not 0 <= dia <= 4:
        raise ValueError("El día debe estar entre 0 (lunes) y 4 (viernes).")
    if not 0 <= sesion <= 5:
        raise ValueError("La sesión debe estar entre 0 y 5.")


def _validar_disponibilidad(disponibilidad):
    if disponibilidad is None:
        return
    for franja in disponibilidad:
        if not isinstance(franja, tuple) or len(franja) != 2:
            raise ValueError("Cada franja debe ser un par (día, sesión).")
        _validar_franja(*franja)



@dataclass
class Profesor:
    id: str
    nombre: str
    asignaturas_que_puede_impartir: set[str]
    disponibilidad: Optional[set[Franja]] = None

    def __post_init__(self):
        _validar_disponibilidad(self.disponibilidad)

    def esta_disponible(self, dia: int, sesion: int) -> bool:
        return self.disponibilidad is None or (dia, sesion) in self.disponibilidad


@dataclass
class Asignatura:
    id: str
    nombre: str
    grupo_id: str
    sesiones_semanales: int
    tipo_aula_necesaria: str = "normal"
    max_horas_dia: Optional[int] = None
    profesor_id: Optional[str] = None

    def __post_init__(self):
        if self.max_horas_dia is not None and (
            type(self.max_horas_dia) is not int or self.max_horas_dia < 0
        ):
            raise ValueError("El máximo diario debe ser un entero no negativo.")
        if type(self.sesiones_semanales) is not int or self.sesiones_semanales < 0:
            raise ValueError("Las sesiones semanales deben ser un entero no negativo.")


@dataclass
class Grupo:
    id: str
    nombre: str
    nivel: str
    numero_alumnos: int

    def __post_init__(self):
        if type(self.numero_alumnos) is not int or self.numero_alumnos <= 0:
            raise ValueError("El número de alumnos debe ser un entero positivo.")


@dataclass
class Aula:
    id: str
    nombre: str
    capacidad: int
    tipo: str = "normal"
    disponibilidad: Optional[set[Franja]] = None

    def __post_init__(self):
        _validar_disponibilidad(self.disponibilidad)
        if type(self.capacidad) is not int or self.capacidad <= 0:
            raise ValueError("La capacidad del aula debe ser un entero positivo.")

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
        _validar_franja(self.dia, self.sesion)

    @property
    def franja(self) -> Franja:
        return (self.dia, self.sesion)
