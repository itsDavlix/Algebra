"""Operaciones con matrices con su paso a paso y su verificación.

Reutiliza el núcleo existente (determinantes exactos, Gauss-Jordan para la
inversa, transpuesta y rango) y añade lo que pide el banco de ejercicios:
justificar la inversa con det(A) ≠ 0 y comprobar A·A⁻¹ = I.
"""

import re
from dataclasses import dataclass, field
from fractions import Fraction

from nucleo.determinantes import determinante, determinante_con_pasos, resumen_eficiencia
from nucleo.matrices import (
    matriz_inversa_con_pasos, matriz_transpuesta_con_pasos, multiplicar_matrices, rango_matriz_con_pasos,
)

OPERACIONES = ("det(A)", "A⁻¹", "Aᵀ", "rango(A)", "A + B", "A − B", "A · B", "k · A", "Expresión")
BINARIAS = ("A + B", "A − B", "A · B")


@dataclass(frozen=True)
class ResultadoMatriz:
    operacion: str
    valor: object                 # número o matriz (lista de listas)
    pasos: tuple                  # textos «PASO n. …»
    verificacion: tuple = ()      # líneas (texto, estilo)
    determinante: object = None
    datos: dict = field(default_factory=dict)

    @property
    def es_matriz(self):
        return isinstance(self.valor, list)


# ---------------------------------------------------------------- formato
def numero(valor, fracciones=False, cifras=8):
    """Entero exacto, fracción (si se pide y es exacta) o decimal con 8 cifras."""
    if isinstance(valor, Fraction):
        if valor.denominator == 1:
            return str(valor.numerator).replace("-", "−")
        if fracciones:
            return f"{valor.numerator}/{valor.denominator}".replace("-", "−")
        valor = float(valor)
    valor = float(valor)
    if abs(valor) < 1e-12:
        return "0"
    if valor.is_integer() and abs(valor) < 1e15:
        return str(int(valor)).replace("-", "−")
    if fracciones:
        fraccion = Fraction(valor).limit_denominator(100000)
        if abs(float(fraccion) - valor) <= 1e-9 * max(1.0, abs(valor)):
            return f"{fraccion.numerator}/{fraccion.denominator}".replace("-", "−")
    return f"{valor:.{cifras}g}".replace("-", "−")


def matriz_texto(matriz, fracciones=False, sangria=""):
    celdas = [[numero(v, fracciones) for v in fila] for fila in matriz]
    ancho = max(len(c) for fila in celdas for c in fila)
    return "\n".join(sangria + "[ " + "  ".join(c.rjust(ancho) for c in fila) + " ]" for fila in celdas)


def _validar_cuadrada(A, operacion):
    if len(A) != len(A[0]):
        raise ValueError(f"{operacion} requiere una matriz cuadrada; A es {len(A)}×{len(A[0])}.")


