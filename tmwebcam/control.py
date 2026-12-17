"""Decide qué recibe el mando virtual: input del volante, o nada.

- Empieza DESACTIVADO: así no toca nada en los menús hasta que se pida.
- Activar/desactivar: subir las DOS manos por encima de la línea de
  ajustes.altura_activar
  (cerca del borde de arriba de la imagen) durante INTERRUPTOR_S, o la tecla
  C en la ventana. Tras cambiar hay que bajarlas antes de que vuelva a contar
  (si no, alternaría sin parar mientras siguen arriba).
  Antes era "juntar las palmas", pero falló en la primera prueba en el juego
  (2026-12-16): una mano tapaba a la otra, la cámara dejaba de ver las dos y
  el gesto nunca contaba. Con las manos arriba se ven siempre las dos.
- Mientras las manos están arriba se manda "todo suelto": ese ángulo no es
  un giro y el coche no debe hacer cosas raras.
- Sin manos (volante.py ya da un margen de 150 ms) → todo suelto.
- Reiniciar (tecla R): "aplauso", juntar las manos en el medio y mantenerlas
  ajustes.tiempo_aplauso (pedido por Valentin, 2026-12-16). Problema: con las palmas
  pegadas la cámara pierde una mano (o las dos). Por eso se recuerda que se
  estaban acercando: si luego se ve una sola mano en ese mismo sitio, o
  ninguna durante poco tiempo, sigue contando como "juntas". Solo con el mando
  activado, una vez por aplauso (hay que separarlas para repetir), y mientras
  están juntas no se manda gas ni giro.

Corre en el hilo del procesador (procesador.py), justo después de detectar.
"""

import math
import time

from evdev import ecodes as e

from .teclas import codigo

from .ajustes import Ajustes
from .manos import INDICE, MENIQUE

INTERRUPTOR_S = 1.0
# "Cerca" para el aplauso = palmas a menos de ajustes.distancia_aplauso anchos
# de palma (ancho = nudillo del índice → del meñique; al ser relativo vale
# igual cerca o lejos de la cámara). Conduciendo van a 4-6 anchos.
# Con una sola mano visible, sigue "juntas" si está a menos de esto del sitio
# donde se juntaron (ampliado de 1,5 a 2,0: con poca luz se perdía una mano).
MISMO_SITIO_ANCHOS = 2.0
# Aplauso que empieza con UNA mano: si hace menos de RECIENTE_S se vieron dos
# a menos de max(APROX_MIN_ANCHOS, distancia_aplauso + 1) y ahora se ve una sola casi en su punto medio (a
# menos de PUNTO_MEDIO_ANCHOS), es que se han juntado y la cámara ha perdido
# una. Conduciendo las palmas van a 4-6 anchos, así que perder una mano un
# instante en carrera no lo activa (la que queda está a 2-3 anchos del medio).
APROX_MIN_ANCHOS = 3.5  # se usa max(esto, distancia_aplauso + 1)
PUNTO_MEDIO_ANCHOS = 1.3
RECIENTE_S = 0.5
# Sin ninguna mano, se aguanta como "juntas" este tiempo como mucho.
SIN_MANOS_MAX_S = 0.6

class Control:
    def __init__(self, mando=None, activo=False, ajustes=None):
        self.mando = mando
        self.ajustes = ajustes or Ajustes()
        self.activo = activo
        self.progreso = 0.0       # 0…1 del gesto de activar/desactivar
        self.arriba = False
        self._desde = None        # cuándo subieron las dos manos
        self._esperar_separar = False
        # Aplauso → R
        self.juntas = False
        self.progreso_r = 0.0
        self.centro_juntas = None  # dónde se juntaron (para dibujar y comparar)
        self._ancho = 1.0
        self._t_visto = 0.0        # última vez que se vio algo que cuenta como juntas
        self._desde_r = None
        self._esperar_separar_r = False
        # Última vez que se vieron dos manos acercándose (para el caso de una).
        self._t_aprox = -1.0
        self._medio_aprox = None
        self._ancho_aprox = 1.0

    @staticmethod
    def _ancho_palma(mano):
        p = mano.puntos
        return float(math.dist(p[INDICE[0]], p[MENIQUE[0]])) + 1e-6

    def _actualizar_juntas(self, manos, t):
        if len(manos) >= 2 and not self.arriba:
            a, b = manos[0], manos[-1]
            ancho = (self._ancho_palma(a) + self._ancho_palma(b)) / 2
            d = math.dist(a.centro_palma, b.centro_palma)
            aprox = max(APROX_MIN_ANCHOS, self.ajustes.distancia_aplauso + 1.0)
            if d < aprox * ancho:
                self._t_aprox = t
                self._medio_aprox = (a.centro_palma + b.centro_palma) / 2
                self._ancho_aprox = ancho
            if d < self.ajustes.distancia_aplauso * ancho:
                self.juntas = True
                self._ancho = ancho
                self.centro_juntas = (a.centro_palma + b.centro_palma) / 2
                self._t_visto = t
            else:
                self.juntas = False
        elif len(manos) == 1 and self.juntas:
            if math.dist(manos[0].centro_palma, self.centro_juntas) < MISMO_SITIO_ANCHOS * self._ancho:
                self._t_visto = t
            else:
                self.juntas = False
        elif (len(manos) == 1 and self._medio_aprox is not None
              and t - self._t_aprox < RECIENTE_S
              and math.dist(manos[0].centro_palma, self._medio_aprox)
              < PUNTO_MEDIO_ANCHOS * self._ancho_aprox):
            # Empieza el aplauso aunque nunca se hayan visto las dos juntas.
            self.juntas = True
            self._ancho = self._ancho_aprox
            self.centro_juntas = self._medio_aprox
            self._t_visto = t
        elif len(manos) == 0 and self.juntas:
            if t - self._t_visto > SIN_MANOS_MAX_S:
                self.juntas = False
        else:
            self.juntas = False

        if self.juntas and not self._esperar_separar_r:
            if self._desde_r is None:
                self._desde_r = t
            self.progreso_r = min(1.0, (t - self._desde_r) / self.ajustes.tiempo_aplauso)
            if self.progreso_r >= 1.0:
                if self.activo and self.mando is not None:
                    self.mando.tocar(codigo(self.ajustes.tecla_reiniciar))
                self._esperar_separar_r = True
        else:
            self._desde_r = None
            self.progreso_r = 0.0
            if not self.juntas:
                self._esperar_separar_r = False

    def alternar(self):
        self.activo = not self.activo

    def actualizar(self, manos, estado, alto, t=None):
        t = time.perf_counter() if t is None else t
        linea = self.ajustes.altura_activar * alto
        self.arriba = (len(manos) >= 2 and
                       manos[0].centro_palma[1] < linea and
                       manos[-1].centro_palma[1] < linea)

        if self.arriba and not self._esperar_separar:
            if self._desde is None:
                self._desde = t
            self.progreso = min(1.0, (t - self._desde) / INTERRUPTOR_S)
            if self.progreso >= 1.0:
                self.alternar()
                self._esperar_separar = True
        else:
            self._desde = None
            self.progreso = 0.0
            if not self.arriba:
                self._esperar_separar = False

        if self.mando is not None:
            self.mando.tick()  # suelta la R del fotograma anterior
        self._actualizar_juntas(manos, t)

        if self.mando is None:
            return
        if self.activo and estado.manos_ok and not self.arriba and not self.juntas:
            self.mando.enviar(estado.giro, estado.gas, estado.freno)
        else:
            self.mando.soltar()
