"""Panel fijo a la derecha de la imagen, con dos pestañas.

- "Retraso" (2026-12-17, maqueta B elegida por Valentin con el total bien
  visible): retraso total grande, barra por etapas, lista de etapas (medida
  o calculada, ver estadisticas.py) y gráfica del total en los últimos 10 s.
- "Ajustes" (2026-12-16, opción 3 de las maquetas): deslizadores; clic o
  arrastrar cambia el valor al momento y al soltar se guarda en ajustes.json.

Además (2026-12-17): botón ES/EN para cambiar el idioma al momento y un botón
"!" en cada etapa y cada ajuste que, con el ratón encima, abre un globo con
la explicación (textos.py). El globo se pinta encima de toda la ventana
(dibujar_globo) para que pueda ser más ancho que el panel.

Se pinta con OpenCV en la misma ventana que la cámara y se maneja con el ratón.
"""

import cv2
import numpy as np

from . import textos
from .ajustes import DE_CAMARA, LISTA
from .estadisticas import ETAPAS
from .teclas import desde_opencv, etiqueta
from .textos import tr

ANCHO = 340
FONDO = (30, 31, 31)
FONDO_CAJA = (42, 44, 44)
FONDO_GLOBO = (52, 55, 56)
GRIS = (128, 135, 136)
GRIS_OSCURO = (90, 94, 95)
TEXTO = (199, 209, 211)
AMBAR = (39, 159, 239)
AMBAR_CLARO = (117, 199, 250)
AMBAR_OSCURO = (6, 56, 99)
BLANCO = (232, 239, 241)
FUENTE = cv2.FONT_HERSHEY_SIMPLEX
AA = cv2.LINE_AA
MARGEN = 18

# Color de cada etapa (BGR), los mismos de la maqueta: morados = cámara
# calculada, verdes = cámara medida, gris = cola, ámbar = detección.
COLORES = {
    "espera": (221, 119, 127),
    "exposicion": (236, 169, 175),
    "usb": (165, 202, 93),
    "descomprimir": (203, 225, 159),
    "cola": (128, 135, 136),
    "deteccion": (39, 159, 239),
    "mando": (123, 153, 240),
}

ALTO_PESTANAS = 44
# Pestañas y botón de idioma en la barra de arriba (x dentro del panel).
# Tres pestañas desde el 2026-12-17 (se añadió "Controles").
# Pestañas algo más estrechas desde que hay botón de cerrar (2026-12-17).
PESTANAS = [("pestana_retraso", 8, 82), ("pestana_ajustes", 86, 160),
            ("pestana_controles", 164, 240)]
IDIOMA_X1, IDIOMA_X2 = 246, 300
# Botón "×" para cerrar la app: en Hyprland la ventana no tiene barra con
# botón de cerrar, y así no hace falta acordarse de Q o Esc.
CERRAR_X1, CERRAR_X2 = 306, ANCHO - 8
ROJO = (70, 70, 200)

# Ajustes: geometría de los deslizadores.
Y0_AJUSTES = 64
ALTO_FILA = 44   # 9 deslizadores caben en 480 px
ZONA_CLIC = 14   # píxeles por encima/debajo de la barra que cuentan como clic

# Botón "!": radio del dibujo y de la zona donde el ratón lo activa.
RADIO_INFO = 8
ZONA_INFO = 12
X_INFO = ANCHO - MARGEN - RADIO_INFO   # columna de botones "!"
ANCHO_GLOBO = 380