# ---------------------------------------------------------------- operaciones
def calcular(operacion, A, B=None, k=None, metodo_det="lu"):
    if operacion not in OPERACIONES:
        raise ValueError("Elige una operación.")
    if operacion == "det(A)":
        _validar_cuadrada(A, "El determinante")
        valor, pasos, comprobacion = determinante_con_pasos(A, metodo_det)
        _, eficiencia = resumen_eficiencia(A)
        verificacion = ((comprobacion, "ok" if "✓" in comprobacion else "normal"),
                        ("", "normal"), (eficiencia, "tenue"))
        return ResultadoMatriz(operacion, valor, tuple(pasos), verificacion, valor, {"metodo": metodo_det})
    if operacion == "A⁻¹":
        return _inversa(A)
    if operacion == "Aᵀ":
        valor, pasos = matriz_transpuesta_con_pasos(A)
        return ResultadoMatriz(operacion, valor, tuple(pasos))
    if operacion == "rango(A)":
        valor, pasos = rango_matriz_con_pasos(A)
        n_min = min(len(A), len(A[0]))
        nota = ("Rango completo." if valor == n_min else f"Rango deficiente: {n_min - valor} fila(s) dependiente(s).")
        return ResultadoMatriz(operacion, valor, tuple(pasos), ((nota, "ok" if valor == n_min else "aviso"),))
    if operacion == "k · A":
        if k is None:
            raise ValueError("Escribe el escalar k.")
        valor = [[k * v for v in fila] for fila in A]
        pasos = [f"PASO 1. Multiplicar cada entrada de A por k = {numero(k)}:\n"
                 + "\n".join(f"Fila {i + 1}: " + ", ".join(f"{numero(k)}·({numero(v)}) = {numero(k * v)}" for v in fila)
                             for i, fila in enumerate(A))]
        return ResultadoMatriz(operacion, valor, tuple(pasos))
    if B is None:
        raise ValueError("Escribe la matriz B.")
    if operacion in ("A + B", "A − B"):
        if (len(A), len(A[0])) != (len(B), len(B[0])):
            raise ValueError(f"Para sumar o restar, A ({len(A)}×{len(A[0])}) y B ({len(B)}×{len(B[0])}) "
                             "deben tener el mismo tamaño.")
        signo = 1 if operacion == "A + B" else -1
        simbolo = "+" if signo == 1 else "−"
        valor = [[a + signo * b for a, b in zip(fa, fb)] for fa, fb in zip(A, B)]
        pasos = [f"PASO {i + 1}. Fila {i + 1}: cᵢⱼ = aᵢⱼ {simbolo} bᵢⱼ\n"
                 + ", ".join(f"{numero(a)} {simbolo} ({numero(b)}) = {numero(c)}" for a, b, c in zip(fa, fb, fc))
                 for i, (fa, fb, fc) in enumerate(zip(A, B, valor))]
        return ResultadoMatriz(operacion, valor, tuple(pasos))
    if len(A[0]) != len(B):
        raise ValueError(f"A·B requiere columnas de A = filas de B; A es {len(A)}×{len(A[0])} y B es "
                         f"{len(B)}×{len(B[0])}.")
    valor = multiplicar_matrices(A, B)
    pasos = []
    for i, fila in enumerate(A):
        detalle = []
        for j in range(len(B[0])):
            productos = " + ".join(f"({numero(fila[m])})({numero(B[m][j])})" for m in range(len(B)))
            detalle.append(f"{_c(i, j)} = {productos} = {numero(valor[i][j])}")
        pasos.append(f"PASO {i + 1}. Fila {i + 1} de A por cada columna de B:\n" + "\n".join(detalle))
    return ResultadoMatriz(operacion, valor, tuple(pasos), ((f"A·B es {len(A)}×{len(B[0])}.", "normal"),))


def _inversa(A):
    """det(A) primero (justifica la existencia), luego Gauss-Jordan sobre [A | I] y A·A⁻¹ = I."""
    _validar_cuadrada(A, "La inversa")
    n = len(A)
    det = determinante(A, "lu")
    justificacion = (f"PASO 0. Justificar la existencia de la inversa:\ndet(A) = {numero(det)}"
                     + (" ≠ 0, por lo tanto A es invertible." if det != 0 else
                        " = 0: A es singular y NO tiene inversa."))
    if det == 0:
        return ResultadoMatriz("A⁻¹", None, (justificacion,),
                               (("A es singular: sus filas son linealmente dependientes y [A | I] no puede "
                                 "reducirse a [I | A⁻¹].", "error"),), det)
    inversa, pasos = matriz_inversa_con_pasos(A)
    producto = multiplicar_matrices(A, inversa)
    error = max(abs(producto[i][j] - (1.0 if i == j else 0.0)) for i in range(n) for j in range(n))
    verificacion = (("Verificación A·A⁻¹ = I" + "ₙ" if n > 9 else "Verificación A·A⁻¹ = I" + "₀₁₂₃₄₅₆₇₈₉"[n], "titulo"),
                    (matriz_texto([[round(v, 10) + 0.0 for v in fila] for fila in producto]), "formula"),
                    (f"Error máximo respecto de I: {error:.1e}", "formula"),
                    ("✓ Se cumple A·A⁻¹ = I (salvo redondeo)." if error < 1e-9 else
                     "⚠ El producto se aleja de I: la matriz está mal condicionada.", "ok" if error < 1e-9 else "aviso"))
    return ResultadoMatriz("A⁻¹", inversa, (justificacion, *pasos), verificacion, det, {"producto": producto,
                                                                                       "error": error})


