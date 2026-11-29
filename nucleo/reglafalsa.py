"""Resolución de ecuaciones reales por Regula Falsi, sin dependencias externas."""

import math
from dataclasses import dataclass
from typing import Optional

from nucleo.biseccion import MAX_ITERACIONES, _numero, preparar_funcion
from nucleo.analisis import comprobar_continuidad
from nucleo.numeros import asegurar_finito


@dataclass(frozen=True)
class IteracionReglaFalsa:
    """Valores de una aproximación y su estimación de error."""

    numero: int
    a: float
    b: float
    c: float
    fa: float
    fb: float
    fc: float
    error: Optional[float]
    error_relativo: Optional[float]
    extremo_movido: str


@dataclass(frozen=True)
class ResultadoReglaFalsa:
    """Resultado inmutable de una ejecución del método de falsa posición."""

    expresion: str
    intervalo_inicial: tuple
    tolerancia: float
    raiz: float
    valor_funcion: float
    error: Optional[float]
    iteraciones: tuple
    convergio: bool
    motivo: str
    extremo_estancado: str


def punto_falsa_posicion(a, b, fa, fb):
    """Calcula el corte de la secante con x, escalando para evitar desbordes."""
    a = asegurar_finito(a, "El extremo a")
    b = asegurar_finito(b, "El extremo b")
    fa = asegurar_finito(fa, "f(a)")
    fb = asegurar_finito(fb, "f(b)")
    if a >= b:
        raise ValueError("El extremo a debe ser menor que b.")
    if fa == 0 or fb == 0 or (fa < 0) == (fb < 0):
        raise ValueError("f(a) y f(b) deben tener signos opuestos para calcular la falsa posición.")

    escala = max(abs(fa), abs(fb))
    wa, wb = fa / escala, fb / escala
    t = wa / (wa - wb)
    diferencia = b - a
    if math.isinf(diferencia):
        c = a * (1 - t) + b * t
    else:
        c = a + t * diferencia
    return min(max(c, a), b)


def resolver_reglafalsa(ecuacion, a, b, tolerancia=1e-6, max_iteraciones=100):
    """Busca una raíz aproximada en un intervalo con valores de signos opuestos.

    La parada requiere tanto un paso pequeño como un residuo absoluto pequeño.
    El paso es una estimación, no una cota. Se requiere f continua en [a,b].
    """
    a = asegurar_finito(a, "El extremo a")
    b = asegurar_finito(b, "El extremo b")
    tolerancia = asegurar_finito(tolerancia, "La tolerancia")
    if a >= b:
        raise ValueError("El extremo a debe ser menor que b.")
    if tolerancia <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero.")
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= MAX_ITERACIONES:
        raise ValueError(
            f"El máximo de iteraciones debe ser un entero entre 1 y {MAX_ITERACIONES}."
        )

    funcion, expresion = preparar_funcion(ecuacion)
    intervalo_inicial = (a, b)
    iteraciones = []
    discontinuidad = comprobar_continuidad(funcion, a, b)
    if discontinuidad:
        raise ValueError(discontinuidad)

    def crear_resultado(raiz, valor, error, convergio, motivo):
        extremo_estancado = ""
        if (len(iteraciones) >= 5 and iteraciones[-1].extremo_movido
                and len({paso.extremo_movido for paso in iteraciones[-5:]}) == 1):
            extremo_estancado = "b" if iteraciones[-1].extremo_movido == "a" else "a"
        return ResultadoReglaFalsa(
            expresion, intervalo_inicial, tolerancia, raiz, valor, error,
            tuple(iteraciones), convergio, motivo, extremo_estancado,
        )

    fa = funcion(a)
    if fa == 0:
        return crear_resultado(a, fa, 0.0, True, "f(a) = 0 en la precisión de cálculo.")
    fb = funcion(b)
    if fb == 0:
        return crear_resultado(b, fb, 0.0, True, "f(b) = 0 en la precisión de cálculo.")
    if (fa < 0) == (fb < 0):
        raise ValueError(
            f"f(a) = {_numero(fa)} y f(b) = {_numero(fb)} tienen el mismo signo. "
            "Elige otro intervalo con signos opuestos. Esto no significa que "
            "la ecuación no tenga raíces."
        )
    magnitud_extremos = max(abs(fa), abs(fb))
    c = None
    fc = None
    error = None

    for numero in range(1, max_iteraciones + 1):
        c = punto_falsa_posicion(a, b, fa, fb)
        fc = funcion(c)
        if iteraciones:
            error = abs(c - iteraciones[-1].c)
            error_relativo = None if c == 0 else abs((c - iteraciones[-1].c) / c) * 100
        else:
            error = None
            error_relativo = None

        if fc == 0:
            extremo_movido = ""
        elif (fa < 0) != (fc < 0):
            extremo_movido = "b"
        else:
            extremo_movido = "a"
        iteraciones.append(
            IteracionReglaFalsa(
                numero, a, b, c, fa, fb, fc, error, error_relativo, extremo_movido,
            )
        )

        if fc == 0:
            return crear_resultado(
                c, fc, error, True, "f(c) = 0 en la precisión de cálculo.",
            )
        if error is not None and error <= tolerancia:
            if abs(fc) > magnitud_extremos:
                return crear_resultado(
                    c, fc, error, False,
                    "Posible discontinuidad (polo): |f(c)| supera las magnitudes "
                    "de los extremos; x no es una raíz.",
                )
            if abs(fc) <= tolerancia:
                return crear_resultado(
                    c, fc, error, True,
                    "El cambio entre aproximaciones y el residuo absoluto "
                    "son menores o iguales que la tolerancia.",
                )
        if c == a or c == b:
            return crear_resultado(
                c, fc, error, False,
                "Se alcanzó el límite de precisión numérica antes de cumplir la tolerancia.",
            )
        if extremo_movido == "b":
            b, fb = c, fc
        else:
            a, fa = c, fc

    return crear_resultado(
        c, fc, error, False,
        "Se alcanzó el máximo de iteraciones sin cumplir la tolerancia.",
    )


def nota_estancamiento(resultado):
    """Explica qué extremo permaneció fijo si los últimos cinco pasos lo indican."""
    if not resultado.extremo_estancado:
        return ""
    return (
        f"El extremo {resultado.extremo_estancado} no cambió en las últimas 5 "
        "iteraciones; el error real puede ser mayor que el estimado; compara con Bisección."
    )