# Pestaña Controles (2026-12-17): (acción, y de la fila, ajuste con la tecla,
# ajuste del gesto invertible). Girar y activar solo se explican.
FILAS_CONTROLES = [
    ("gas", 62, "tecla_gas", "gas_mano_cerrada"),
    ("freno", 136, "tecla_freno", "freno_mano_abierta"),
    ("reiniciar", 210, "tecla_reiniciar", None),
    ("girar", 270, None, None),
    ("activar", 330, None, None),
]
CAJA_TECLA = (190, X_INFO - RADIO_INFO - 10)   # x de la caja de la tecla
# Botón Optimizar en la pestaña Retraso (x1, y1, x2, y2 dentro del panel),
# a la altura del título de la gráfica.
BOTON_OPTIMIZAR = (ANCHO - MARGEN - 2 * RADIO_INFO - 120, 296, ANCHO - MARGEN - 2 * RADIO_INFO - 8, 320)


def _texto(img, txt, x, y, escala=0.45, color=TEXTO, grosor=1, derecha=False, centrado=False):
    (w, _), _ = cv2.getTextSize(txt, FUENTE, escala, grosor)
    if derecha:
        x -= w
    elif centrado:
        x -= w // 2
    cv2.putText(img, txt, (int(x), int(y)), FUENTE, escala, color, grosor, AA)
    return w


def _partir(txt, ancho, escala):
    """Parte un texto en líneas que quepan en `ancho` píxeles."""
    lineas, actual = [], ""
    for palabra in txt.split():
        prueba = f"{actual} {palabra}".strip()
        if cv2.getTextSize(prueba, FUENTE, escala, 1)[0][0] <= ancho or not actual:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


