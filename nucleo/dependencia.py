"""Independencia lineal y relación de dependencia, en aritmética exacta.

Se plantea α₁v₁ + … + αₖvₖ = 0 y se reduce [v₁ … vₖ | 0] por Gauss-Jordan con
fracciones, eligiendo los pivotes como a mano. El número de pivotes es el rango:
si iguala a k, la única solución es α = 0 (independientes). Si no, de la forma
escalonada reducida se leen las αᵢ con pivote en función de las libres, se elige
un valor del parámetro que deje enteros, se verifica la suma y se despeja un vector.
"""

import math
from collections import namedtuple
from fractions import Fraction

from nucleo.matrices import matriz_ampliada_a_texto, pivote_a_mano

_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

Independencia = namedtuple("Independencia", "independientes rango alfa ecuacion despeje pasos")


def _sub(i):
    return str(i).translate(_SUB)


def _v(i):
    return f"v{_sub(i + 1)}"


def _a(i):
    return f"α{_sub(i + 1)}"


def _racional(valor):
    """Fracción exacta de un dato «de escritura» (0.75 → 3/4); None si no lo es (p. ej. √2)."""
    if isinstance(valor, Fraction):
        return valor
    fraccion = Fraction(valor).limit_denominator(10 ** 6)
    # Tolerancia mínima: 0.1 o 1/3 escritos se reconocen; √2 o π no (se usa el rango en decimales).
    return fraccion if abs(float(fraccion) - valor) <= 1e-15 * max(1.0, abs(valor)) else None


def _texto(valor):
    valor = Fraction(valor)
    texto = str(valor.numerator) if valor.denominator == 1 else f"{valor.numerator}/{valor.denominator}"
    return texto.replace("-", "−")


def _combinacion(coeficientes, nombres):
    """2v₁ + v₂ − (1/2)v₃: omite los ceros y los coeficientes 1."""
    partes = []
    for c, nombre in zip(coeficientes, nombres):
        if c == 0:
            continue
        magnitud = _texto(abs(c))
        factor = "" if abs(c) == 1 else (f"({magnitud})" if "/" in magnitud else magnitud)
        signo = ("−" if c < 0 else "") if not partes else (" − " if c < 0 else " + ")
        partes.append(f"{signo}{factor}{nombre}")
    return "".join(partes) or "0"