# ---------------------------------------------------------------- expresiones: 2A − B, A + B + C, A·B
_TOKEN_EXPRESION = re.compile(r"\s*(?:(?P<num>\(\s*[+-]?\d+(?:\.\d+)?(?:/\d+)?\s*\)|\d+(?:\.\d+)?(?:/\d+)?)"
                              r"|(?P<nombre>[A-Z])|(?P<op>[+\-*]))")


def _orden(M):
    return f"{len(M)}×{len(M[0])}"


_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _c(i, j):
    """Nombre de la entrada: c₁₂ (con coma si algún índice tiene dos cifras: c₁,₁₂)."""
    separador = "," if i >= 9 or j >= 9 else ""
    return f"c{str(i + 1).translate(_SUB)}{separador}{str(j + 1).translate(_SUB)}"


def _leer_coeficiente(texto):
    texto = texto.strip("() ")
    if "/" in texto:
        numerador, denominador = texto.split("/")
        if float(denominador) == 0:
            raise ValueError("Un coeficiente tiene división entre cero.")
        return Fraction(numerador) / Fraction(denominador)
    return Fraction(texto)


def _analizar_expresion(texto):
    """«2A − 3B + C» → [(signo·coeficiente, ["A"]), …]; «A·B» → [(1, ["A", "B"])]."""
    normal = (texto.replace("−", "-").replace("–", "-").replace("·", "*").replace("×", "*").replace(",", " ")
              .strip())
    if not normal:
        raise ValueError("Escribe una expresión, por ejemplo A + B o 2A − B.")
    posicion, tokens = 0, []
    while posicion < len(normal):
        coincidencia = _TOKEN_EXPRESION.match(normal, posicion)
        if not coincidencia or coincidencia.end() == posicion:
            raise ValueError(f"No se entiende «{normal[posicion:posicion + 6].strip()}» en «{texto}». "
                             "Usa matrices A, B, C, números y + − ·, por ejemplo 2A − B.")
        tipo = coincidencia.lastgroup
        tokens.append((tipo, coincidencia.group(tipo)))
        posicion = coincidencia.end()
    terminos, i = [], 0
    while i < len(tokens):
        signo = 1
        while i < len(tokens) and tokens[i] in (("op", "+"), ("op", "-")):
            signo = -signo if tokens[i][1] == "-" else signo
            i += 1
        coeficiente = Fraction(1)
        if i < len(tokens) and tokens[i][0] == "num":
            coeficiente = _leer_coeficiente(tokens[i][1])
            i += 1
            if i < len(tokens) and tokens[i] == ("op", "*"):
                i += 1
        nombres = []
        while i < len(tokens) and tokens[i][0] == "nombre":
            nombres.append(tokens[i][1])
            i += 1
            if i < len(tokens) and tokens[i] == ("op", "*") and i + 1 < len(tokens) and tokens[i + 1][0] == "nombre":
                i += 1
        if not nombres:
            raise ValueError(f"En «{texto}» falta una matriz después de un signo o número.")
        terminos.append((signo * coeficiente, nombres))
        if i < len(tokens) and tokens[i] not in (("op", "+"), ("op", "-")):
            raise ValueError(f"En «{texto}» falta un + o − entre los términos.")
    return terminos