class Panel:
    def __init__(self, ajustes, estadisticas, x0, al_cambiar_camara=None, al_optimizar=None):
        self.ajustes = ajustes
        # Botón Optimizar (optimizar.py): empieza o cancela. `optimizando` lo
        # pone __main__.py en cada fotograma para cambiar el texto del botón.
        self.al_optimizar = al_optimizar
        self.optimizando = False
        # Se llama al soltar exposición o ganancia, para mandarlas a la cámara.
        self.al_cambiar_camara = al_cambiar_camara
        self.stats = estadisticas
        self.x0 = x0          # dónde empieza el panel dentro de la ventana
        self.pestana = 0      # empieza en "Retraso"
        self._arrastrando = None
        self._raton = (-1, -1)  # última posición del ratón (para los globos)
        # Botones "!" pintados en el último fotograma: (x, y) en la ventana,
        # título y explicación. Se rellena al dibujar.
        self._infos = []
        # Pestaña Controles: ajuste cuya tecla se está eligiendo (o None) y
        # aviso si la tecla pulsada no vale.
        self.capturando = None
        self._aviso = None
        # Lo pone a True el botón "×"; __main__.py lo mira y sale del bucle.
        self.cerrar = False

    # ------------------------------------------------------------- ratón
    def _barra(self, i):
        """(x inicio, x fin, y) de la barra del ajuste i, en coordenadas de la ventana."""
        y = Y0_AJUSTES + i * ALTO_FILA + 26
        return self.x0 + MARGEN, self.x0 + ANCHO - MARGEN, y

    def _poner(self, i, x):
        a = LISTA[i]
        x1, x2, _ = self._barra(i)
        frac = min(1.0, max(0.0, (x - x1) / (x2 - x1)))
        v = a.minimo + frac * (a.maximo - a.minimo)
        v = round(round(v / a.paso) * a.paso, 4)  # al paso (y sin decimales raros)
        # El giro mínimo siempre por debajo del máximo (si no, no giraría nunca).
        if a.campo == "giro_minimo":
            v = min(v, self.ajustes.giro_maximo - 1)
        if a.campo == "giro_maximo":
            v = max(v, self.ajustes.giro_minimo + 1)
        setattr(self.ajustes, a.campo, v)

    def _cambiar_idioma(self):
        textos.idioma = "en" if textos.idioma == "es" else "es"
        self.ajustes.idioma = textos.idioma
        self.ajustes.guardar()

    def raton(self, evento, x, y, flags, _param=None):
        self._raton = (x, y)
        if evento == cv2.EVENT_LBUTTONDOWN:
            if x >= self.x0 and y < ALTO_PESTANAS:
                xp = x - self.x0
                if xp >= CERRAR_X1:
                    self.cerrar = True
                elif xp >= IDIOMA_X1:
                    self._cambiar_idioma()
                else:
                    self.pestana = sum(xp >= x1 for _, x1, _ in PESTANAS[1:])
                    self.capturando = None
                return
            if self.pestana == 2:
                self._clic_controles(x - self.x0, y, derecho=False)
                return
            if self.pestana == 0:
                bx1, by1, bx2, by2 = BOTON_OPTIMIZAR
                if (self.al_optimizar and bx1 <= x - self.x0 <= bx2 and by1 <= y <= by2):
                    self.al_optimizar()
                return
            for i in range(len(LISTA)):
                x1, x2, yb = self._barra(i)
                if x1 - 8 <= x <= x2 + 8 and abs(y - yb) <= ZONA_CLIC:
                    self._arrastrando = i
                    self._poner(i, x)
                    break
        elif evento == cv2.EVENT_RBUTTONDOWN and self.pestana == 2:
            self._clic_controles(x - self.x0, y, derecho=True)
        elif evento == cv2.EVENT_MOUSEMOVE and self._arrastrando is not None:
            self._poner(self._arrastrando, x)
        elif evento == cv2.EVENT_LBUTTONUP and self._arrastrando is not None:
            campo = LISTA[self._arrastrando].campo
            self._arrastrando = None
            self.ajustes.guardar()
            if campo in DE_CAMARA and self.al_cambiar_camara:
                self.al_cambiar_camara()

    # ------------------------------------------------------------- controles
    def _clic_controles(self, x, y, derecho):
        """Clic en la pestaña Controles (x, y dentro del panel)."""
        self._aviso = None
        for _, yf, campo_tecla, campo_gesto in FILAS_CONTROLES:
            if campo_tecla and CAJA_TECLA[0] <= x <= CAJA_TECLA[1] and yf - 6 <= y <= yf + 20:
                if derecho:   # la de siempre
                    self._poner_tecla(campo_tecla, getattr(type(self.ajustes), campo_tecla))
                else:
                    self.capturando = campo_tecla
                return
            if campo_gesto and not derecho and MARGEN <= x <= ANCHO - MARGEN \
                    and yf + 28 <= y <= yf + 56:
                setattr(self.ajustes, campo_gesto, not getattr(self.ajustes, campo_gesto))
                self.ajustes.guardar()
                return
        self.capturando = None

    def _poner_tecla(self, campo, nombre):
        """Pone la tecla si ninguna otra acción la usa ya (si no, avisa)."""
        for accion, _, otro, _ in FILAS_CONTROLES:
            if otro and otro != campo and getattr(self.ajustes, otro) == nombre:
                self._aviso = tr("tecla_usada").format(textos.control(accion)[0])
                return
        setattr(self.ajustes, campo, nombre)
        self.ajustes.guardar()
        self.capturando = None

    def tecla(self, codigo):
        """Tecla pulsada en la ventana. True si era para elegir una tecla
        (entonces no cuenta como atajo: ni Q cierra ni C activa)."""
        if self.capturando is None or codigo == -1:
            return False
        if codigo == 27:   # Esc: cancelar
            self.capturando, self._aviso = None, None
            return True
        nombre = desde_opencv(codigo)
        if nombre is None:
            self._aviso = tr("tecla_no_vale")
        else:
            self._aviso = None
            self._poner_tecla(self.capturando, nombre)
        return True

    # ------------------------------------------------------------- dibujo
    def _info(self, img, x, y, titulo, explicacion):
        """Botón "!" en (x, y) del panel; se apunta para el globo."""
        xv = self.x0 + x
        encima = (xv - self._raton[0]) ** 2 + (y - self._raton[1]) ** 2 <= ZONA_INFO ** 2
        color = AMBAR_CLARO if encima else GRIS
        cv2.circle(img, (x, y), RADIO_INFO, color, 1, AA)
        _texto(img, "!", x, y + 5, 0.42, color, 1, centrado=True)
        self._infos.append((xv, y, titulo, explicacion))

    def dibujar(self, alto):
        self._infos = []
        img = np.full((alto, ANCHO, 3), FONDO, np.uint8)
        for i, (clave, x1, x2) in enumerate(PESTANAS):
            activa = i == self.pestana
            if activa:
                cv2.rectangle(img, (x1, 8), (x2, 36), AMBAR_OSCURO, -1)
            _texto(img, tr(clave), (x1 + x2) // 2, 28, 0.45,
                   AMBAR_CLARO if activa else GRIS, centrado=True)
        # Botón de idioma: "ES  EN" con el actual resaltado.
        cv2.rectangle(img, (IDIOMA_X1, 8), (IDIOMA_X2, 36), GRIS_OSCURO, 1)
        medio = (IDIOMA_X1 + IDIOMA_X2) // 2
        for codigo, cx in (("es", (IDIOMA_X1 + medio) // 2), ("en", (medio + IDIOMA_X2) // 2)):
            actual = textos.idioma == codigo
            _texto(img, codigo.upper(), cx, 27, 0.45, AMBAR_CLARO if actual else GRIS_OSCURO,
                   2 if actual else 1, centrado=True)
        # Botón cerrar: una "×" de dos rayas; se pinta en rojo con el ratón encima.
        mx, my = self._raton[0] - self.x0, self._raton[1]
        encima = CERRAR_X1 <= mx <= CERRAR_X2 and 8 <= my <= 36
        cv2.rectangle(img, (CERRAR_X1, 8), (CERRAR_X2, 36), ROJO if encima else GRIS_OSCURO,
                      -1 if encima else 1)
        cx, cy = (CERRAR_X1 + CERRAR_X2) // 2, 22
        color = BLANCO if encima else GRIS
        cv2.line(img, (cx - 6, cy - 6), (cx + 6, cy + 6), color, 2, cv2.LINE_AA)
        cv2.line(img, (cx - 6, cy + 6), (cx + 6, cy - 6), color, 2, cv2.LINE_AA)
        if self.pestana == 0:
            self._dibujar_retraso(img, alto)
        elif self.pestana == 1:
            self._dibujar_ajustes(img, alto)
        else:
            self._dibujar_controles(img, alto)
        return img

    def _dibujar_controles(self, img, alto):
        a = self.ajustes
        for accion, yf, campo_tecla, campo_gesto in FILAS_CONTROLES:
            nombre, explicacion = textos.control(accion)
            _texto(img, nombre, MARGEN, yf + 12, 0.45, TEXTO)
            self._info(img, X_INFO, yf + 7, nombre, explicacion)
            if campo_tecla:
                # Caja con la tecla; ámbar mientras espera que se pulse una.
                x1, x2 = CAJA_TECLA
                eligiendo = self.capturando == campo_tecla
                cv2.rectangle(img, (x1, yf - 6), (x2, yf + 20),
                              AMBAR_OSCURO if eligiendo else FONDO_CAJA, -1)
                cv2.rectangle(img, (x1, yf - 6), (x2, yf + 20),
                              AMBAR if eligiendo else GRIS_OSCURO, 1)
                txt = tr("pulsa_tecla") if eligiendo else etiqueta(getattr(a, campo_tecla))
                _texto(img, txt, (x1 + x2) // 2, yf + 12, 0.42 if eligiendo else 0.5,
                       AMBAR_CLARO, centrado=True)
            if campo_gesto:
                # Recuadro del gesto: clic para invertirlo.
                if accion == "gas":
                    txt = tr("gas_cerrada") if a.gas_mano_cerrada else tr("gas_abierta")
                else:
                    txt = tr("freno_abierta") if a.freno_mano_abierta else tr("freno_cerrada")
                cv2.rectangle(img, (MARGEN, yf + 28), (ANCHO - MARGEN, yf + 56), GRIS_OSCURO, 1)
                _texto(img, txt, ANCHO // 2, yf + 47, 0.42, AMBAR, centrado=True)
            else:
                gesto = {"reiniciar": tr("gesto_reiniciar").format(textos.numero(a.tiempo_aplauso, 1)),
                         "girar": tr("gesto_girar"), "activar": tr("gesto_activar")}[accion]
                _texto(img, gesto, MARGEN, yf + 36, 0.4, GRIS)
        if self._aviso:
            _texto(img, self._aviso, MARGEN, alto - 50, 0.42, AMBAR_CLARO)
        _texto(img, tr("pie_controles_1"), MARGEN, alto - 30, 0.38, GRIS)
        _texto(img, tr("pie_controles_2"), MARGEN, alto - 12, 0.38, GRIS)

    def _dibujar_retraso(self, img, alto):
        s = self.stats
        nombre, explicacion = textos.etapa("total")
        w = _texto(img, tr("retraso_total"), MARGEN, 66, 0.45, GRIS)
        self._info(img, MARGEN + w + 16, 61, nombre, explicacion)
        _texto(img, f"{s.total:.0f} ms", MARGEN, 104, 1.1, BLANCO, 2)
        _texto(img, tr("sin_juego"), ANCHO - MARGEN, 100, 0.38, GRIS, derecha=True)

        # Barra apilada: cada etapa con su parte del total.
        x, ancho_barra, y = MARGEN, ANCHO - 2 * MARGEN, 116
        for clave, _, _ in ETAPAS:
            v = s.ms[clave]
            if v and s.total > 0:
                w = ancho_barra * v / s.total
                cv2.rectangle(img, (int(x), y), (int(x + w) - 1, y + 10), COLORES[clave], -1)
                x += w

        # Lista de etapas: color, nombre, medido/calculado, valor y botón "!".
        for i, (clave, _, medido) in enumerate(ETAPAS):
            yf = 152 + i * 22
            nombre, explicacion = textos.etapa(clave)
            cv2.rectangle(img, (MARGEN, yf - 9), (MARGEN + 9, yf), COLORES[clave], -1)
            _texto(img, nombre, MARGEN + 16, yf, 0.42)
            _texto(img, tr("medido") if medido else tr("calculado"), 236, yf, 0.33,
                   GRIS_OSCURO, derecha=True)
            v = s.ms[clave]
            # Exposición automática: no se sabe cuánto dura.
            if clave == "exposicion" and v is None:
                txt = tr("auto")
            else:
                txt = "-" if v is None else f"{textos.numero(v, 1)} ms"
            _texto(img, txt, X_INFO - RADIO_INFO - 8, yf, 0.42, AMBAR, derecha=True)
            self._info(img, X_INFO, yf - 4, nombre, explicacion)

        # Botón Optimizar (o Cancelar mientras está optimizando) y su "!".
        bx1, by1, bx2, by2 = BOTON_OPTIMIZAR
        cv2.rectangle(img, (bx1, by1), (bx2, by2), AMBAR_OSCURO, -1)
        _texto(img, tr("cancelar") if self.optimizando else tr("optimizar"),
               (bx1 + bx2) // 2, by2 - 7, 0.45, AMBAR_CLARO, centrado=True)
        self._info(img, X_INFO, (by1 + by2) // 2, *tr("optimizar_info"))

        # Gráfica del total en los últimos 10 s.
        _texto(img, tr("grafica"), MARGEN, 312, 0.4, GRIS)
        gx1, gy1, gx2, gy2 = MARGEN, 322, ANCHO - MARGEN, alto - 14
        cv2.rectangle(img, (gx1, gy1), (gx2, gy2), FONDO_CAJA, -1)
        valores = [v for _, v in s.historial]
        # Escala: al menos 60 ms y redondeada a 20 para que sea fácil de leer.
        tope = max(60.0, 20 * np.ceil(max(valores, default=0) / 20))
        for ref in (tope / 2, tope):
            yr = int(gy2 - (gy2 - gy1) * ref / tope)
            cv2.line(img, (gx1, yr), (gx2, yr), GRIS_OSCURO, 1)
            _texto(img, f"{ref:.0f}", gx1 + 4, yr + 12, 0.33, GRIS)
        if len(s.historial) > 1:
            t_fin = s.historial[-1][0]
            puntos = [
                (int(gx2 - (gx2 - gx1) * (t_fin - t) / 10.0),
                 int(gy2 - (gy2 - gy1) * min(v, tope) / tope))
                for t, v in s.historial
            ]
            cv2.polylines(img, [np.array(puntos, np.int32)], False, AMBAR, 2, AA)

    def _dibujar_ajustes(self, img, alto):
        for i, a in enumerate(LISTA):
            y = Y0_AJUSTES + i * ALTO_FILA
            nombre, unidad, explicacion = textos.ajuste(a.campo)
            v = getattr(self.ajustes, a.campo) * a.escala
            activo = self._arrastrando == i
            # Nombre a la izquierda y, en la misma línea, valor y botón "!".
            _texto(img, nombre, MARGEN, y + 12, 0.42)
            if a.campo == "resolucion":
                valor = f"{v:.0f}×{v * 3 / 4:.0f}"
            else:
                valor = f"{textos.numero(v, a.decimales)} {unidad}".strip()
            _texto(img, valor,
                   X_INFO - RADIO_INFO - 8, y + 12, 0.45,
                   AMBAR_CLARO if activo else AMBAR, derecha=True)
            self._info(img, X_INFO, y + 8, nombre, explicacion)
            x1, x2, yb = self._barra(i)
            x1, x2 = x1 - self.x0, x2 - self.x0
            frac = (getattr(self.ajustes, a.campo) - a.minimo) / (a.maximo - a.minimo)
            xm = int(x1 + frac * (x2 - x1))
            cv2.rectangle(img, (x1, yb - 2), (x2, yb + 2), GRIS_OSCURO, -1)
            cv2.rectangle(img, (x1, yb - 2), (xm, yb + 2), AMBAR, -1)
            cv2.circle(img, (xm, yb), 8 if activo else 7, BLANCO, -1, AA)
        _texto(img, tr("pie_ajustes"), MARGEN, alto - 12, 0.38, GRIS)

    def dibujar_globo(self, ventana):
        """Si el ratón está sobre un "!", pinta su explicación en la ventana.

        Va a la izquierda del botón, encima de la imagen de la cámara si hace
        falta, porque el panel es más estrecho que el globo.
        """
        mx, my = self._raton
        for x, y, titulo, explicacion in self._infos:
            if (x - mx) ** 2 + (y - my) ** 2 > ZONA_INFO ** 2:
                continue
            lineas = _partir(explicacion, ANCHO_GLOBO - 28, 0.42)
            alto_globo = 44 + 19 * len(lineas)
            x2 = x - RADIO_INFO - 10
            x1 = max(0, x2 - ANCHO_GLOBO)
            y1 = min(max(0, y - 16), ventana.shape[0] - alto_globo - 4)
            cv2.rectangle(ventana, (x1, y1), (x2, y1 + alto_globo), FONDO_GLOBO, -1)
            cv2.rectangle(ventana, (x1, y1), (x2, y1 + alto_globo), AMBAR, 1)
            _texto(ventana, titulo, x1 + 14, y1 + 24, 0.48, AMBAR_CLARO)
            for i, linea in enumerate(lineas):
                _texto(ventana, linea, x1 + 14, y1 + 48 + 19 * i, 0.42, TEXTO)
            return