def _enteros(alfa):
    """Escala α a enteros sin factor común (y primer coeficiente no nulo positivo)."""
    mcm = 1
    for a in alfa:
        mcm = mcm * a.denominator // math.gcd(mcm, a.denominator)
    enteros = [int(a * mcm) for a in alfa]
    divisor = 0
    for e in enteros:
        divisor = math.gcd(divisor, abs(e))
    enteros = [e // divisor for e in enteros] if divisor else enteros
    if next(e for e in enteros if e != 0) < 0:
        enteros = [-e for e in enteros]
    return enteros


def independencia_con_pasos(vectores):
    """Independencia de los vectores con el procedimiento completo; None si algún dato no es racional."""
    k, n = len(vectores), len(vectores[0])
    datos = [[_racional(x) for x in v] for v in vectores]
    if any(x is None for v in datos for x in v):
        return None
    M = [[datos[j][i] for j in range(k)] + [Fraction(0)] for i in range(n)]
    incognitas = ", ".join(_a(j) for j in range(k))
    todas_cero = " = ".join(_a(j) for j in range(k)) + " = 0"
    planteo = _combinacion([1] * k, [f"{_a(j)}{_v(j)}" for j in range(k)])
    pasos = [f"PASO 1. Plantear {planteo} = 0.\nEl conjunto es independiente solo si la única solución es "
             f"{todas_cero}. Cada vector es una columna de la matriz aumentada del sistema homogéneo:\n\n"
             + matriz_ampliada_a_texto(M, k)]
    numero, fila, pivotes = 2, 0, []

    def paso(titulo, detalle):
        nonlocal numero
        pasos.append(f"PASO {numero}. {titulo}\n{detalle}\n\n" + matriz_ampliada_a_texto(M, k))
        numero += 1

    for columna in range(k):
        if fila == n:
            break
        elegida, motivo = pivote_a_mano(M, fila, columna)
        if elegida is None:
            continue                     # columna sin pivote: su α queda libre (se resume después)
        if elegida != fila:
            M[fila], M[elegida] = M[elegida], M[fila]
            paso(f"Intercambiar F{fila + 1} ↔ F{elegida + 1}.", motivo)
        pivote = M[fila][columna]
        if pivote != 1:
            M[fila] = [x / pivote for x in M[fila]]
            texto = _texto(pivote)
            paso(f"Normalizar F{fila + 1}:", f"Pivote de la columna {columna + 1}: {texto}.  "
                                             f"F{fila + 1} ← F{fila + 1} ÷ ({texto}).")
        for i in range(n):
            factor = M[i][columna]
            if i == fila or factor == 0:
                continue
            M[i] = [a - factor * b for a, b in zip(M[i], M[fila])]
            signo = "−" if factor > 0 else "+"
            paso(f"Eliminar la entrada de F{i + 1}, columna {columna + 1}:",
                 f"F{i + 1} ← F{i + 1} {signo} "
                 + ("" if abs(factor) == 1 else f"({_texto(abs(factor))})") + f"F{fila + 1}.")
        pivotes.append(columna)
        fila += 1

    rango = len(pivotes)
    libres = [c for c in range(k) if c not in pivotes]
    independientes = not libres
    columnas = ", ".join(str(c + 1) for c in pivotes)
    conteo = (f"PASO {numero}. Contar los pivotes: {rango} (columna{'s' if rango != 1 else ''} {columnas}), "
              f"así que rango = {rango}.\nComparar con el número de vectores: {rango} {'=' if independientes else '<'} {k}.\n")
    numero += 1
    if independientes:
        pasos.append(conteo + f"Cada αᵢ tiene pivote, así que la única solución es {todas_cero} (la trivial).\n"
                              "✓ El conjunto es linealmente independiente.")
        return Independencia(True, rango, None, "", "", tuple(pasos))
    nombres_libres = ", ".join(_a(c) for c in libres)
    pasos.append(conteo + (f"{len(libres)} variable libre ({nombres_libres})" if len(libres) == 1 else
                           f"{len(libres)} variables libres ({nombres_libres})")
                 + ": hay soluciones con algún αᵢ ≠ 0.\n✓ El conjunto es linealmente dependiente.")

    # Lectura de la forma escalonada reducida: αᵢ con pivote en función de las libres.
    parametros = {c: ("t" if len(libres) == 1 else f"t{_sub(i + 1)}") for i, c in enumerate(libres)}
    lineas = []
    for r, c in enumerate(pivotes):
        izquierda = _combinacion([1] + [M[r][l] for l in libres], [_a(c)] + [_a(l) for l in libres])
        derecha = _combinacion([-M[r][l] for l in libres], [_a(l) for l in libres])
        lineas.append(f"F{r + 1}: {izquierda} = 0  →  {_a(c)} = {derecha}")
    lineas += [f"{_a(l)} = {parametros[l]}  (libre)" for l in libres]
    # Base: cada libre vale 1 por turno y las demás 0.
    base = []
    for l in libres:
        vector = [Fraction(0)] * k
        vector[l] = Fraction(1)
        for r, c in enumerate(pivotes):
            vector[c] = -M[r][l]
        base.append(vector)
    general = " + ".join(f"{parametros[l]}·({', '.join(_texto(x) for x in b)})" for l, b in zip(libres, base))
    pasos.append(f"PASO {numero}. Leer el sistema de la forma escalonada reducida (cada fila con pivote es una "
                 "ecuación) y despejar las α con pivote:\n" + "\n".join(lineas)
                 + f"\n\nSolución general: ({incognitas}) = {general}")
    numero += 1

    alfa = _enteros(base[0])
    t = alfa[libres[0]]                  # base[0] vale 1 en la primera libre: α = t·base[0]
    otras = [parametros[l] for l in libres[1:]]
    eleccion = f"{parametros[libres[0]]} = {_texto(t)}" + (f" y {', '.join(otras)} = 0" if otras else "")
    ecuacion = _combinacion(alfa, [_v(j) for j in range(k)]) + " = 0"
    pasos.append(f"PASO {numero}. Elegir {eleccion}: cualquier valor ≠ 0 da una relación no trivial; este deja "
                 f"enteros sin factor común.\nα = ({', '.join(_texto(a) for a in alfa)})\n{ecuacion}")
    numero += 1

    suma = [sum(a * datos[j][i] for j, a in enumerate(alfa)) for i in range(n)]
    terminos = ""
    for j, a in enumerate(alfa):
        if a == 0:
            continue
        vector = f"({', '.join(_texto(x) for x in datos[j])})"
        factor = vector if abs(a) == 1 else f"{_texto(abs(a))}·{vector}"
        signo = ("−" if a < 0 else "") if not terminos else (" − " if a < 0 else " + ")
        terminos += signo + factor
    pasos.append(f"VERIFICACIÓN. {terminos} = ({', '.join(_texto(x) for x in suma)})\n"
                 + ("✓ Da el vector cero: la relación es correcta." if all(x == 0 for x in suma)
                    else "✗ No da el vector cero."))

    j = max(i for i, a in enumerate(alfa) if a != 0)   # se despeja el último vector que participa
    otros = [i for i in range(k) if i != j]
    despeje = f"{_v(j)} = {_combinacion([Fraction(-alfa[i], alfa[j]) for i in otros], [_v(i) for i in otros])}"
    pasos.append(f"PASO {numero}. Despejar {_v(j)}: {despeje}\n{_v(j)} es combinación lineal de los demás vectores.")
    if len(libres) > 1:
        pasos.append(f"NOTA. Con {len(libres)} variables libres hay {len(libres)} relaciones independientes; "
                     "se muestra la que sale con la primera libre ≠ 0.")
    return Independencia(False, rango, alfa, ecuacion, despeje, tuple(pasos))


def relacion_dependencia(vectores):
    """(α enteros, pasos) si el conjunto es dependiente; (None, pasos) si es independiente."""
    r = independencia_con_pasos(vectores)
    if r is None:
        raise ValueError("La relación exacta necesita componentes racionales (enteros, decimales o fracciones).")
    return r.alfa, list(r.pasos)
