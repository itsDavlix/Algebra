
import tkinter as tk
from tkinter import ttk

from interfaz.estilos import PALETA, fuente as tipografia


# Actualiza áreas de salida que pueden estar bloqueadas para edición.
def mostrar_texto(caja, texto):
    """Reemplaza de forma segura el contenido de un Text usado como salida."""
    estado_anterior = str(caja.cget("state"))
    if estado_anterior == "disabled":
        caja.configure(state="normal")
    caja.delete("1.0", "end")
    caja.insert("1.0", texto)
    if getattr(caja, "resultado_destacado", False) is True:
        _marcar_resultado(caja, texto)
    caja.see("1.0")
    if estado_anterior == "disabled":
        caja.configure(state="disabled")


def _marcar_resultado(caja, texto):
    """Distingue la respuesta inicial de sus explicaciones sin alterar el texto."""
    lineas = texto.splitlines()
    if lineas and lineas[0].startswith(("RESPUESTA", "SIN CONVERGENCIA", "SIN SOLUCIÓN", "NO SE PUDO")):
        fin = next((i for i, linea in enumerate(lineas) if not linea.strip()), len(lineas))
        etiqueta = "respuesta" if lineas[0].startswith("RESPUESTA") else "advertencia"
        caja.tag_add(etiqueta, "1.0", f"{fin + 1}.0")
        for indice, linea in enumerate(lineas[:fin], 1):
            if linea.startswith("x ≈"):
                caja.tag_add("valor_raiz", f"{indice}.0", f"{indice}.end")
    for indice, linea in enumerate(lineas, 1):
        if linea.startswith(("COMPROBACIÓN", "EXPLICACIÓN", "DATOS", "FÓRMULA", "ITERACIÓN", "PASO ")):
            caja.tag_add("seccion", f"{indice}.0", f"{indice}.end")
        elif linea.startswith("AVISO:"):
            caja.tag_add("advertencia", f"{indice}.0", f"{indice}.end")


def crear_area_resultado(padre, alto=10, fuente=("TkFixedFont", 11), destacado=False):
    """Crea un widget Text de solo salida, con barra de desplazamiento vertical."""
    marco = ttk.Frame(padre)
    marco.columnconfigure(0, weight=1)
    marco.rowconfigure(0, weight=1)

    texto = tk.Text(
        marco, width=52, height=alto, wrap="word", font=fuente, state="disabled",
    )
    if destacado:
        texto.resultado_destacado = True
        texto.configure(padx=12, pady=10, spacing1=2, spacing3=4, relief="flat")
        texto.tag_configure("respuesta", font=tipografia(12, "bold", mono=True),
                            background=PALETA["acento_suave"], foreground=PALETA["texto"])
        texto.tag_configure("advertencia", font=tipografia(11, "bold", mono=True),
                            background=PALETA["error_suave"], foreground=PALETA["error"])
        texto.tag_configure("valor_raiz", font=tipografia(16, "bold", mono=True))
        texto.tag_configure("seccion", font=tipografia(11, "bold"), foreground=PALETA["acento_hover"],
                            spacing1=12, spacing3=6)
    texto.configure(background=PALETA["campo"], foreground=PALETA["texto"],
                    highlightbackground=PALETA["borde"], highlightcolor=PALETA["acento"])
    barra = ttk.Scrollbar(marco, orient="vertical", command=texto.yview)
    texto.configure(yscrollcommand=barra.set)
    texto.grid(row=0, column=0, sticky="nsew")
    barra.grid(row=0, column=1, sticky="ns")
    return marco, texto


def colocar_flotante(capa, widget, separacion=6):
    """Muestra `capa` (hija de la ventana principal) justo debajo de `widget`, dentro de la ventana.

    Las ayudas y sugerencias son capas de la propia ventana (place), no ventanas aparte: así
    nunca aparecen en otro escritorio de macOS cuando la calculadora está en pantalla completa,
    ni detrás de ella en Windows. Si no caben debajo, se muestran encima; nunca salen del borde.
    """
    ventana = capa.master
    capa.update_idletasks()
    ancho, alto = capa.winfo_reqwidth(), capa.winfo_reqheight()
    x = widget.winfo_rootx() - ventana.winfo_rootx()
    y = widget.winfo_rooty() - ventana.winfo_rooty() + widget.winfo_height() + separacion
    limite_x, limite_y = ventana.winfo_width(), ventana.winfo_height()
    if y + alto > limite_y:                                   # sin espacio debajo: encima del widget
        y = widget.winfo_rooty() - ventana.winfo_rooty() - alto - separacion
    x = max(4, min(x, limite_x - ancho - 4))
    y = max(4, y)
    capa.place(x=x, y=y)
    capa.lift()


class AyudaEmergente:
    """Ayuda emergente (tooltip) al pasar el cursor; es una capa dentro de la ventana principal."""

    def __init__(self, widget, texto):
        self.widget = widget
        self.texto = texto
        self.ventana = None
        widget.bind("<Enter>", self._mostrar, add="+")
        widget.bind("<Leave>", self._ocultar, add="+")

    def _mostrar(self, _evento=None):
        if self.ventana or not self.texto:
            return
        try:
            principal = self.widget.winfo_toplevel()
        except tk.TclError:
            return
        self.ventana = tk.Frame(principal, background=PALETA["borde_fuerte"])
        self.ventana.colores_propios = True
        etiqueta = tk.Label(
            self.ventana, text=self.texto, justify="left", padx=8, pady=4,
            background=PALETA["tarjeta"], foreground=PALETA["texto"], font=tipografia(9),
        )
        etiqueta.colores_propios = True
        etiqueta.pack(padx=1, pady=1)
        colocar_flotante(self.ventana, self.widget)

    def _ocultar(self, _evento=None):
        if self.ventana:
            try:
                self.ventana.destroy()
            except tk.TclError:
                pass
            self.ventana = None
