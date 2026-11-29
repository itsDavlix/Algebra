"""Newton-Raphson y Secante para ecuaciones reales, sin bibliotecas externas."""

from dataclasses import dataclass
from typing import Optional

from nucleo.analisis import discontinuidades
from nucleo.biseccion import MAX_ITERACIONES
from nucleo.expresiones import analizar, derivada_numerica
from nucleo.numeros import asegurar_finito

# Una aproximación cuya magnitud supera este límite se considera divergente.
LIMITE_DIVERGENCIA = 1e12


METODOS_ABIERTOS = ("Newton-Raphson", "Secante")
MUESTRAS_POLO = 200


def polo_entre(funcion, x, y):
    """x del primer polo o punto fuera del dominio entre x e y; None si f es continua entre ellos.

    En una función racional, una tangente o secante puede mandar la iteración al otro
    lado de una asíntota vertical: el método sigue en otra rama de f.
    """
    a, b = min(x, y), max(x, y)
    if not a < b:
        return None
    try:
        puntos = discontinuidades(funcion, a, b, MUESTRAS_POLO)
    except (ValueError, OverflowError, ZeroDivisionError):
        return None
    interiores = [p.x for p in puntos if a < p.x < b]
    if not interiores:
        return None
    polo = min(interiores, key=lambda p: abs(p - x))     # el primero que se cruza saliendo de x
    # En saltos enormes (x₀ = −4.5·10⁶ → 2.2·10¹⁰) el muestreo es grueso: se hace zoom
    # alrededor del punto hallado hasta ubicarlo con precisión (x = 1, no x ≈ 0).
    for _ in range(12):
        radio = 2 * (b - a) / MUESTRAS_POLO
        if radio <= 1e-9 * max(1.0, abs(polo)):
            break
        a, b = max(a, polo - radio), min(b, polo + radio)
        try:
            cercanos = [p.x for p in discontinuidades(funcion, a, b, MUESTRAS_POLO) if a < p.x < b]
        except (ValueError, OverflowError, ZeroDivisionError):
            break
        if not cercanos:
            break
        polo = min(cercanos, key=lambda p: abs(p - polo))
    return polo


@dataclass(frozen=True)
class IteracionAbierta:
    numero: int
    anterior: Optional[float]
    actual: float
    valor_actual: float
    pendiente: float
    siguiente: float
    valor_siguiente: float
    error: float
    error_relativo: Optional[float] = None
    polo: Optional[float] = None      # asíntota (o punto fuera del dominio) entre xₙ y xₙ₊₁


@dataclass(frozen=True)
class ResultadoAbierto:
    metodo: str
    expresion: str
    tolerancia: float
    raiz: float
    valor_funcion: float
    error: Optional[float]
    iteraciones: tuple
    convergio: bool
    motivo: str
    derivada: str = ""
    derivada_automatica: bool = False
    advertencia: str = ""
    iniciales: tuple = ()


