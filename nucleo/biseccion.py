"""Resolución de ecuaciones reales por bisección, sin dependencias externas."""

import math
from dataclasses import dataclass
from typing import Optional

from nucleo.expresiones import analizar
from nucleo.analisis import comprobar_continuidad
from nucleo.numeros import asegurar_finito


MAX_ITERACIONES = 1000


def preparar_funcion(ecuacion):
    """Devuelve (f, expresión) para una expresión en x o una igualdad.

    Usa el evaluador propio de nucleo.expresiones: valida una lista blanca de
    operaciones y nunca ejecuta código Python escrito por la persona.
    """
    expresion = analizar(ecuacion)
    return expresion, expresion.texto


@dataclass(frozen=True)
class IteracionBiseccion:
    numero: int
    a: float
    b: float
    c: float
    fa: float
    fb: float
    fc: float
    error: float
    error_relativo: Optional[float] = None


@dataclass(frozen=True)
class ResultadoBiseccion:
    expresion: str
    intervalo_inicial: tuple
    tolerancia: float
    raiz: float
    valor_funcion: float
    error: float
    iteraciones: tuple
    convergio: bool
    motivo: str
    iteraciones_teoricas: int = 0


def iteraciones_necesarias(a, b, tolerancia):
    """Menor n con (b − a)/2ⁿ ≤ tolerancia: n = ⌈log₂((b − a)/tolerancia)⌉."""
    # log₂(b − a) se calcula como log₂(b/2 − a/2) + 1 para no desbordar.
    log_ancho = math.log2(b / 2 - a / 2) + 1
    exceso = log_ancho - math.log2(tolerancia)
    return max(1, math.ceil(exceso - 1e-12))


def resolver_biseccion(ecuacion, a, b, tolerancia=1e-6, max_iteraciones=100):
    """Busca una raíz de una función continua en [a, b] con cambio de signo.

    Se detiene si f(c) es cero en coma flotante o si la cota del error en x
    es <= tolerancia. No usa |f(c)| como sustituto del error en la raíz.
    Alcanzar el límite de iteraciones o de precisión no se presenta como éxito.
    La continuidad es una condición que debe comprobar quien usa el método.
    """
    a = asegurar_finito(a, "El extremo a")
    b = asegurar_finito(b, "El extremo b")
    tolerancia = asegurar_finito(tolerancia, "La tolerancia")
    if a >= b:
        raise ValueError("El extremo a debe ser menor que b.")
    if tolerancia <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero.")
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= MAX_ITERACIONES:
        raise ValueError(f"El máximo de iteraciones debe ser un entero entre 1 y {MAX_ITERACIONES}.")

    funcion, expresion = preparar_funcion(ecuacion)
    intervalo_inicial = (a, b)
    iteraciones = []
    discontinuidad = comprobar_continuidad(funcion, a, b)
    if discontinuidad:
        raise ValueError(discontinuidad)

    teoricas = iteraciones_necesarias(a, b, tolerancia)

    def resultado(raiz, valor, error, convergio, motivo):
        return ResultadoBiseccion(
            expresion, intervalo_inicial, tolerancia, raiz, valor, error,
            tuple(iteraciones), convergio, motivo, teoricas,
        )

    fa = funcion(a)
    if fa == 0:
        return resultado(a, fa, 0.0, True, "f(a) = 0 en la precisión de cálculo.")
    fb = funcion(b)
    if fb == 0:
        return resultado(b, fb, 0.0, True, "f(b) = 0 en la precisión de cálculo.")
    # Comparar signos evita desbordar o convertir productos diminutos en cero.
    if (fa < 0) == (fb < 0):
        raise ValueError(
            f"f(a) = {_numero(fa)} y f(b) = {_numero(fb)} tienen el mismo signo. "
            "Elige otro intervalo con signos opuestos. Esto no significa que "
            "la ecuación no tenga raíces."
        )
    magnitud_extremos = max(abs(fa), abs(fb))

    for numero in range(1, max_iteraciones + 1):
        # Evita desbordamientos tanto en a+b como en b-a.
        c = a / 2 + b / 2 if a < 0 < b else a + (b - a) / 2
        fc = funcion(c)
        # En aritmética exacta equivale a (b-a)/2. Conserva una cota también
        # cuando el punto medio se redondea hacia uno de los extremos.
        error = max(c - a, b - c)
        previo = iteraciones[-1].c if iteraciones else None
        relativo = None if previo is None or c == 0 else abs(c - previo) / abs(c) * 100
        iteraciones.append(IteracionBiseccion(numero, a, b, c, fa, fb, fc, error, relativo))
        if fc == 0:
            return resultado(c, fc, 0.0, True, "f(c) = 0 en la precisión de cálculo.")
        if error <= tolerancia:
            if abs(fc) > magnitud_extremos:
                return resultado(
                    c, fc, error, False,
                    "Posible discontinuidad (polo): |f(c)| supera las magnitudes "
                    "de los extremos; x no es una raíz.",
                )
            return resultado(c, fc, error, True, "La cota del error en x es menor o igual que la tolerancia.")
        if c == a or c == b:
            return resultado(c, fc, error, False,
                             "Se alcanzó el límite de precisión numérica antes de cumplir la tolerancia.")
        if (fa < 0) != (fc < 0):
            b, fb = c, fc
        else:
            a, fa = c, fc

    return resultado(c, fc, error, False,
                     "Se alcanzó el máximo de iteraciones sin cumplir la tolerancia.")


def _numero(valor):
    """Conserva cifras pequeñas y suficiente precisión para reproducir el valor."""
    texto = repr(float(valor))
    return texto[:-2] if texto.endswith(".0") else texto
