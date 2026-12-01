"""Presentación común del enunciado y la respuesta calculada de un ejercicio."""


def contexto_ejercicio(ejercicio, respuesta):
    """Líneas que encabezan el procedimiento con el enunciado y su respuesta."""
    numero = f"{ejercicio.numero} · " if ejercicio.numero else ""
    return [
        (f"EJERCICIO {numero}{ejercicio.titulo}", "titulo"),
        ("ENUNCIADO", "formula"),
        (ejercicio.enunciado, "normal"),
        ("RESPUESTA", "formula"),
        (respuesta, "normal"),
        ("JUSTIFICACIÓN DEL MÉTODO", "formula"),
        (ejercicio.justificacion, "normal"),
        ("", "normal"),
    ]