def resolver_metodo_abierto(ecuacion, metodo, x0, x1=None, derivada="",
                           tolerancia=1e-6, max_iteraciones=100):
    """Selecciona un método sin exigir un intervalo con cambio de signo.

    Newton requiere la expresión de f'(x); Secante, dos semillas distintas.
    La tolerancia absoluta se aplica al paso y al residuo: ambos deben ser
    pequeños. No representa una cota del error real ni garantiza convergencia.
    """
    if metodo not in METODOS_ABIERTOS:
        raise ValueError("Selecciona Newton-Raphson o Secante.")
    x0 = asegurar_finito(x0, "El valor inicial x0")
    tolerancia = asegurar_finito(tolerancia, "La tolerancia")
    if tolerancia <= 0:
        raise ValueError("La tolerancia debe ser mayor que cero.")
    if type(max_iteraciones) is not int or not 1 <= max_iteraciones <= MAX_ITERACIONES:
        raise ValueError(f"El máximo de iteraciones debe ser un entero entre 1 y {MAX_ITERACIONES}.")
    funcion = analizar(ecuacion)
    expresion = funcion.texto
    funcion_derivada = None
    texto_derivada = ""
    automatica = False
    advertencia = ""
    if metodo == "Newton-Raphson":
        if derivada is not None and not isinstance(derivada, str):
            raise ValueError("La derivada debe escribirse como texto, por ejemplo 3x^2 - 1.")
        if derivada and derivada.strip():
            funcion_derivada = analizar(derivada)
        else:
            # Derivada simbólica con las reglas del cálculo (nucleo.expresiones).
            funcion_derivada = funcion.derivada()
            automatica = True
        texto_derivada = funcion_derivada.texto
        if not automatica:
            advertencia = _comprobar_derivada(funcion, funcion_derivada, x0)
        iniciales = (x0,)
    else:
        x1 = asegurar_finito(x1, "El valor inicial x1")
        if x0 == x1:
            raise ValueError("Secante requiere valores iniciales x0 y x1 distintos.")
        iniciales = (x0, x1)

    pasos = []
    error = None

    def resultado(x, fx, convergio, motivo):
        if convergio and error:
            frontera = _frontera_cercana(funcion, x, error)
            if frontera is not None:
                # |f| pequeño junto a un punto fuera del dominio no prueba una raíz: es un límite.
                convergio = False
                motivo = (f"Las aproximaciones se acercan a x = {_g(frontera)}, donde f no está definida. "
                          f"Allí f(x) → 0, pero x = {_g(frontera)} no pertenece al dominio, así que no es una "
                          "raíz: es un límite. Elige otro valor inicial.")
        avisos = [advertencia] if advertencia else []
        if metodo == "Secante":
            polo_inicial = polo_entre(funcion, x0, x1)
            if polo_inicial is not None:
                avisos.append(f"Entre x₀ y x₁ hay una asíntota vertical en x ≈ {_g(polo_inicial)}: la primera "
                              "secante une dos ramas distintas de f. Elige x₀ y x₁ del mismo lado.")
        cruces = [p for p in pasos if p.polo is not None]
        if cruces:
            primero = cruces[0]
            k = primero.numero + (1 if metodo == "Secante" else 0)
            desde, hasta = f"x{_sub(k - 1)}", f"x{_sub(k)}"
            texto = (f"La iteración cruzó una asíntota vertical (polo) en x ≈ {_g(primero.polo)}: de "
                     f"{desde} = {_g(primero.actual)} saltó a {hasta} = {_g(primero.siguiente)}, en otra rama de f.")
            if len(cruces) > 1:
                texto += f" Ocurrió en {len(cruces)} iteraciones."
            texto += (" La raíz encontrada puede no ser la que buscabas; elige un valor inicial del mismo lado "
                      "que la raíz y más cerca de ella." if convergio else
                      " Por eso el método no se acerca a una raíz: elige un valor inicial del mismo lado que "
                      "la raíz y más cerca de ella.")
            avisos.append(texto)
        return ResultadoAbierto(
            metodo, expresion, tolerancia, x, fx, error, tuple(pasos), convergio, motivo,
            texto_derivada, automatica, "\n\n".join(avisos), iniciales,
        )

    actual, valor_actual = x0, funcion(x0)
    if valor_actual == 0:
        error = 0.0
        return resultado(actual, valor_actual, True, "x0 es una raíz en la precisión de cálculo.")
    anterior, valor_anterior = None, None
    if metodo == "Secante":
        anterior, valor_anterior = actual, valor_actual
        actual, valor_actual = x1, funcion(x1)
        if valor_actual == 0:
            error = 0.0
            return resultado(actual, valor_actual, True, "x1 es una raíz en la precisión de cálculo.")

    for numero in range(1, max_iteraciones + 1):
        if funcion_derivada is not None:
            pendiente = funcion_derivada(actual)
            if pendiente == 0:
                return resultado(actual, valor_actual, False,
                                 "La derivada es cero. Elige otro valor inicial.")
            desplazamiento = valor_actual / pendiente
        else:
            if valor_actual == valor_anterior:
                return resultado(actual, valor_actual, False,
                                 "f(x_n) y f(x_n−1) son iguales; el denominador de Secante es cero.")
            # Escala las evaluaciones para evitar desbordar al restarlas.
            escala = max(abs(valor_actual), abs(valor_anterior))
            diferencia = valor_actual / escala - valor_anterior / escala
            distancia = asegurar_finito(actual - anterior, "La distancia entre aproximaciones")
            if distancia == 0 or diferencia == 0:
                return resultado(actual, valor_actual, False,
                                 "Se agotó la precisión numérica para calcular la secante.")
            desplazamiento = (valor_actual / escala) / diferencia * distancia
            pendiente = asegurar_finito((diferencia / distancia) * escala, "La pendiente secante")
        siguiente = asegurar_finito(actual - desplazamiento, "La siguiente aproximación")
        valor_siguiente = funcion(siguiente)
        error = asegurar_finito(abs(siguiente - actual), "El error aproximado")
        error_relativo = None if siguiente == 0 else error / abs(siguiente) * 100
        polo = polo_entre(funcion, actual, siguiente)
        pasos.append(IteracionAbierta(
            numero, anterior, actual, valor_actual, pendiente, siguiente, valor_siguiente,
            error, error_relativo, polo,
        ))
        if valor_siguiente == 0:
            return resultado(siguiente, valor_siguiente, True, "f(x) = 0 en la precisión de cálculo.")
        if error <= tolerancia and abs(valor_siguiente) <= tolerancia:
            return resultado(siguiente, valor_siguiente, True,
                             "El paso y el residuo absoluto cumplen la tolerancia.")
        if siguiente == actual:
            return resultado(siguiente, valor_siguiente, False,
                             "La aproximación se estancó sin cumplir la tolerancia del residuo.")
        if abs(siguiente) > LIMITE_DIVERGENCIA * max(1.0, abs(x0)):
            return resultado(siguiente, valor_siguiente, False,
                             "Las aproximaciones crecen sin control: el método diverge desde "
                             "este valor inicial. Elige otro más cercano a la raíz.")
        desplazamiento = 1 if metodo == "Secante" else 0
        repetida = _iteracion_repetida(pasos, tolerancia)
        if repetida is not None:
            return resultado(siguiente, valor_siguiente, False,
                             f"Ciclo detectado: x{numero + desplazamiento} repite a "
                             f"x{repetida + desplazamiento} y el método "
                             "oscila sin acercarse a una raíz. Elige otro valor inicial.")
        anterior, valor_anterior = actual, valor_actual
        actual, valor_actual = siguiente, valor_siguiente

    return resultado(actual, valor_actual, False,
                     "Se alcanzó el máximo de iteraciones sin cumplir la tolerancia.")


