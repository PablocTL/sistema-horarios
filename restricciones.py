from collections import Counter

def es_asignacion_valida(asignacion, horario, profesores, asignaturas, grupos, aulas):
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

    for existente in horario:
        if existente.franja == asignacion.franja:
            if existente.grupo_id == asignacion.grupo_id:
                errores.append("El grupo ya tiene una clase en esa franja.")
            if existente.profesor_id == asignacion.profesor_id:
                errores.append("El profesor ya tiene otra clase en esa franja.")
            if existente.aula_id == asignacion.aula_id:
                errores.append("El aula ya está ocupada en esa franja.")

    return len(errores) == 0, errores

def validar_horario(horario, profesores, asignaturas, grupos, aulas):
    """Valida un horario COMPLETO; para horarios parciales usa es_asignacion_valida."""
    errores = []
    horario_parcial = []

    for numero, asignacion in enumerate(horario, start=1):
        valida, motivos = es_asignacion_valida(
            asignacion, horario_parcial, profesores, asignaturas, grupos, aulas
        )
        if not valida:
            errores.extend([f"Asignación {numero}: {motivo}" for motivo in motivos])
        horario_parcial.append(asignacion)

    errores.extend(comprobar_sesiones_semanales(horario, asignaturas))
    return len(errores) == 0, errores

def contar_sesiones(horario, grupo_id, asignatura_id):
    return sum(
        1 for a in horario
        if a.grupo_id == grupo_id and a.asignatura_id == asignatura_id
    )

def comprobar_sesiones_semanales(horario, asignaturas):
    errores = []
    conteo = Counter(a.asignatura_id for a in horario)

    for asignatura in asignaturas.values():
        realizadas = conteo[asignatura.id]
        esperadas = asignatura.sesiones_semanales
        if realizadas != esperadas:
            errores.append(
                f"La asignatura '{asignatura.nombre}' tiene {realizadas} sesiones; "
                f"debería tener {esperadas}."
            )
    return errores
