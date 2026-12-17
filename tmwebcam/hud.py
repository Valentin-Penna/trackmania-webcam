"""Dibujo de la ventana, estilo "A" (todo encima de la imagen de la cámara).

Elegido por Valentin entre tres maquetas (2026-12-16): la imagen ocupa toda la
ventana y encima van el esqueleto de las manos, el volante, la barra de giro,
gas/freno, fps y latencia.

Los textos salen de textos.py (español o inglés, botón ES/EN del panel).
"""

import math

import cv2

from .manos import CONEXIONES
from .textos import tr

# Colores en BGR (OpenCV), sacados de la paleta de las maquetas.
TEAL = (165, 202, 93)        # esqueleto
PUNTO = (238, 245, 225)      # articulaciones
AMBAR = (39, 159, 239)       # volante y giro
AMBAR_CLARO = (117, 199, 250)
VERDE = (89, 196, 151)       # gas
VERDE_OSCURO = (10, 80, 39)
VERDE_TEXTO = (151, 221, 192)
ROJO = (149, 149, 240)       # freno
ROJO_OSCURO = (31, 31, 121)
ROJO_TEXTO = (193, 193, 247)
GRIS = (128, 135, 136)
GRIS_OSCURO = (65, 68, 68)
GRIS_TEXTO = (199, 209, 211)

FUENTE = cv2.FONT_HERSHEY_SIMPLEX
AA = cv2.LINE_AA


def _texto(img, txt, x, y, escala=0.5, color=GRIS_TEXTO, grosor=1, centrado=False, derecha=False):
    (w, h), _ = cv2.getTextSize(txt, FUENTE, escala, grosor)
    if centrado:
        x -= w // 2
    elif derecha:
        x -= w
    cv2.putText(img, txt, (int(x), int(y)), FUENTE, escala, color, grosor, AA)
    return w


def _fondo(img, x1, y1, x2, y2, alfa=0.45):
    """Oscurece una franja para que el texto se lea sobre cualquier imagen."""
    h, w = img.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
    zona = img[y1:y2, x1:x2]
    img[y1:y2, x1:x2] = cv2.addWeighted(zona, 1 - alfa, zona * 0, alfa, 0)


def _circulo_discontinuo(img, centro, radio, color, segmentos=24):
    paso = 360 / segmentos
    for i in range(0, segmentos, 2):
        cv2.ellipse(img, centro, (radio, radio), 0, i * paso, (i + 1) * paso, color, 2, AA)


def dibujar_manos(img, manos):
    for mano in manos:
        p = mano.puntos.astype(int)
        for a, b in CONEXIONES:
            cv2.line(img, tuple(p[a]), tuple(p[b]), TEAL, 2, AA)
        for x, y in p:
            cv2.circle(img, (x, y), 3, PUNTO, -1, AA)