def _texto_termino(coeficiente, nombres, primero):
    producto = "·".join(nombres)
    magnitud = abs(coeficiente)
    factor = "" if magnitud == 1 else (f"({magnitud})" if magnitud.denominator != 1 else str(magnitud))
    signo = ("−" if coeficiente < 0 else "") if primero else (" − " if coeficiente < 0 else " + ")
    return f"{signo}{factor}{producto}"


def _multiplicar_con_pasos(nombres, matrices, numero_paso):
    """Producto de izquierda a derecha con cᵢⱼ = Σ aᵢₖ bₖⱼ; devuelve (matriz, pasos, siguiente número)."""
    actual, etiqueta, pasos = matrices[nombres[0]], nombres[0], []
    for nombre in nombres[1:]:
        B = matrices[nombre]
        if len(actual[0]) != len(B):
            raise ValueError(f"{etiqueta}·{nombre}: las columnas de {etiqueta} ({len(actual[0])}) deben ser tantas "
                             f"como las filas de {nombre} ({len(B)}).")
        producto = multiplicar_matrices(actual, B)
        detalle = []
        for i, fila in enumerate(actual):
            for j in range(len(B[0])):
                suma = " + ".join(f"({numero(fila[m])})({numero(B[m][j])})" for m in range(len(B)))
                detalle.append(f"{_c(i, j)} = {suma} = {numero(producto[i][j])}")
        pasos.append(f"PASO {numero_paso}. Multiplicar {etiqueta}·{nombre} ({_orden(actual)} · {_orden(B)} → "
                     f"{_orden(producto)}): cᵢⱼ = Σₖ aᵢₖ bₖⱼ\n" + "\n".join(detalle) + "\n\n" + matriz_texto(producto))
        numero_paso += 1
        actual, etiqueta = producto, f"{etiqueta}·{nombre}"
    return actual, pasos, numero_paso


