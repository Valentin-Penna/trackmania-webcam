"""Mando virtual de Xbox 360 creado con uinput (módulo del kernel).

Por qué un mando y no el teclado: en Trackmania el teclado gira todo o nada;
con mando el giro es analógico (inclinar un poco = girar un poco).

Por qué uinput: crea un dispositivo de entrada "de verdad" en el kernel, así
que lo ven igual Plasma, Hyprland, Steam y Proton, sin depender de Wayland ni
de X11. Hace falta poder escribir en /dev/uinput: Valentin ya está en el grupo
`input`, que tiene ese permiso, así que no hace falta sudo.

Se anuncia con los identificadores del mando de Xbox 360 (045e:028e) para que
Steam/SDL lo reconozcan y le apliquen el mapeo estándar sin configurar nada.

Mapeo:
  stick izquierdo X (ABS_X)  ← giro (-1 … +1)
  tecla elegida (W)          ← gas (teclado virtual, pestaña Controles)
  gatillo izquierdo (ABS_Z)  ← freno (o una tecla, pestaña Controles)
  gatillo derecho (ABS_RZ)   ← NADA, siempre a 0. Antes llevaba el gas, pero
    en la configuración de Valentin el RT cambia la cámara del juego y cada
    vez que aceleraba cambiaba de cámara (2026-12-16). El gas va por la W.
"""

from evdev import AbsInfo, UInput, ecodes as e

from .ajustes import Ajustes
from .teclas import LT, POSIBLES, codigo

STICK_MAX = 32767
GATILLO_MAX = 255

BOTONES = [e.BTN_A, e.BTN_B, e.BTN_X, e.BTN_Y, e.BTN_TL, e.BTN_TR,
           e.BTN_SELECT, e.BTN_START, e.BTN_MODE, e.BTN_THUMBL, e.BTN_THUMBR]


class MandoVirtual:
    def __init__(self, ajustes=None):
        # Las teclas de cada acción salen de los ajustes (pestaña Controles) y
        # se leen en cada fotograma, así un cambio se nota al momento.
        self.ajustes = ajustes or Ajustes()
        # flat=0: sin zona muerta en el propio mando; la zona muerta la pone
        # volante.py (3°). Conviene poner también a 0 la del juego.
        stick = AbsInfo(value=0, min=-32768, max=STICK_MAX, fuzz=0, flat=0, resolution=0)
        gatillo = AbsInfo(value=0, min=0, max=GATILLO_MAX, fuzz=0, flat=0, resolution=0)
        cruceta = AbsInfo(value=0, min=-1, max=1, fuzz=0, flat=0, resolution=0)
        capacidades = {
            e.EV_KEY: BOTONES,
            e.EV_ABS: [
                (e.ABS_X, stick), (e.ABS_Y, stick),
                (e.ABS_RX, stick), (e.ABS_RY, stick),
                (e.ABS_Z, gatillo), (e.ABS_RZ, gatillo),
                (e.ABS_HAT0X, cruceta), (e.ABS_HAT0Y, cruceta),
            ],
        }
        self.ui = UInput(capacidades, name="Microsoft X-Box 360 pad",
                         vendor=0x045E, product=0x028E, version=0x110,
                         bustype=e.BUS_USB)
        # Teclado virtual aparte solo con la W, para el gas. En la primera
        # prueba en el juego (2026-12-16) el giro del stick funcionó pero el
        # gatillo derecho no aceleraba con la configuración de Valentin, que
        # pidió que el gas fuera la W.
        # Ojo: la W va a la ventana con el foco; por eso solo se pulsa con el
        # mando activado y se suelta al desactivarlo o al perder las manos.
        # R = reiniciar la carrera (gesto de "aplauso", ver control.py).
        # Desde el 2026-12-17 el teclado tiene todas las teclas que se pueden
        # elegir en la pestaña Controles (teclas.py), no solo W y R.
        self.teclado = UInput({e.EV_KEY: [codigo(t) for t in POSIBLES]},
                              name="trackmania-webcam teclas")
        self._pulsadas = {}    # acción ("gas", "freno") → tecla pulsada ahora
        self._por_soltar = []  # teclas "tocadas" que se sueltan en el siguiente fotograma
        self._ultimo = None

    def tocar(self, tecla):
        """Pulsa una tecla; se suelta en la siguiente llamada a tick().

        No se pulsa y suelta en el mismo instante porque algunos juegos leen
        el teclado una vez por fotograma y se perderían la pulsación; así
        queda pulsada ~33 ms (un fotograma de la cámara).
        """
        self.teclado.write(e.EV_KEY, tecla, 1)
        self.teclado.syn()
        self._por_soltar.append(tecla)

    def tick(self):
        """Suelta las teclas tocadas en el fotograma anterior."""
        for tecla in self._por_soltar:
            self.teclado.write(e.EV_KEY, tecla, 0)
        if self._por_soltar:
            self.teclado.syn()
        self._por_soltar = []

    def enviar(self, giro, gas, freno):
        """Manda el estado solo si ha cambiado (menos eventos = menos trabajo)."""
        freno_lt = self.ajustes.tecla_freno == LT
        valores = (int(round(giro * STICK_MAX)),
                   0,  # RT nunca: en el juego de Valentin cambia la cámara
                   GATILLO_MAX if freno and freno_lt else 0)
        if valores != self._ultimo:
            self._ultimo = valores
            self.ui.write(e.EV_ABS, e.ABS_X, valores[0])
            self.ui.write(e.EV_ABS, e.ABS_RZ, valores[1])
            self.ui.write(e.EV_ABS, e.ABS_Z, valores[2])
            self.ui.syn()
        # Gas siempre por teclado; freno por teclado solo si no es el LT.
        self._mantener("gas", codigo(self.ajustes.tecla_gas), gas)
        self._mantener("freno", None if freno_lt else codigo(self.ajustes.tecla_freno), freno)

    def _mantener(self, accion, tecla, pulsada):
        """Deja `tecla` pulsada o suelta para una acción, sin repetir eventos.

        Si la tecla de la acción cambia mientras está pulsada (se cambió en
        el panel), suelta la vieja y pulsa la nueva.
        """
        deseada = tecla if pulsada else None
        actual = self._pulsadas.get(accion)
        if deseada == actual:
            return
        if actual is not None:
            self.teclado.write(e.EV_KEY, actual, 0)
        if deseada is not None:
            self.teclado.write(e.EV_KEY, deseada, 1)
        self.teclado.syn()
        self._pulsadas[accion] = deseada

    def soltar(self):
        """Todo a cero: volante recto, sin gas ni freno."""
        self.enviar(0.0, False, False)

    @property
    def ruta(self):
        return self.ui.device.path if self.ui.device else "?"

    def cerrar(self):
        # Soltar antes de cerrar: que el juego no se quede con el gas pisado.
        self.soltar()
        self.tick()
        self.ui.close()
        self.teclado.close()
