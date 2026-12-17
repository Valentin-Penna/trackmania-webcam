"""Teclas que se pueden elegir en la pestaña "Controles" (2026-12-17).

Se guardan en ajustes.json con su nombre de evdev ("KEY_W"), que es lo que
usa el teclado virtual (mando.py). Para el freno vale también "LT": el
gatillo izquierdo del mando virtual (lo que se usaba hasta ahora).

Para elegir una tecla se hace clic en el recuadro y se pulsa en la ventana:
OpenCV da el código con cv2.waitKeyEx (ASCII para letras, números, espacio…
y los "keysym" de X11/xkb para flechas y especiales) y aquí se traduce.
"""

from evdev import ecodes

from .textos import tr

LT = "LT"
POSIBLES = (
    [f"KEY_{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"]
    + ["KEY_SPACE", "KEY_ENTER", "KEY_BACKSPACE", "KEY_TAB", "KEY_DELETE",
       "KEY_UP", "KEY_DOWN", "KEY_LEFT", "KEY_RIGHT", "KEY_LEFTSHIFT", "KEY_LEFTCTRL"]
)

# Códigos de cv2.waitKeyEx que no son una letra o un número.
_ESPECIALES = {
    32: "KEY_SPACE", 13: "KEY_ENTER", 10: "KEY_ENTER", 8: "KEY_BACKSPACE", 9: "KEY_TAB",
    # keysym de X11/xkb (los que da OpenCV con Qt o GTK en Linux)
    0xFF51: "KEY_LEFT", 0xFF52: "KEY_UP", 0xFF53: "KEY_RIGHT", 0xFF54: "KEY_DOWN",
    0xFFFF: "KEY_DELETE", 0xFF08: "KEY_BACKSPACE", 0xFF0D: "KEY_ENTER", 0xFF09: "KEY_TAB",
    0xFFE1: "KEY_LEFTSHIFT", 0xFFE3: "KEY_LEFTCTRL",
    # códigos de Qt, por si alguna versión los da tal cual
    0x01000012: "KEY_LEFT", 0x01000013: "KEY_UP", 0x01000014: "KEY_RIGHT",
    0x01000015: "KEY_DOWN", 0x01000007: "KEY_DELETE", 0x01000003: "KEY_BACKSPACE",
    0x01000004: "KEY_ENTER", 0x01000001: "KEY_TAB", 0x01000020: "KEY_LEFTSHIFT",
    0x01000021: "KEY_LEFTCTRL",
}


def desde_opencv(codigo):
    """Nombre evdev de la tecla pulsada en la ventana, o None si no vale."""
    if codigo in _ESPECIALES:
        return _ESPECIALES[codigo]
    if 0 < codigo < 128 and chr(codigo).isalnum():
        return f"KEY_{chr(codigo).upper()}"
    return None


def codigo(nombre):
    """Código evdev para el teclado virtual (ecodes.KEY_W, …)."""
    return ecodes.ecodes[nombre]


def valida(nombre, permite_lt=False):
    return nombre in POSIBLES or (permite_lt and nombre == LT)


def etiqueta(nombre):
    """Cómo se enseña la tecla en el panel ("W", "Espacio", "Gatillo LT"…)."""
    if nombre == LT:
        return tr("tecla_LT")
    corto = nombre.removeprefix("KEY_")
    return tr(f"tecla_{corto}") if len(corto) > 1 else corto