def _frontera_cercana(funcion, x, paso):
    """Punto fuera del dominio (o polo) a menos de 10 pasos de x: las iteraciones convergen hacia él."""
    radio = 10 * paso
    if not radio > 0:
        return None
    try:
        puntos = discontinuidades(funcion, x - radio, x + radio, 100)
    except (ValueError, OverflowError, ZeroDivisionError):
        return None
    return min((p.x for p in puntos), key=lambda p: abs(p - x), default=None)


def _g(valor):
    return f"{valor:.6g}".replace("-", "−")


def _sub(numero):
    return str(numero).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def _comprobar_derivada(funcion, derivada, x0):
    """Compara la derivada escrita con una diferencia centrada en x0."""
    try:
        escrita = derivada(x0)
        estimada = derivada_numerica(funcion, x0)
    except ValueError:
        return ""
    escala = max(1.0, abs(estimada))
    if abs(escrita - estimada) > 1e-4 * escala:
        return (f"La derivada escrita vale {escrita:.6g} en x0, pero la pendiente estimada de f "
                f"es {estimada:.6g}. Revisa f'(x) o deja el campo vacío para calcularla "
                "automáticamente.")
    return ""


def _iteracion_repetida(pasos, tolerancia):
    """Devuelve el índice de una aproximación anterior que vuelve a aparecer.

    Solo compara con puntos que no son el inmediato anterior: si el método
    converge, el último paso ya habría cumplido la tolerancia.
    """
    if len(pasos) < 2:
        return None
    ultimo = pasos[-1].siguiente
    candidatos = [(0, pasos[0].actual)] + [(p.numero, p.siguiente) for p in pasos[:-2]]
    for indice, valor in candidatos:
        if abs(ultimo - valor) <= max(tolerancia, 1e-12 * abs(valor)) and abs(pasos[-1].valor_siguiente) > tolerancia:
            return indice
    return None