def dibujar_hud(img, manos, estado, fps, latencia_ms, control=None):
    alto, ancho = img.shape[:2]
    dibujar_manos(img, manos)

    # --- Volante: círculo discontinuo + línea entre palmas + ángulo ---
    if estado.manos_ok and estado.centros is not None:
        ci, cd = (tuple(map(int, c)) for c in estado.centros)
        centro = ((ci[0] + cd[0]) // 2, (ci[1] + cd[1]) // 2)
        radio = int(math.dist(ci, cd) / 2)
        _circulo_discontinuo(img, centro, radio, AMBAR)
        cv2.line(img, ci, cd, AMBAR, 3, AA)
        txt = f"{estado.angulo:+.0f}"
        w = _texto(img, txt, centro[0], centro[1] - radio - 12, 0.7, AMBAR_CLARO, 2, centrado=True)
        cv2.circle(img, (centro[0] + w // 2 + 5, centro[1] - radio - 26), 3, AMBAR_CLARO, 1, AA)
        # Apertura de cada mano bajo su palma: sirve para ajustar los umbrales.
        for c, a in zip((ci, cd), estado.aperturas):
            _texto(img, f"{a * 100:.0f}%", c[0], c[1] + 40, 0.45, PUNTO, 1, centrado=True)

    # --- Arriba: fps y latencia a la izquierda, estado a la derecha ---
    _fondo(img, 0, 0, ancho, 40)
    # Retraso total siempre a la vista (pedido por Valentin, 2026-12-17),
    # aunque el panel esté en la pestaña de ajustes.
    _texto(img, f"{tr('retraso')} {latencia_ms:3.0f} ms  |  {fps:4.1f} fps", 14, 26, 0.55)
    # Estado: sin manos (rojo) > mando activado (verde) > desactivado (gris).
    if not estado.manos_ok:
        fondo, color, txt = ROJO_OSCURO, ROJO_TEXTO, tr("sin_manos")
    elif control is not None and control.activo:
        fondo, color, txt = VERDE_OSCURO, VERDE_TEXTO, tr("mando_on")
    elif control is not None:
        fondo, color, txt = GRIS_OSCURO, GRIS_TEXTO, tr("mando_off")
    else:
        fondo, color, txt = VERDE_OSCURO, VERDE_TEXTO, tr("dos_manos")
    (w, _), _ = cv2.getTextSize(txt, FUENTE, 0.5, 1)
    cv2.rectangle(img, (ancho - w - 34, 8), (ancho - 12, 32), fondo, -1)
    _texto(img, txt, ancho - w - 23, 26, 0.5, color)

    # --- Abajo: barra de giro (desde el centro) y gas / freno ---
    _fondo(img, 0, alto - 70, ancho, alto)
    x0, x1, yb = int(ancho * 0.19), int(ancho * 0.81), alto - 56
    medio = (x0 + x1) // 2
    cv2.rectangle(img, (x0, yb), (x1, yb + 10), GRIS_OSCURO, -1)
    fin = int(medio + estado.giro * (x1 - x0) / 2)
    if fin != medio:
        cv2.rectangle(img, (min(medio, fin), yb), (max(medio, fin), yb + 10), AMBAR, -1)
    cv2.line(img, (medio, yb - 4), (medio, yb + 14), PUNTO, 1)

    gas, freno = estado.gas, estado.freno
    ytxt = alto - 18
    w = _texto(img, tr("gas"), x0, ytxt, 0.55, VERDE if gas else GRIS)
    for i in range(5):
        x = x0 + w + 10 + i * 14
        cv2.rectangle(img, (x, ytxt - 11), (x + 10, ytxt - 1), VERDE if gas else GRIS, -1 if gas else 1)
    w = _texto(img, tr("freno"), x1, ytxt, 0.55, ROJO if freno else GRIS, derecha=True)
    for i in range(5):
        x = x1 - w - 20 - i * 14
        cv2.rectangle(img, (x, ytxt - 11), (x + 10, ytxt - 1), ROJO if freno else GRIS, -1 if freno else 1)

    # Gesto de activar/desactivar: línea discontinua de la zona de arriba y,
    # con las dos manos encima, un círculo que se va llenando (ver control.py).
    if control is not None:
        yz = int(control.ajustes.altura_activar * alto)
        for x in range(0, ancho, 24):
            cv2.line(img, (x, yz), (x + 12, yz), VERDE if control.arriba else GRIS, 1, AA)
        accion = tr("desactivar") if control.activo else tr("activar")
        _texto(img, tr("linea_activar").format(accion), ancho - 12, yz - 6, 0.45,
               VERDE if control.arriba else GRIS_TEXTO, derecha=True)
        if control.arriba and estado.centros is not None:
            c = tuple(int(v) for v in (estado.centros[0] + estado.centros[1]) / 2)
            c = (c[0], max(c[1], yz + 60))
            cv2.circle(img, c, 40, GRIS_OSCURO, 6, AA)
            if control.progreso > 0:
                cv2.ellipse(img, c, (40, 40), -90, 0, 360 * control.progreso, VERDE, 6, AA)

    # Aplauso → reiniciar: círculo en el sitio donde se juntaron las manos.
    if control is not None and control.juntas and control.centro_juntas is not None:
        c = tuple(int(v) for v in control.centro_juntas)
        cv2.circle(img, c, 40, GRIS_OSCURO, 6, AA)
        if control.progreso_r > 0:
            cv2.ellipse(img, c, (40, 40), -90, 0, 360 * control.progreso_r, AMBAR, 6, AA)
        _texto(img, tr("reiniciar"), c[0], c[1] + 64, 0.55, AMBAR_CLARO, 1, centrado=True)

    # Borde rojo si no hay manos: se ve de reojo sin leer nada.
    if not estado.manos_ok:
        cv2.rectangle(img, (0, 0), (ancho - 1, alto - 1), ROJO_OSCURO, 6)
    return img
