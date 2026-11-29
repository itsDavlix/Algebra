"""Verifica raíces, fallos numéricos y selección de métodos sin pantalla."""

import math
import unittest

from nucleo.metodosabiertos import METODOS_ABIERTOS, resolver_metodo_abierto


class PruebasMetodosAbiertos(unittest.TestCase):
    def test_raices_conocidas(self):
        for ecuacion, derivada, x0, x1, raiz in (
            ("x^2 = 2", "2*x", 1, 2, math.sqrt(2)),
            ("x^3 - x - 2", "3*x^2 - 1", 1.5, 2, 1.5213797068045676),
            ("cos(x) = x", "-sin(x) - 1", 0.5, 1, 0.7390851332151607),
            ("exp(x) = 2", "exp(x)", 0, 1, math.log(2)),
            ("(x-1)^2", "2*(x-1)", 2, 3, 1),
        ):
            for metodo in METODOS_ABIERTOS:
                with self.subTest(ecuacion=ecuacion, metodo=metodo):
                    r = resolver_metodo_abierto(ecuacion, metodo, x0, x1, derivada, 1e-10)
                    self.assertTrue(r.convergio, r.motivo)
                    self.assertAlmostEqual(r.raiz, raiz, places=8)

    def test_pasos_de_newton_y_secante(self):
        newton = resolver_metodo_abierto("x^2 - 2", "Newton-Raphson", 1,
                                        derivada="2*x", max_iteraciones=2)
        secante = resolver_metodo_abierto("x^2 - 2", "Secante", 1, 2, max_iteraciones=2)
        self.assertEqual(newton.iteraciones[0].siguiente, 1.5)
        self.assertAlmostEqual(newton.iteraciones[1].siguiente, 17/12)
        self.assertAlmostEqual(secante.iteraciones[0].siguiente, 4/3)
        self.assertAlmostEqual(secante.iteraciones[1].siguiente, 1.4)
        self.assertFalse(newton.convergio)
        self.assertFalse(secante.convergio)

    def test_secante_no_requiere_cambio_de_signo_ni_orden(self):
        for x0, x1 in ((2, 3), (3, 2)):
            r = resolver_metodo_abierto("x^2 - 2", "Secante", x0, x1)
            self.assertTrue(r.convergio)
            self.assertAlmostEqual(r.raiz, math.sqrt(2), places=6)

    def test_raices_iniciales(self):
        for metodo, x0, x1 in (("Newton-Raphson", 1, None), ("Secante", 1, 2), ("Secante", 2, 1)):
            r = resolver_metodo_abierto("x-1", metodo, x0, x1, "1")
            self.assertTrue(r.convergio)
            self.assertEqual(r.raiz, 1)
            self.assertEqual(r.iteraciones, ())

    def test_denominadores_nulos(self):
        for metodo, x0, x1, derivada in (("Newton-Raphson", 0, None, "2*x"), ("Secante", -1, 1, "")):
            r = resolver_metodo_abierto("x^2+1", metodo, x0, x1, derivada)
            self.assertFalse(r.convergio)
            self.assertIn("cero", r.motivo)

    def test_ciclo_y_paso_pequeno_no_se_declaran_raices(self):
        ciclo = resolver_metodo_abierto("x^3-2*x+2", "Newton-Raphson", 0,
                                       derivada="3*x^2-2", max_iteraciones=10)
        estancado = resolver_metodo_abierto("x^2+1", "Newton-Raphson", 1, derivada="1e30")
        self.assertFalse(ciclo.convergio)
        self.assertIn("Ciclo detectado: x2 repite a x0", ciclo.motivo)
        self.assertFalse(estancado.convergio)
        self.assertIn("estancó", estancado.motivo)

    def test_validaciones(self):
        base = dict(ecuacion="x^2-2", metodo="Secante", x0=1, x1=2)
        for cambios in (
            dict(metodo="Otro"), dict(x0=float("nan")), dict(x1=float("inf")),
            dict(x1=1), dict(x1=None), dict(tolerancia=0), dict(tolerancia=-1),
            dict(tolerancia=float("nan")), dict(max_iteraciones=0),
            dict(max_iteraciones=1001), dict(max_iteraciones=True), dict(max_iteraciones=2.5),
            dict(ecuacion="__import__('os')"), dict(ecuacion="sqrt(x)", x0=-1),
            dict(metodo="Newton-Raphson", derivada="__import__('os')"),
        ):
            with self.subTest(cambios=cambios), self.assertRaises(ValueError):
                resolver_metodo_abierto(**{**base, **cambios})

    def test_derivada_automatica_y_verificacion(self):
        auto = resolver_metodo_abierto("x^3 - x - 2", "Newton-Raphson", 1.5)
        self.assertTrue(auto.derivada_automatica)
        self.assertEqual(auto.derivada, "3*x^2 - 1")
        self.assertAlmostEqual(auto.raiz, 1.5213797068045676, places=6)
        erronea = resolver_metodo_abierto("x^3 - x - 2", "Newton-Raphson", 1.5, derivada="2*x")
        self.assertIn("Revisa f'(x)", erronea.advertencia)
        correcta = resolver_metodo_abierto("x^3 - x - 2", "Newton-Raphson", 1.5, derivada="3x^2-1")
        self.assertEqual(correcta.advertencia, "")

    def test_divergencia(self):
        r = resolver_metodo_abierto("atan(x)", "Newton-Raphson", 2)
        self.assertFalse(r.convergio)
        self.assertIn("diverge", r.motivo)

    def test_salida_del_dominio_y_desborde(self):
        with self.assertRaises(ValueError):
            resolver_metodo_abierto("log(x)", "Newton-Raphson", 10, derivada="1/x")
        with self.assertRaises(ValueError):
            resolver_metodo_abierto("x^2+1", "Newton-Raphson", 1, derivada="1e-320")