def evaluar_expresiones(texto, matrices):
    """Calcula una o varias expresiones separadas por «,» o «;» con A, B, C…: A + B, 2A − 3B, A + B + C.

    Para cada una: comprueba los órdenes, calcula cada término (k·M o productos) y suma entrada por
    entrada mostrando cada cᵢⱼ. Devuelve un ResultadoMatriz con datos["resultados"] = [(expresión, matriz)].
    """
    partes = [p.strip() for p in re.split(r"[;\n]|,(?![^()]*\))", str(texto)) if p.strip()]
    if not partes:
        raise ValueError("Escribe una o varias expresiones, por ejemplo: A + B, A − C, A + B + C.")
    resultados, pasos, verificacion = [], [], []
    numero_paso = 1
    for parte in partes:
        terminos = _analizar_expresion(parte)
        etiqueta = "".join(_texto_termino(c, n, i == 0) for i, (c, n) in enumerate(terminos))
        faltan = sorted({n for _, nombres in terminos for n in nombres if n not in matrices})
        if faltan:
            raise ValueError(f"En «{etiqueta}» falta definir {', '.join(faltan)}: escribe esa matriz en su tarjeta.")
        usadas = sorted({n for _, nombres in terminos for n in nombres})
        ordenes_usadas = {_orden(matrices[n]) for n in usadas}
        if any(len(nombres) > 1 for _, nombres in terminos):
            conclusion = "Primero se calculan los productos (columnas del primero = filas del segundo); " \
                         "después, los términos que se suman deben tener el mismo orden."
        elif len(terminos) == 1:
            conclusion = ""
        elif len(ordenes_usadas) == 1:
            orden = next(iter(ordenes_usadas))
            conclusion = (f"Todas son {orden}: tienen el mismo orden, así que la operación está definida "
                          f"y el resultado también es {orden}.")
        else:
            conclusion = "Los órdenes no coinciden: la suma o resta no está definida."
        pasos.append(f"PASO {numero_paso}. [{etiqueta}] Órdenes de las matrices:\n"
                     + "\n".join(f"{n} es {_orden(matrices[n])}" for n in usadas)
                     + (f"\n{conclusion}" if conclusion else ""))
        numero_paso += 1
        calculados = []
        for coeficiente, nombres in terminos:
            if len(nombres) > 1:
                matriz, pasos_producto, numero_paso = _multiplicar_con_pasos(nombres, matrices, numero_paso)
                pasos += pasos_producto
            else:
                matriz = matrices[nombres[0]]
            if abs(coeficiente) != 1:
                k = abs(coeficiente)
                escalada = [[k * v for v in fila] for fila in matriz]
                nombre = "·".join(nombres)
                pasos.append(f"PASO {numero_paso}. [{etiqueta}] Calcular {_texto_termino(k, nombres, True)}: "
                             f"cada entrada de {nombre} por {numero(k)}\n"
                             + "\n".join(f"Fila {i + 1}: " + ", ".join(f"{numero(k)}·({numero(v)}) = {numero(k * v)}"
                                                                        for v in fila) for i, fila in enumerate(matriz))
                             + "\n\n" + matriz_texto(escalada))
                numero_paso += 1
                matriz = escalada
            calculados.append((1 if coeficiente > 0 else -1, matriz, _texto_termino(abs(coeficiente), nombres, True)))
        ordenes = {_orden(m) for _, m, _ in calculados}
        if len(ordenes) > 1:
            detalle = ", ".join(f"{t} es {_orden(m)}" for _, m, t in calculados)
            raise ValueError(f"No se puede calcular {etiqueta}: para sumar o restar, todos los términos deben tener el "
                             f"mismo orden ({detalle}).")
        filas, columnas = len(calculados[0][1]), len(calculados[0][1][0])
        resultado = [[sum(signo * m[i][j] for signo, m, _ in calculados) for j in range(columnas)]
                     for i in range(filas)]
        if len(calculados) > 1:
            entradas = []
            for i in range(filas):
                for j in range(columnas):
                    suma = ""
                    for indice, (signo, m, _) in enumerate(calculados):
                        valor = numero(m[i][j])
                        valor = f"({valor})" if valor.startswith(("-", "−")) else valor
                        suma += (("−" if signo < 0 else "") + valor) if indice == 0 else \
                            ((" − " if signo < 0 else " + ") + valor)
                    entradas.append(f"{_c(i, j)} = {suma} = {numero(resultado[i][j])}")
            nombres_terminos = "".join((t if k == 0 and s > 0 else ("−" + t if k == 0 else (" − " if s < 0 else " + ") + t))
                                       for k, (s, _, t) in enumerate(calculados))
            pasos.append(f"PASO {numero_paso}. [{etiqueta}] Operar entrada por entrada ({nombres_terminos}):\n"
                         + "\n".join(entradas) + f"\n\n{etiqueta} =\n" + matriz_texto(resultado))
            numero_paso += 1
            # Comprobación: sumar los términos en orden inverso debe dar lo mismo (conmutatividad).
            inverso = [[sum(signo * m[i][j] for signo, m, _ in reversed(calculados)) for j in range(columnas)]
                       for i in range(filas)]
            coincide = all(abs(a - b) <= 1e-12 * max(1.0, abs(a)) for fa, fb in zip(resultado, inverso)
                           for a, b in zip(fa, fb))
            reordenado = "".join((t if k == 0 and s > 0 else ("−" + t if k == 0 else (" − " if s < 0 else " + ") + t))
                                 for k, (s, _, t) in enumerate(reversed(calculados)))
            verificacion.append((f"{etiqueta}: {'✓' if coincide else '✗'} reordenando los términos, "
                                 f"{reordenado} da la misma matriz {_orden(resultado)} (conmutatividad de la suma).",
                                 "ok" if coincide else "error"))
        resultados.append((etiqueta, resultado))
    return ResultadoMatriz("Expresión", resultados[-1][1], tuple(pasos), tuple(verificacion), None,
                           {"resultados": resultados})

