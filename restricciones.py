from collections import Counter


class _Ocupacion:
    def __init__(self):
        self.grupos = set()
        self.profesores = set()
        self.aulas = set()
        self.semana = Counter()
        self.dia = Counter()

    def registrar(self, clase):
        self.grupos.add((clase.grupo_id, clase.franja))
        self.profesores.add((clase.profesor_id, clase.franja))
        self.aulas.add((clase.aula_id, clase.franja))
        clave = (clase.grupo_id, clase.asignatura_id)
        self.semana[clave] += 1
        self.dia[clave, clase.dia] += 1




def es_asignacion_valida(asignacion, horario, profesores, asignaturas, grupos, aulas, max_horas_dia_asignatura=None):
    """Comprueba una clase antes de añadirla al horario parcial."""
    ocupacion = _Ocupacion()
    for clase in horario:
        ocupacion.registrar(clase)
    return _validar(asignacion, ocupacion, profesores, asignaturas, grupos, aulas,
                    max_horas_dia_asignatura)



def _validar(asignacion, ocupacion, profesores, asignaturas, grupos, aulas, limite):
    errores = []

    profesor = profesores.get(asignacion.profesor_id)
    asignatura = asignaturas.get(asignacion.asignatura_id)
    grupo = grupos.get(asignacion.grupo_id)
    aula = aulas.get(asignacion.aula_id)

    if profesor is None:
        errores.append(f"No existe el profesor '{asignacion.profesor_id}'.")
    if asignatura is None:
        errores.append(f"No existe la asignatura '{asignacion.asignatura_id}'.")
    if grupo is None:
        errores.append(f"No existe el grupo '{asignacion.grupo_id}'.")
    if aula is None:
        errores.append(f"No existe el aula '{asignacion.aula_id}'.")
    if errores:
        return False, errores

    if asignatura.grupo_id != grupo.id:
        errores.append("La asignatura no pertenece al grupo indicado.")
    if asignatura.id not in profesor.asignaturas_que_puede_impartir:
        errores.append("El profesor no está cualificado para impartir esa asignatura.")
    if aula.capacidad < grupo.numero_alumnos:
        errores.append("El aula no tiene capacidad suficiente para el grupo.")
    if aula.tipo != asignatura.tipo_aula_necesaria:
        errores.append("El tipo de aula no es adecuado para la asignatura.")
    if not profesor.esta_disponible(asignacion.dia, asignacion.sesion):
        errores.append("El profesor no está disponible en esa franja.")
    if not aula.esta_disponible(asignacion.dia, asignacion.sesion):
        errores.append("El aula no está disponible en esa franja.")

    if asignatura.profesor_id is not None and asignatura.profesor_id != profesor.id:
        errores.append("La asignatura tiene otro profesor asignado.")

    franja = asignacion.franja
    if (grupo.id, franja) in ocupacion.grupos:
        errores.append("El grupo ya tiene una clase en esa franja.")
    if (profesor.id, franja) in ocupacion.profesores:
        errores.append("El profesor ya tiene otra clase en esa franja.")
    if (aula.id, franja) in ocupacion.aulas:
        errores.append("El aula ya está ocupada en esa franja.")

    clave = (grupo.id, asignatura.id)
    if ocupacion.semana[clave] >= asignatura.sesiones_semanales:
        errores.append("Se supera el número de sesiones semanales de la asignatura.")
    # El límite específico tiene prioridad. Cero desactiva el tope.
    if asignatura.max_horas_dia is not None:
        limite = asignatura.max_horas_dia
    if limite and ocupacion.dia[clave, asignacion.dia] >= limite:
        errores.append("Se supera el máximo diario de la asignatura.")

    return len(errores) == 0, errores


def validar_horario(horario, profesores, asignaturas, grupos, aulas, max_horas_dia_asignatura=None):
    """Valida un horario COMPLETO; para horarios parciales usa es_asignacion_valida."""
    errores = []
    ocupacion = _Ocupacion()

    for numero, asignacion in enumerate(horario, start=1):
        valida, motivos = _validar(
            asignacion, ocupacion, profesores, asignaturas, grupos, aulas,
            max_horas_dia_asignatura
        )
        if not valida:
            errores.extend([f"Asignación {numero}: {motivo}" for motivo in motivos])
        ocupacion.registrar(asignacion)

    errores.extend(_errores_semanales(ocupacion.semana, asignaturas))
    return len(errores) == 0, errores


def contar_sesiones(horario, grupo_id, asignatura_id):
    return sum(
        1 for a in horario
        if a.grupo_id == grupo_id and a.asignatura_id == asignatura_id
    )


def comprobar_sesiones_semanales(horario, asignaturas):
    conteo = Counter((a.grupo_id, a.asignatura_id) for a in horario)
    return _errores_semanales(conteo, asignaturas)



def _errores_semanales(conteo, asignaturas):
    errores = []

    for asignatura in asignaturas.values():
        realizadas = conteo[asignatura.grupo_id, asignatura.id]
        esperadas = asignatura.sesiones_semanales
        if realizadas != esperadas:
            errores.append(
                f"La asignatura '{asignatura.nombre}' tiene {realizadas} sesiones; "
                f"debería tener {esperadas}."
            )
    return errores