class PruebasPolosEnMetodosAbiertos(unittest.TestCase):
    """Una tangente o secante puede cruzar la asíntota de una función racional."""

    def test_newton_que_cruza_un_polo_lo_avisa(self):
        r = resolver_metodo_abierto("1/(x-1) + x - 3", "Newton-Raphson", 0.8)
        cruces = [p for p in r.iteraciones if p.polo is not None]
        self.assertTrue(cruces)
        self.assertAlmostEqual(cruces[0].polo, 1.0, places=9)
        self.assertIn("asíntota vertical (polo) en x ≈ 1", r.advertencia)
        self.assertIn("puede no ser la que buscabas", r.advertencia)        # convergió, pero en otra rama

    def test_divergencia_por_polo_se_explica(self):
        r = resolver_metodo_abierto("x/(x^2-4) - 1", "Newton-Raphson", 1.5)
        self.assertFalse(r.convergio)
        self.assertIn("x ≈ −2", r.advertencia)

    def test_secante_con_semillas_a_ambos_lados(self):
        r = resolver_metodo_abierto("(x-2)/(x-1)", "Secante", 0, 3)
        self.assertIn("Entre x₀ y x₁ hay una asíntota vertical en x ≈ 1", r.advertencia)

    def test_sin_polos_no_hay_aviso(self):
        for ecuacion, x0 in (("x^2 - 2", 1), ("cos(x) - x", 0.5), ("1/(x-1)^2 - 4", 1.2)):
            with self.subTest(ecuacion=ecuacion):
                r = resolver_metodo_abierto(ecuacion, "Newton-Raphson", x0)
                self.assertFalse(any(p.polo is not None for p in r.iteraciones))
                self.assertNotIn("asíntota", r.advertencia)

    def test_limite_en_punto_fuera_del_dominio_no_es_raiz(self):
        """Ejercicio 47: f(x) → 0 cuando x → 0⁻, pero x = 0 no está en el dominio."""
        for metodo, x0, x1 in (("Newton-Raphson", -2.75, None), ("Secante", -3, -2)):
            with self.subTest(metodo=metodo):
                r = resolver_metodo_abierto("e^(1/x) + 2x / tan(x) = 2", metodo, x0, x1)
                self.assertFalse(r.convergio)
                self.assertIn("x = 0 no pertenece al dominio", r.motivo)
        r = resolver_metodo_abierto("e^(1/x) + 2x / tan(x) = 2", "Newton-Raphson", 1)
        self.assertTrue(r.convergio)                                     # la raíz real ≈ 1.5424 sí se acepta
        self.assertAlmostEqual(r.raiz, 1.542396, places=5)

    def test_polo_se_ubica_aun_en_saltos_enormes(self):
        from nucleo.expresiones import analizar
        from nucleo.metodosabiertos import polo_entre
        self.assertAlmostEqual(polo_entre(analizar("(x + 4)/(x − 1)"), -4565801.72, 22052896850.7), 1.0, places=6)
        self.assertEqual(polo_entre(analizar("e^(1/x) + 2x / tan(x) = 2"), -2, 1), 0.0)

    def test_polo_de_orden_par(self):
        from nucleo.analisis import discontinuidades
        from nucleo.expresiones import analizar
        puntos = discontinuidades(analizar("1/(x-1)^2 - 4"), 0, 3)
        self.assertEqual([(round(p.x, 9), p.tipo) for p in puntos], [(1.0, "polo")])
        for continua in ("sin(x)", "1/(x^2+0.0001)", "e^x"):
            self.assertEqual(discontinuidades(analizar(continua), -5, 5), [], continua)


if __name__ == "__main__":
    unittest.main()
